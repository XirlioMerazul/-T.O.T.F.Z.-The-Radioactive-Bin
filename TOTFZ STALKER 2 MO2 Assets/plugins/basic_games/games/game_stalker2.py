"""MO2 game plugin for S.T.A.L.K.E.R. 2: Heart of Chornobyl.

Target layout (relative to <game>/Stalker2):

    Content/Paks/~mods/*.pak|.utoc|.ucas|.sig     pak mods
    Content/Paks/LogicMods/*                      blueprint mods
    Binaries/Win64/ue4ss/Mods/<ModName>/...       UE4SS mods
    Binaries/Win64/*                              ASI / executable tools

One planner (_plan) decides where every file belongs. It works on plain
(folder parts, file name) pairs, so the same logic repairs both the MO2
install preview (IFileTree) and the installed mod on disk.
"""

from __future__ import annotations

import os
import shutil
from collections import Counter
from typing import Callable, Iterable

from PyQt6.QtCore import qInfo, qWarning
import mobase

from ..basic_game import BasicGame


_PAK_EXTS = (".pak", ".utoc", ".ucas", ".sig")
_MAIN_PAK_EXTS = _PAK_EXTS[:3]
_CLUTTER_DIRS = frozenset(("newcontent", "overridecontent"))
_VALID_TOP_DIRS = frozenset(("content", "binaries"))
_UE4SS_PROXY_DLLS = frozenset(("dwmapi.dll", "xinput1_3.dll", "version.dll"))
_WIN64_EXTS = (".asi", ".exe")
_UE4SS = "Binaries/Win64/ue4ss"
_MODS = "Content/Paks/~mods"
# Folder name -> where that folder belongs below the mod root.
_FIXED_ANCHORS = {
    "content": "Content",
    "binaries": "Binaries",
    "paks": "Content/Paks",
    "win64": "Binaries/Win64",
    "logicmods": "Content/Paks/LogicMods",
    "ue4ss": _UE4SS,
}

Parts = tuple[str, ...]


# --------------------------------------------------------------------------
# Planner (pure, shared by the disk and file-tree code)
# --------------------------------------------------------------------------


def _fold(parts: Parts) -> Parts:
    return tuple(p.casefold() for p in parts)


def _pak_stems(names: Iterable[str]) -> set[str]:
    """Case-folded package stems among the given file names."""
    return {
        os.path.splitext(n)[0].casefold()
        for n in names
        if n.casefold().endswith(_PAK_EXTS)
    }


def _is_placed(f: Parts) -> bool:
    """Folded folder path already at a final root location."""
    return f[:2] == ("binaries", "win64") or (
        f[:2] == ("content", "paks")
        and len(f) > 2
        and (f[2].startswith("~") or f[2] == "logicmods")
    )


def _anchor(
    ctx: Parts, name: str, path: Parts, mod_dirs: set[Parts], containers: set[Parts]
) -> str | None:
    """Root-relative destination if folder `name` is an anchor, else None.

    ctx is the folded path above the folder, path includes the folder itself.
    """
    low = name.casefold()
    target = _FIXED_ANCHORS.get(low)
    if target is None:
        if low.startswith("~") and not low.startswith("~$"):
            target = f"Content/Paks/{name}"
        elif path in containers:
            target = _UE4SS + "/Mods"
        elif path in mod_dirs:
            target = f"{_UE4SS}/Mods/{name}"
        else:
            return None

    if not ctx:  # a root-level Content/Binaries is already the real thing
        return None if low in _VALID_TOP_DIRS else target
    if ctx[0] == "content":
        ok = target in ("Content", _FIXED_ANCHORS["logicmods"]) or target.startswith(
            "Content/Paks/~"
        )
    elif ctx[0] == "binaries":
        ok = target in ("Binaries", _UE4SS, _UE4SS + "/Mods")
    else:
        return target
    return target if len(ctx) == 1 and ok else None


def _unique_stem(stem: str, taken: set[str]) -> str:
    candidate, suffix = stem, 2
    while candidate.casefold() in taken:
        candidate, suffix = f"{stem}_{suffix}", suffix + 1
    taken.add(candidate.casefold())
    return candidate


def _collision_prefix(parts: Parts) -> str:
    folded = _fold(parts)
    if "overridecontent" in folded:
        return "Override"
    if "newcontent" in folded:
        return "New"
    return parts[-1] if parts else "mod"


def _plan(
    files: list[tuple[Parts, str]], taken: Callable[[str], set[str]]
) -> list[str | None]:
    """Return, per file, its new root-relative path or None to leave it.

    taken(dest_dir) must return the case-folded package stems already present
    in that folder.
    """
    folded = [_fold(parts) for parts, _ in files]
    dirs = {f[:i] for f in folded for i in range(1, len(f) + 1)}

    # Detect Win64 ASI / executable tool directories (holding *.asi or *.exe)
    win64_roots = {
        f
        for f, (_, name) in zip(folded, files)
        if name.casefold().endswith(_WIN64_EXTS)
        and f[:1] != ("fomod",)
        and not _is_placed(f)
        and not any(p in _FIXED_ANCHORS for p in f)
    }

    # Detect UE4SS mod folders (holding Scripts/*.lua or dlls/*.dll),
    # excluding folders that belong to a Win64 ASI/EXE tool package.
    mod_dirs = {
        f[:-1]
        for f, (_, name) in zip(folded, files)
        if len(f) > 1
        and (f[-1], os.path.splitext(name)[1].casefold())
        in (("scripts", ".lua"), ("dlls", ".dll"))
        and not any(f[: len(r)] == r for r in win64_roots)
    }
    bare_ue4ss = any(
        len(f) == 1
        and (f[0], os.path.splitext(name)[1].casefold())
        in (("scripts", ".lua"), ("dlls", ".dll"))
        for f, (_, name) in zip(folded, files)
    )
    loose_paks = {
        f for f, (_, name) in zip(folded, files) if name.casefold().endswith(_MAIN_PAK_EXTS)
    }
    containers = {d[:-1] for d in mod_dirs if d[-2:-1] == ("mods",)} - loose_paks

    moves: dict[int, tuple[Parts, str]] = {}  # index -> (destination folder, name)
    strays: list[int] = []
    for idx, ((parts, name), f) in enumerate(zip(files, folded)):
        if f[:1] == ("fomod",) or _is_placed(f):
            continue
        for i, part in enumerate(parts):
            target = _anchor(f[:i], part, f[:i + 1], mod_dirs, containers)
            if target:
                moves[idx] = (tuple(target.split("/")) + parts[i + 1:], name)
                break
        else:
            matched_win64 = next(
                (r for r in sorted(win64_roots, key=len) if f[: len(r)] == r),
                None,
            )
            if matched_win64 is not None:
                rel_sub = parts[len(matched_win64):]
                moves[idx] = (("Binaries", "Win64") + rel_sub, name)
            elif name.casefold().endswith(_PAK_EXTS):
                if f[:1] != ("binaries",):
                    strays.append(idx)
            elif name.casefold() in _UE4SS_PROXY_DLLS and f + ("ue4ss",) in dirs:
                moves[idx] = (("Binaries", "Win64"), name)
            elif bare_ue4ss:
                moves[idx] = (tuple((_UE4SS + "/Mods/LuaMod").split("/")) + parts, name)

    # A lone .sig is not a package; signatures only move with a real one.
    if any(files[i][1].casefold().endswith(_MAIN_PAK_EXTS) for i in strays):
        for i in strays:
            moves[i] = (tuple(_MODS.split("/")), files[i][1])

    # Packages landing in Content/Paks: companions share one stem, which is
    # made unique against what is already there and against other groups.
    groups: dict[tuple[Parts, Parts, str], list[int]] = {}
    for idx, (dest, name) in moves.items():
        if name.casefold().endswith(_PAK_EXTS) and _fold(dest)[:2] == ("content", "paks"):
            stem = os.path.splitext(name)[0].casefold()
            groups.setdefault((_fold(dest), files[idx][0], stem), []).append(idx)
    clashes = Counter((dest, stem) for dest, _, stem in groups)
    used: dict[Parts, set[str]] = {}
    names = {idx: name for idx, (_, name) in moves.items()}
    for (fdest, source, stem), indexes in groups.items():
        first = indexes[0]
        new_stem = os.path.splitext(files[first][1])[0]
        if clashes[(fdest, stem)] > 1:
            new_stem = f"{_collision_prefix(source)}_{new_stem}"
        if fdest not in used:
            used[fdest] = set(taken("/".join(moves[first][0])))
        new_stem = _unique_stem(new_stem, used[fdest])
        for i in indexes:
            names[i] = new_stem + os.path.splitext(files[i][1])[1]

    result: list[str | None] = [None] * len(files)
    for idx, (dest, _) in moves.items():
        path = "/".join(dest + (names[idx],))
        if path.casefold() != "/".join(files[idx][0] + (files[idx][1],)).casefold():
            result[idx] = path
    return result


# --------------------------------------------------------------------------
# On-disk repair (after install)
# --------------------------------------------------------------------------


def _rel_parts(root: str, dirpath: str) -> Parts:
    return () if dirpath == root else tuple(os.path.relpath(dirpath, root).split(os.sep))


def _move_file(src: str, dst: str) -> None:
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    try:
        os.replace(src, dst)
    except OSError:
        shutil.move(src, dst)


def _organize_mod(root: str) -> int:
    def taken(dest: str) -> set[str]:
        try:
            return _pak_stems(os.listdir(os.path.join(root, *dest.split("/"))))
        except OSError:
            return set()

    total = 0
    for _pass in range(3):  # a moved anchor may expose another one
        files = [
            (_rel_parts(root, dirpath), name)
            for dirpath, _, names in os.walk(root)
            for name in names
        ]
        moves = [
            (os.path.join(root, *parts, name), os.path.join(root, *dest.split("/")))
            for (parts, name), dest in zip(files, _plan(files, taken))
            if dest
        ]
        if not moves:
            break
        for src, dst in moves:
            _move_file(src, dst)
        total += len(moves)

    # Zone Kit leftovers, then empty folders (top-level FOMOD data is kept).
    for dirpath, dirnames, _ in os.walk(root):
        f = _fold(_rel_parts(root, dirpath))
        if f[:1] == ("fomod",) or _is_placed(f):
            dirnames.clear()
            continue
        for name in [d for d in dirnames if d.casefold() in _CLUTTER_DIRS]:
            shutil.rmtree(os.path.join(dirpath, name), ignore_errors=True)
            dirnames.remove(name)
    for dirpath, _, _ in os.walk(root, topdown=False):
        if _rel_parts(root, dirpath)[:1] not in ((), ("fomod",)):
            try:
                os.rmdir(dirpath)
            except OSError:
                pass
    return total


# --------------------------------------------------------------------------
# Game plugin
# --------------------------------------------------------------------------


class S2HoCGame(BasicGame, mobase.IPluginFileMapper):
    Name = "Stalker 2: Heart of Chornobyl Plugin"
    Author = "Archon"
    Version = "2.1.5"
    GameName = "Stalker2HeartOfChornobyl"
    GameShortName = "stalker2heartofchornobyl"
    GameNexusName = "stalker2heartofchornobyl"
    GameDocumentsDirectory = "%USERPROFILE%/AppData/Local/Stalker2"
    GameSavesDirectory = "%GAME_DOCUMENTS%/Saved/Steam/SaveGames/Data"
    GameSaveExtension = "sav"
    GameNexusId = 6944
    GameSteamId = 1643320
    GameGogId = 1529799785
    GameBinary = "Stalker2.exe"
    GameDataPath = "%GAME_PATH%/Stalker2"
    GameIniFiles = [
        "%GAME_DOCUMENTS%/Saved/Config/Windows/Game.ini",
        "%GAME_DOCUMENTS%/Saved/Config/Windows/GameUserSettings.ini",
        "%GAME_DOCUMENTS%/Saved/Config/Windows/Engine.ini",
    ]

    def __init__(self):
        super().__init__()
        mobase.IPluginFileMapper.__init__(self)

    def init(self, organizer: mobase.IOrganizer) -> bool:
        super().init(organizer)
        if hasattr(self, "_featureMap"):
            self._featureMap[mobase.ModDataChecker] = S2HoCModDataChecker()
        else:
            self._register_feature(S2HoCModDataChecker())
        organizer.modList().onModInstalled(self._on_mod_installed)
        return True

    def _on_mod_installed(self, mod: mobase.IModInterface) -> None:
        try:
            moved = _organize_mod(mod.absolutePath())
            if moved:
                self._organizer.modDataChanged(mod)
                qInfo(f"[S2HoC] organized {moved} file(s) for {mod.name()}")
        except Exception as error:
            qWarning(f"[S2HoC] could not organize mod files: {error}")

    def mappings(self) -> list[mobase.Mapping]:
        return []


class S2HoCModDataChecker(mobase.ModDataChecker):
    """Recognize and repair pak, LogicMods, UE4SS and nested/FOMOD layouts."""

    def dataLooksValid(
        self, filetree: mobase.IFileTree
    ) -> mobase.ModDataChecker.CheckReturn:
        try:
            _, files = self._scan(filetree)
            if any(self._plan(filetree, files)) or self._has_empty_invalid_dirs(filetree):
                return mobase.ModDataChecker.FIXABLE

            # Valid only when a real top-level Content/Binaries folder holds files.
            # Every other top-level file or folder (readmes, licenses, json,
            # screenshots, ...) is ignored instead of making the mod invalid.
            has_mod_content = any(
                isinstance(entry, mobase.IFileTree)
                and entry.name().casefold() in _VALID_TOP_DIRS
                and self._has_files(entry)
                for entry in filetree
            )
            return (
                mobase.ModDataChecker.VALID
                if has_mod_content
                else mobase.ModDataChecker.INVALID
            )
        except Exception as error:
            qWarning(f"[S2HoC] ModDataChecker.dataLooksValid skipped: {error}")
            return mobase.ModDataChecker.INVALID

    def fix(self, filetree: mobase.IFileTree) -> mobase.IFileTree:
        try:
            for _pass in range(3):
                entries, files = self._scan(filetree)
                moves = [
                    (entry, dest)
                    for entry, dest in zip(entries, self._plan(filetree, files))
                    if dest
                ]
                if not moves:
                    break
                for entry, dest in moves:
                    filetree.move(entry, dest, mobase.IFileTree.REPLACE)
            self._cleanup(filetree)
        except Exception as error:
            qWarning(f"[S2HoC] ModDataChecker.fix skipped: {error}")
        return filetree

    @staticmethod
    def _scan(
        tree: mobase.IFileTree,
    ) -> tuple[list[mobase.FileTreeEntry], list[tuple[Parts, str]]]:
        entries: list[mobase.FileTreeEntry] = []
        files: list[tuple[Parts, str]] = []
        stack: list[tuple[mobase.IFileTree, Parts]] = [(tree, ())]
        while stack:
            node, parts = stack.pop()
            for entry in node:
                if isinstance(entry, mobase.IFileTree):
                    stack.append((entry, parts + (entry.name(),)))
                else:
                    entries.append(entry)
                    files.append((parts, entry.name()))
        return entries, files

    @staticmethod
    def _plan(tree: mobase.IFileTree, files: list[tuple[Parts, str]]) -> list[str | None]:
        def taken(dest: str) -> set[str]:
            node = tree.find(dest)
            if not isinstance(node, mobase.IFileTree):
                return set()
            return _pak_stems(e.name() for e in node if not e.isDir())

        return _plan(files, taken)

    @classmethod
    def _has_empty_invalid_dirs(cls, tree: mobase.IFileTree) -> bool:
        """True if a valid top dir sits next to top-level dirs with no files."""
        top = [
            e
            for e in tree
            if isinstance(e, mobase.IFileTree) and e.name().casefold() != "fomod"
        ]
        valid = [e.name().casefold() in _VALID_TOP_DIRS for e in top]
        return any(valid) and any(
            not ok and not cls._has_files(e) for ok, e in zip(valid, top)
        )

    @classmethod
    def _has_files(cls, node: mobase.IFileTree) -> bool:
        return any(
            not isinstance(e, mobase.IFileTree) or cls._has_files(e) for e in node
        )

    @staticmethod
    def _cleanup(tree: mobase.IFileTree) -> None:
        """Remove Zone Kit clutter and empty folders; keep FOMOD and placed dirs."""

        def walk(node: mobase.IFileTree, parts: Parts) -> None:
            for child in list(node):
                if not isinstance(child, mobase.IFileTree):
                    continue
                path = parts + (child.name().casefold(),)
                if path[0] == "fomod" or _is_placed(path):
                    continue
                if path[-1] in _CLUTTER_DIRS:
                    child.detach()
                    continue
                walk(child, path)
                if len(child) == 0:
                    child.detach()

        walk(tree, ())
