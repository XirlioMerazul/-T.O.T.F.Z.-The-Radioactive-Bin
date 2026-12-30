from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional

import mobase
from PyQt6.QtCore import QTimer
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)

from .engine import CompatibilityEngine, InstalledMod, Problem

PLUGIN_NAME = "Collection Compatibility Manager"
PLUGIN_VERSION = mobase.VersionInfo(1, 1, 1, 0)


class SharedState:
    def __init__(self) -> None:
        self.organizer: Optional[mobase.IOrganizer] = None
        self.engine = CompatibilityEngine(Path(__file__).with_name("compatibility.json"))

    def set_organizer(self, organizer: mobase.IOrganizer) -> None:
        self.organizer = organizer

    def installed_mods(self) -> List[InstalledMod]:
        if self.organizer is None:
            return []
        ml = self.organizer.modList()
        result: List[InstalledMod] = []
        for internal in ml.allMods():
            iface = ml.getMod(internal)
            if iface is None or iface.isSeparator() or iface.isOverwrite():
                continue
            try:
                enabled = bool(ml.state(internal) & mobase.ModState.ACTIVE)
            except Exception:
                enabled = False
            try:
                nexus_id = int(iface.nexusId())
                if nexus_id <= 0:
                    nexus_id = None
            except Exception:
                nexus_id = None
            try:
                install_file = str(iface.installationFile() or "")
            except Exception:
                install_file = ""
            try:
                display = ml.displayName(internal)
            except Exception:
                display = internal
            try:
                mod_path = str(iface.absolutePath() or "")
            except Exception:
                mod_path = ""
            result.append(InstalledMod(internal, display, enabled, nexus_id, install_file, mod_path))
        return result

    def scan(self, include_info: bool = True):
        self.engine.reload()
        inv = self.engine.inventory(self.installed_mods())
        probs = self.engine.evaluate(inv, include_info=include_info)
        return inv, probs


_SHARED = SharedState()


class CollectionDiagnose(mobase.IPluginDiagnose):
    def __init__(self) -> None:
        super().__init__()
        self._problem_map: Dict[int, Problem] = {}
        self._ui_parent: Optional[QMainWindow] = None
        self._popup_check_queued = False
        self._active_popup_signatures: set[tuple] = set()

    def name(self) -> str:
        return PLUGIN_NAME

    def localizedName(self) -> str:
        return PLUGIN_NAME

    def author(self) -> str:
        return "Collection Author"

    def description(self) -> str:
        return "Checks mod requirements, conflicts, choose-one groups, and Stalker 2 hazards in real time."

    def version(self) -> mobase.VersionInfo:
        return PLUGIN_VERSION

    def settings(self):
        return [
            mobase.PluginSetting("show_error_popups", "Pop up immediately when an ERROR-level conflict/requirement occurs", True),
            mobase.PluginSetting("show_warning_popups", "Also pop up for WARNING-level findings", False),
            mobase.PluginSetting("show_warnings_in_problems", "Show warnings in MO2's Problems icon", True),
            mobase.PluginSetting("show_info_in_problems", "Show informational recommendations in MO2's Problems icon", False),
        ]

    def init(self, organizer: mobase.IOrganizer) -> bool:
        _SHARED.set_organizer(organizer)
        ml = organizer.modList()
        ml.onModStateChanged(lambda _c: self._invalidate())
        ml.onModInstalled(lambda _m: self._invalidate())
        ml.onModRemoved(lambda _m: self._invalidate())
        organizer.onUserInterfaceInitialized(self._on_ui_initialized)
        return True

    def _on_ui_initialized(self, main_window: QMainWindow) -> None:
        self._ui_parent = main_window
        QTimer.singleShot(1200, self._queue_popup_scan)

    def _invalidate(self) -> None:
        self._problem_map = {}
        self._queue_popup_scan()

    def _plugin_setting(self, key: str, default):
        try:
            value = _SHARED.organizer.pluginSetting(self.name(), key)  # type: ignore[union-attr]
            return default if value is None else value
        except Exception:
            return default

    @staticmethod
    def _problem_signature(problem: Problem) -> tuple:
        return (problem.severity, problem.rule_type, problem.short, tuple(sorted(problem.involved_ids)))

    def _queue_popup_scan(self) -> None:
        if self._ui_parent is None or self._popup_check_queued:
            return
        self._popup_check_queued = True
        QTimer.singleShot(180, self._run_popup_scan)

    def _run_popup_scan(self) -> None:
        self._popup_check_queued = False
        if self._ui_parent is None:
            return

        show_errors = bool(self._plugin_setting("show_error_popups", True))
        show_warnings = bool(self._plugin_setting("show_warning_popups", False))
        if not show_errors and not show_warnings:
            self._active_popup_signatures.clear()
            return

        _inv, problems = _SHARED.scan(include_info=False)
        popup_worthy = [
            p for p in problems
            if (p.severity == "ERROR" and show_errors) or (p.severity == "WARNING" and show_warnings)
        ]

        current = {self._problem_signature(p) for p in popup_worthy}
        new_problems = [p for p in popup_worthy if self._problem_signature(p) not in self._active_popup_signatures]
        self._active_popup_signatures = current

        if new_problems:
            self._show_problem_popup(new_problems)

    def _show_problem_popup(self, problems: List[Problem]) -> None:
        has_error = any(p.severity == "ERROR" for p in problems)
        box = QMessageBox(self._ui_parent)
        box.setWindowTitle("Mod Collection Warning")
        box.setIcon(QMessageBox.Icon.Critical if has_error else QMessageBox.Icon.Warning)

        if len(problems) == 1:
            p = problems[0]
            box.setText(f"<b>{p.short}</b>")
            box.setInformativeText(p.full)
        else:
            box.setText(f"<b>Found {len(problems)} mod configuration issues:</b>")
            preview = [f"{'❌' if p.severity == 'ERROR' else '⚠️'} {p.short}\n{p.full}" for p in problems[:4]]
            if len(problems) > 4:
                preview.append(f"…and {len(problems) - 4} more. Check MO2's Problems menu for details.")
            box.setInformativeText("\n\n".join(preview))

        box.setStandardButtons(QMessageBox.StandardButton.Ok)
        box.exec()

    def _refresh_problem_map(self) -> None:
        include_info = bool(self._plugin_setting("show_info_in_problems", False))
        show_warnings = bool(self._plugin_setting("show_warnings_in_problems", True))
        _inv, problems = _SHARED.scan(include_info=include_info)
        visible = [
            p for p in problems
            if not (p.severity == "INFO" and not include_info)
            and not (p.severity == "WARNING" and not show_warnings)
        ]
        self._problem_map = {1000 + i: p for i, p in enumerate(visible)}

    def activeProblems(self) -> List[int]:
        self._refresh_problem_map()
        return list(self._problem_map.keys())

    def shortDescription(self, key: int) -> str:
        if key not in self._problem_map:
            self._refresh_problem_map()
        p = self._problem_map[key]
        return f"[{p.severity}] {p.short}"

    def fullDescription(self, key: int) -> str:
        if key not in self._problem_map:
            self._refresh_problem_map()
        p = self._problem_map[key]
        return f"<b>{p.rule_type.replace('_', ' ').title()}</b><br>{p.full}"

    def hasGuidedFix(self, key: int) -> bool:
        return False

    def startGuidedFix(self, key: int) -> None:
        raise ValueError("No guided fix available.")


class CollectionReportTool(mobase.IPluginTool):
    def name(self) -> str:
        return "Collection Compatibility Report"

    def localizedName(self) -> str:
        return self.name()

    def author(self) -> str:
        return "Collection Author"

    def description(self) -> str:
        return "Displays a full compatibility report for your current profile."

    def version(self) -> mobase.VersionInfo:
        return PLUGIN_VERSION

    def settings(self):
        return []

    def init(self, organizer: mobase.IOrganizer) -> bool:
        _SHARED.set_organizer(organizer)
        return True

    def displayName(self) -> str:
        return "Collection — Compatibility Report"

    def tooltip(self) -> str:
        return "Scan your current MO2 profile and show compatibility diagnostics."

    def icon(self) -> QIcon:
        return QIcon()

    def display(self) -> None:
        inv, problems = _SHARED.scan(include_info=True)
        dialog = QDialog(self._parentWidget())
        dialog.setWindowTitle("Collection Compatibility Report")
        dialog.resize(850, 600)
        layout = QVBoxLayout(dialog)
        text = QPlainTextEdit(dialog)
        text.setReadOnly(True)
        text.setPlainText(_SHARED.engine.render_report(inv, problems))
        layout.addWidget(text)

        reload_btn = QPushButton("Reload rules and rescan", dialog)
        layout.addWidget(reload_btn)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, parent=dialog)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)

        def reload_scan() -> None:
            _SHARED.engine.reload(force=True)
            new_inv, new_probs = _SHARED.scan(include_info=True)
            text.setPlainText(_SHARED.engine.render_report(new_inv, new_probs))

        reload_btn.clicked.connect(reload_scan)
        dialog.exec()


from .editor import RuleEditorTool
