from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple


def _norm(value: str) -> str:
    value = (value or "").casefold()
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


def _basename(value: str) -> str:
    return os.path.basename(value or "").casefold()


@dataclass(frozen=True)
class InstalledMod:
    internal_name: str
    display_name: str
    enabled: bool
    nexus_id: Optional[int] = None
    installation_file: str = ""
    mod_path: str = ""


@dataclass
class MatchResult:
    canonical_id: Optional[str]
    confidence: str
    reason: str
    candidates: List[str]


@dataclass
class Problem:
    severity: str
    rule_type: str
    short: str
    full: str
    involved_ids: List[str]


class CompatibilityEngine:
    def __init__(self, config_path: str | Path):
        self.config_path = Path(config_path)
        self.config: Dict[str, Any] = {}
        self._mtime: float = -1
        self.reload(force=True)

    def reload(self, force: bool = False) -> bool:
        try:
            mtime = self.config_path.stat().st_mtime
        except OSError:
            return False
        if not force and mtime == self._mtime:
            return False
        self.config = json.loads(self.config_path.read_text(encoding="utf-8"))
        self._mtime = mtime
        self._build_indexes()
        return True

    def _build_indexes(self) -> None:
        self.mods = self.config.get("mods", {})
        self.alias_index: Dict[str, List[str]] = {}
        self.nexus_index: Dict[int, List[str]] = {}
        for cid, meta in self.mods.items():
            for alias in meta.get("aliases", []) + [meta.get("name", "")]:
                key = _norm(alias)
                if key:
                    bucket = self.alias_index.setdefault(key, [])
                    if cid not in bucket:
                        bucket.append(cid)
            nid = meta.get("nexus_id")
            if isinstance(nid, int) and nid > 0:
                self.nexus_index.setdefault(nid, []).append(cid)

    def match_mod(self, mod: InstalledMod) -> MatchResult:
        for raw in (mod.display_name, mod.internal_name):
            hits = self.alias_index.get(_norm(raw), [])
            if len(hits) == 1:
                return MatchResult(hits[0], "high", "exact name/alias", hits)
            if len(hits) > 1:
                break

        candidates = self.nexus_index.get(mod.nexus_id or -1, [])
        if candidates:
            inst = _basename(mod.installation_file)
            if inst:
                exact_file = []
                fuzzy_file = []
                for cid in candidates:
                    configured = [_basename(x) for x in self.mods[cid].get("installation_files", []) if x]
                    if inst in configured:
                        exact_file.append(cid)
                    else:
                        stem = re.sub(r"\.(zip|7z|rar)$", "", inst)
                        for cf in configured:
                            cstem = re.sub(r"\.(zip|7z|rar)$", "", cf)
                            if len(os.path.commonprefix([stem, cstem])) >= 12:
                                fuzzy_file.append(cid)
                                break
                if len(exact_file) == 1:
                    return MatchResult(exact_file[0], "high", "Nexus ID + archive", exact_file)
                if len(fuzzy_file) == 1:
                    return MatchResult(fuzzy_file[0], "medium", "Nexus ID + archive hint", fuzzy_file)

            if len(candidates) == 1:
                return MatchResult(candidates[0], "medium", "unique Nexus ID", candidates)
            return MatchResult(None, "ambiguous", "Nexus ID matches multiple entries", candidates)

        return MatchResult(None, "none", "untracked mod", [])

    def inventory(self, installed: Iterable[InstalledMod]) -> Dict[str, Any]:
        installed = list(installed)
        states: Dict[str, Dict[str, Any]] = {}
        ambiguous: List[Tuple[InstalledMod, MatchResult]] = []
        untracked: List[InstalledMod] = []

        for mod in installed:
            result = self.match_mod(mod)
            if result.canonical_id:
                cid = result.canonical_id
                current = states.get(cid)
                if current is None or (mod.enabled and not current["enabled"]):
                    states[cid] = {
                        "present": True,
                        "enabled": bool(mod.enabled),
                        "installed": mod,
                        "match": result,
                    }
            elif result.confidence == "ambiguous":
                ambiguous.append((mod, result))
            else:
                untracked.append(mod)

        for cid in self.mods:
            states.setdefault(cid, {"present": False, "enabled": False, "installed": None, "match": None})

        return {
            "installed": installed,
            "states": states,
            "ambiguous": ambiguous,
            "untracked": untracked,
            "installed_count": len(installed),
            "recognized_count": sum(1 for v in states.values() if v["present"]),
        }

    def scan_stalker2_live_hazards(self, installed: Iterable[InstalledMod]) -> List[Problem]:
        """Automatic checks for common Stalker 2 shader-compile & startup crash triggers."""
        hazards: List[Problem] = []
        proxy_providers: Dict[str, List[str]] = {}
        pak_stems: Dict[str, List[str]] = {}
        nested_pak_mods: List[str] = []
        unmatched_iostore_mods: List[str] = []

        for mod in installed:
            if not mod.enabled or not mod.mod_path:
                continue
            root = Path(mod.mod_path)
            if not root.is_dir():
                continue

            # 1. Check Binaries/Win64 DLL proxy collisions
            win64 = root / "Binaries" / "Win64"
            if win64.is_dir():
                for dll_name in ("winmm.dll", "dsound.dll", "dwmapi.dll", "xinput1_3.dll", "version.dll", "uiautomationcore.dll"):
                    if (win64 / dll_name).is_file():
                        proxy_providers.setdefault(dll_name, []).append(mod.display_name)

            # 2. Check ~mods for nested subfolders, duplicate pak stems, and broken IoStore triplets
            mods_dir = root / "Content" / "Paks" / "~mods"
            if mods_dir.is_dir():
                stems_exts: Dict[str, set[str]] = {}
                for f in mods_dir.rglob("*"):
                    if not f.is_file():
                        continue
                    ext = f.suffix.lower()
                    if ext not in (".pak", ".utoc", ".ucas", ".sig"):
                        continue
                    if f.parent != mods_dir and mod.display_name not in nested_pak_mods:
                        nested_pak_mods.append(mod.display_name)
                    clean_stem = re.sub(r"^\d{4}_", "", f.stem).casefold()
                    pak_stems.setdefault(clean_stem, []).append(mod.display_name)
                    stems_exts.setdefault(f.stem.casefold(), set()).add(ext)

                for stem, exts in stems_exts.items():
                    if ".pak" in exts and (".utoc" in exts) != (".ucas" in exts):
                        unmatched_iostore_mods.append(f"{mod.display_name} ({stem})")

        for dll_name, providers in sorted(proxy_providers.items()):
            if len(providers) > 1:
                hazards.append(Problem(
                    "ERROR", "PROXY_DLL_CONFLICT",
                    f"Duplicate DLL hook: {dll_name}",
                    f"Multiple enabled mods provide {dll_name} in Binaries/Win64 ({', '.join(providers)}). Only one loads, which commonly causes startup/shader crashes.",
                    []
                ))

        for clean_stem, providers in sorted(pak_stems.items()):
            unique_mods = list(dict.fromkeys(providers))
            if len(unique_mods) > 1:
                hazards.append(Problem(
                    "WARNING", "DUPLICATE_PAK_STEM",
                    f"Overlapping pak name: {clean_stem}",
                    f"Enabled mods share the exact same base archive name '{clean_stem}': {', '.join(unique_mods)}.",
                    []
                ))

        if nested_pak_mods:
            hazards.append(Problem(
                "WARNING", "NESTED_PAK_SUBFOLDER",
                f"Subfolders inside ~mods ({len(nested_pak_mods)} mod(s))",
                f"These mods have .pak files inside subfolders under ~mods: {', '.join(nested_pak_mods)}. Run 'Stalker 2 — Sync Pak Load Order' to flatten them.",
                []
            ))

        if unmatched_iostore_mods:
            hazards.append(Problem(
                "ERROR", "BROKEN_IOSTORE_PAIR",
                "Mismatched .utoc / .ucas archive pair",
                f"These archives are missing either their .utoc or .ucas companion file (guaranteed UE5 startup/shader crash): {', '.join(unmatched_iostore_mods)}.",
                []
            ))

        return hazards

    def _name(self, cid: str) -> str:
        return self.mods.get(cid, {}).get("name", cid)

    def _state_label(self, state: Dict[str, Any]) -> str:
        if not state.get("present"):
            return "not installed"
        if not state.get("enabled"):
            return "installed but disabled"
        return "enabled"

    def _format_message(self, message: str, source: Optional[str] = None, targets: Optional[List[str]] = None) -> str:
        target_names = ", ".join(self._name(t) for t in (targets or []))
        return (message or "").replace("{source}", self._name(source) if source else "").replace("{targets}", target_names)

    def evaluate(self, inventory: Dict[str, Any], include_info: bool = True) -> List[Problem]:
        states = inventory["states"]
        problems: List[Problem] = self.scan_stalker2_live_hazards(inventory.get("installed", []))
        seen_pairs = set()

        def enabled(cid: str) -> bool:
            return bool(states.get(cid, {}).get("enabled"))

        def present(cid: str) -> bool:
            return bool(states.get(cid, {}).get("present"))

        for rule in self.config.get("rules", []):
            typ = rule.get("type", "")
            sev = rule.get("severity", "WARNING")
            if sev == "INFO" and not include_info:
                continue
            source = rule.get("source")
            targets = rule.get("targets", [])

            if typ == "DO_NOT_DISABLE" and source:
                st = states.get(source, {})
                if not st.get("enabled"):
                    condition = "not installed" if not st.get("present") else "disabled"
                    custom = f" {rule.get('message')}" if rule.get("message") else ""
                    problems.append(Problem(
                        sev, typ,
                        f"Core mod {condition}: {self._name(source)}",
                        f"{self._name(source)} is required by this collection and must stay enabled (currently {condition}).{custom}",
                        [source]
                    ))

            elif typ == "DO_NOT_ENABLE" and source and enabled(source):
                msg = self._format_message(rule.get("message") or f"{self._name(source)} must remain disabled.", source, targets)
                problems.append(Problem(sev, typ, f"Should stay disabled: {self._name(source)}", msg, [source]))

            elif typ == "REQUIRES" and source and enabled(source):
                missing = [t for t in targets if not enabled(t)]
                if missing:
                    details = [f"{self._name(t)} ({self._state_label(states.get(t, {}))})" for t in missing]
                    label = "Missing requirement" if any(not present(t) for t in missing) else "Requirement disabled"
                    custom = f"\nNote: {rule.get('message')}" if rule.get("message") else ""
                    full = f"{self._name(source)} requires: " + ", ".join(details) + "." + custom
                    problems.append(Problem(sev, typ, f"{label}: {self._name(source)}", full, [source, *missing]))

            elif typ in {"INCOMPATIBLE", "REDUNDANT", "NOT_RECOMMENDED"} and source:
                for target in targets:
                    pair = tuple(sorted((source, target))) + (typ,)
                    if pair in seen_pairs:
                        continue
                    if enabled(source) and enabled(target):
                        seen_pairs.add(pair)
                        defaults = {
                            "INCOMPATIBLE": "These mods conflict and cannot be enabled together.",
                            "REDUNDANT": "These mods do the same thing; only one is needed.",
                            "NOT_RECOMMENDED": "Enabling these mods together is not recommended.",
                        }
                        msg = self._format_message(rule.get("message") or defaults[typ], source, [target])
                        problems.append(Problem(sev, typ, f"{typ.replace('_', ' ').title()}: {self._name(source)} + {self._name(target)}", msg, [source, target]))

            elif typ == "RECOMMENDS" and source and enabled(source):
                for target in targets:
                    if not enabled(target):
                        msg = self._format_message(rule.get("message") or f"{self._name(source)} works best with {self._name(target)}.", source, [target])
                        problems.append(Problem(sev, typ, f"Recommended patch/addon: {self._name(target)}", msg, [source, target]))

        for gid, group in self.config.get("groups", {}).items():
            members = group.get("members", [])
            on = [m for m in members if enabled(m)]

            if group.get("require_all_if_any") and on and len(on) != len(members):
                missing = [m for m in members if not enabled(m)]
                enabled_names = ", ".join(self._name(x) for x in on)
                missing_details = ", ".join(f"{self._name(x)} ({self._state_label(states.get(x, {}))})" for x in missing)
                msg = group.get("message") or f"All parts of {group.get('name', gid)} must be enabled together."
                full = f"{msg}\nEnabled: {enabled_names}\nMissing/Disabled: {missing_details}"
                problems.append(Problem("ERROR", "REQUIRED_SET", f"Incomplete mod set: {group.get('name', gid)}", full, [*on, *missing]))
                continue

            if "max_enabled" in group:
                max_enabled = int(group.get("max_enabled", 1))
                if len(on) > max_enabled:
                    names = ", ".join(self._name(x) for x in on)
                    msg = group.get("message") or f"Enable at most {max_enabled} option(s) from {group.get('name', gid)}."
                    problems.append(Problem("ERROR", "CHOOSE_ONE", f"Choose one: {group.get('name', gid)}", f"{msg}\nCurrently enabled: {names}", on))

        for mod, result in inventory.get("ambiguous", []):
            candidates = ", ".join(self._name(x) for x in result.candidates)
            problems.append(Problem(
                "WARNING", "IDENTITY_AMBIGUOUS",
                f"Ambiguous mod name: {mod.display_name}",
                f"'{mod.display_name}' shares a Nexus ID with multiple tracked entries ({candidates}).",
                result.candidates
            ))

        order = {"ERROR": 0, "WARNING": 1, "INFO": 2}
        problems.sort(key=lambda p: (order.get(p.severity, 9), p.rule_type, p.short.casefold()))
        return problems

    def informational_notes(self, inventory: Dict[str, Any]) -> List[str]:
        states = inventory["states"]
        notes = []
        for rule in self.config.get("rules", []):
            if rule.get("type") not in {"NEW_GAME_ONLY", "PERFORMANCE"}:
                continue
            source = rule.get("source")
            if source and states.get(source, {}).get("enabled"):
                msg = rule.get("message", "").replace("{source}", self._name(source))
                notes.append(f"[{rule.get('type')}] {self._name(source)} — {msg}")
        return notes

    def render_report(self, inventory: Dict[str, Any], problems: List[Problem]) -> str:
        title = self.config.get("collection_name", "Stalker 2 Mod Collection") + " — Compatibility Report"
        lines = [
            title,
            "=" * len(title),
            f"Installed mods scanned: {inventory['installed_count']}",
            f"Tracked mods recognized: {inventory['recognized_count']}",
            f"Untracked mods: {len(inventory['untracked'])}",
            f"Active findings: {len(problems)}",
            "",
            "ACTIVE FINDINGS",
            "-" * 15,
        ]
        if problems:
            for p in problems:
                lines.append(f"[{p.severity}] [{p.rule_type}] {p.short}")
                lines.append(f"  {p.full}")
        else:
            lines.append("No compatibility issues detected.")
        lines.append("")

        notes = self.informational_notes(inventory)
        if notes:
            lines += ["ENABLED MOD NOTES", "-" * 17, *[f"- {n}" for n in notes], ""]

        return "\n".join(lines)
