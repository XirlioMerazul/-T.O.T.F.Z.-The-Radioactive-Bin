"""MO2 Plugin: Sync Stalker 2 .pak/.utoc/.ucas/.sig load order to MO2 Priority."""

from __future__ import annotations

import re
from pathlib import Path

import mobase
from PyQt6.QtCore import QTimer, qInfo, qWarning
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QMessageBox

_PAK_EXTS = (".pak", ".utoc", ".ucas", ".sig")
_PREFIX_RE = re.compile(r"^\d{4}_")
_Z_SPAM_RE = re.compile(r"^z+_+", re.IGNORECASE)
_Z_SINGLE_RE = re.compile(r"^z(?=[A-Z0-9])")


def _normalize_stem(raw_stem: str) -> str:
    """Strip old 4-digit prefixes and author z-spam, and normalize _P suffix."""
    stem = _PREFIX_RE.sub("", raw_stem)
    stem = _Z_SPAM_RE.sub("", stem)
    stem = _Z_SINGLE_RE.sub("", stem)
    if stem.lower().endswith("_p"):
        stem = stem[:-2] + "_P"
    else:
        stem = f"{stem}_P"
    return stem


def _sync_pak_load_order(organizer: mobase.IOrganizer, silent: bool = True) -> tuple[int, int]:
    """Flatten subfolders in ~mods and prefix .pak/.utoc/.ucas/.sig files with MO2 priority."""
    ml = organizer.modList()
    active_mods = []

    for internal_name in ml.allMods():
        mod = ml.getMod(internal_name)
        if mod is None or mod.isSeparator() or mod.isOverwrite():
            continue
        if not (ml.state(internal_name) & mobase.ModState.ACTIVE):
            continue
        prio = ml.priority(internal_name)
        if prio < 0:
            continue
        active_mods.append((prio, mod))

    active_mods.sort(key=lambda item: item[0])

    renamed_groups = 0
    touched_mods = 0

    for prio, mod in active_mods:
        mods_dir = Path(mod.absolutePath()) / "Content" / "Paks" / "~mods"
        if not mods_dir.is_dir():
            continue

        stems: dict[tuple[Path, str], list[Path]] = {}
        try:
            entries = list(mods_dir.rglob("*"))
        except OSError:
            continue

        for entry in entries:
            if not entry.is_file():
                continue
            if entry.suffix.lower() not in _PAK_EXTS:
                continue
            clean_stem = _normalize_stem(entry.stem)
            stems.setdefault((entry.parent, clean_stem), []).append(entry)

        if not stems:
            continue

        prefix = f"{prio:04d}_"
        mod_changed = False
        used_root_stems: set[str] = set()

        for (parent_dir, clean_stem), files in sorted(stems.items(), key=lambda x: str(x[0])):
            target_stem = f"{prefix}{clean_stem}"
            if parent_dir != mods_dir and target_stem.casefold() in used_root_stems:
                folder_tag = re.sub(r"[^a-zA-Z0-9_-]+", "_", parent_dir.name).strip("_")
                target_stem = f"{prefix}{folder_tag}_{clean_stem}"
            used_root_stems.add(target_stem.casefold())

            group_changed = False
            for f in files:
                target_path = mods_dir / f"{target_stem}{f.suffix}"
                if f == target_path:
                    continue
                try:
                    if target_path.exists():
                        target_path.unlink()
                    f.rename(target_path)
                    mod_changed = True
                    group_changed = True
                except OSError as err:
                    qWarning(f"[S2PakOrder] Failed to move/rename {f} -> {target_path}: {err}")
            if group_changed:
                renamed_groups += 1

        if mod_changed:
            for sub in sorted((p for p in mods_dir.rglob("*") if p.is_dir()), reverse=True):
                try:
                    sub.rmdir()
                except OSError:
                    pass
            touched_mods += 1

    if touched_mods > 0:
        organizer.refresh()

    if not silent:
        qInfo(f"[S2PakOrder] Synced {renamed_groups} package(s) across {touched_mods} mod(s).")

    return renamed_groups, touched_mods


class Stalker2PakOrderSync(mobase.IPluginTool):
    def __init__(self) -> None:
        super().__init__()
        self._organizer: mobase.IOrganizer | None = None
        self._sync_queued: bool = False
        self._is_syncing: bool = False

    def name(self) -> str:
        return "Stalker 2 Pak Load Order Sync"

    def localizedName(self) -> str:
        return self.name()

    def author(self) -> str:
        return "Community / MO2"

    def description(self) -> str:
        return (
            "Flattens subfolders in ~mods, normalizes z-prefixes and _P suffixes, and prefixes "
            ".pak/.utoc/.ucas/.sig files with their 4-digit MO2 left-pane priority."
        )

    def version(self) -> mobase.VersionInfo:
        return mobase.VersionInfo(1, 3, 0, 0)

    def settings(self) -> list[mobase.PluginSetting]:
        return [
            mobase.PluginSetting(
                "auto_sync_on_launch",
                "Automatically sync .pak filenames to MO2 priority whenever you click Run",
                True,
            ),
            mobase.PluginSetting(
                "auto_sync_on_move",
                "Also re-sync after dragging/reordering mods in the left pane",
                False,
            ),
        ]

    def init(self, organizer: mobase.IOrganizer) -> bool:
        self._organizer = organizer

        def on_launch(_app: str) -> bool:
            if self._setting("auto_sync_on_launch", True):
                self._run_safe(silent=True)
            return True

        def on_priority_changed(_mod: str, _old: int, _new: int) -> None:
            if self._setting("auto_sync_on_move", False):
                self._queue_sync()

        def on_state_changed(_changes) -> None:
            if self._setting("auto_sync_on_move", False):
                self._queue_sync()

        organizer.onAboutToRun(on_launch)
        organizer.modList().onModMoved(on_priority_changed)
        organizer.modList().onModStateChanged(on_state_changed)
        return True

    def _queue_sync(self) -> None:
        if self._sync_queued or self._is_syncing:
            return
        self._sync_queued = True
        QTimer.singleShot(300, self._run_queued)

    def _run_queued(self) -> None:
        self._sync_queued = False
        self._run_safe(silent=True)

    def _run_safe(self, silent: bool = True) -> tuple[int, int]:
        if self._organizer is None or self._is_syncing:
            return 0, 0
        self._is_syncing = True
        try:
            return _sync_pak_load_order(self._organizer, silent=silent)
        finally:
            self._is_syncing = False

    def _setting(self, key: str, default):
        if self._organizer is None:
            return default
        try:
            val = self._organizer.pluginSetting(self.name(), key)
            return default if val is None else val
        except Exception:
            return default

    def displayName(self) -> str:
        return "Stalker 2 — Sync Pak Load Order"

    def tooltip(self) -> str:
        return "Flatten ~mods subfolders and rename .pak/.utoc/.ucas/.sig files to match MO2 priority."

    def icon(self) -> QIcon:
        return QIcon()

    def display(self) -> None:
        if self._organizer is None:
            return
        groups, mods = self._run_safe(silent=False)
        QMessageBox.information(
            self._parentWidget(),
            "Stalker 2 Pak Load Order Sync",
            f"Load order synced!\n\nUpdated {groups} package(s) across {mods} enabled mod(s) to match MO2 priority.",
        )


def createPlugins():
    return [Stalker2PakOrderSync()]
