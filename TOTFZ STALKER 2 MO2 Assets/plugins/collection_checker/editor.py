from __future__ import annotations

import copy
import json
import os
import re
import tempfile
from pathlib import Path

import mobase
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

RULE_TYPES = [
    "INCOMPATIBLE",
    "REQUIRES",
    "RECOMMENDS",
    "NOT_RECOMMENDED",
    "REDUNDANT",
    "DO_NOT_DISABLE",
    "DO_NOT_ENABLE",
    "NEW_GAME_ONLY",
    "PERFORMANCE",
]


def save_atomic(path, data):
    path = Path(path)
    fd, tmp = tempfile.mkstemp(prefix=".compat-", suffix=".json", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fp:
            json.dump(data, fp, ensure_ascii=False, indent=2)
            fp.write("\n")
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def mod_id(name, existing):
    base = re.sub(r"[^a-z0-9]+", "_", name.casefold()).strip("_") or "mod"
    candidate = base
    i = 2
    while candidate in existing:
        candidate = f"{base}_{i}"
        i += 1
    return candidate


class RuleEditor(QDialog):
    def __init__(self, organizer, parent=None):
        super().__init__(parent)
        self.organizer = organizer
        self.path = Path(__file__).with_name("compatibility.json")
        self.data = json.loads(self.path.read_text(encoding="utf-8"))
        self.setWindowTitle("Collection Compatibility — Rule Editor")
        self.resize(1000, 720)

        layout = QVBoxLayout(self)

        name_row = QHBoxLayout()
        name_row.addWidget(QLabel("Collection Name:"))
        self.collection_name = QLineEdit(self.data.get("collection_name", "Stalker 2 Mod Collection"))
        name_row.addWidget(self.collection_name)
        layout.addLayout(name_row)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        self.rule_tab = QWidget()
        self.tabs.addTab(self.rule_tab, "Create / Edit Rule")
        form = QVBoxLayout(self.rule_tab)

        row = QHBoxLayout()
        form.addLayout(row)
        row.addWidget(QLabel("Rule type"))
        self.kind = QComboBox()
        self.kind.addItems(RULE_TYPES)
        row.addWidget(self.kind)

        row.addWidget(QLabel("Severity"))
        self.severity = QComboBox()
        self.severity.addItems(["ERROR", "WARNING", "INFO"])
        row.addWidget(self.severity)

        row.addWidget(QLabel("Filter mods"))
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search by mod name...")
        row.addWidget(self.search)

        cols = QHBoxLayout()
        form.addLayout(cols)
        left = QVBoxLayout()
        right = QVBoxLayout()
        cols.addLayout(left)
        cols.addLayout(right)

        left.addWidget(QLabel("Source mod (select one)"))
        self.sources = QListWidget()
        left.addWidget(self.sources)

        right.addWidget(QLabel("Target mods (Ctrl/Shift for multiple)"))
        self.targets = QListWidget()
        self.targets.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        right.addWidget(self.targets)

        form.addWidget(QLabel("Warning message / explanation shown to users"))
        self.message = QPlainTextEdit()
        self.message.setMaximumHeight(80)
        form.addWidget(self.message)

        self.edit_rule_index = None
        self.rule_action = QPushButton("Save Rule")
        self.rule_action.clicked.connect(self.add_rule)
        form.addWidget(self.rule_action)

        self.group_tab = QWidget()
        self.tabs.addTab(self.group_tab, "Mod Groups (Choose-One / Sets)")
        gl = QVBoxLayout(self.group_tab)
        gl.addWidget(QLabel("Group name (e.g., 'Weather Overhauls' or 'Multi-Part Suite')"))
        self.group_name = QLineEdit()
        gl.addWidget(self.group_name)
        self.edit_group_id = None

        gl.addWidget(QLabel("Warning message shown if rule is broken"))
        self.group_message = QPlainTextEdit()
        self.group_message.setMaximumHeight(65)
        gl.addWidget(self.group_message)

        gl.addWidget(QLabel("Search and select mods in this group"))
        self.group_search = QLineEdit()
        gl.addWidget(self.group_search)
        self.group_members = QListWidget()
        self.group_members.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        gl.addWidget(self.group_members)

        grow = QHBoxLayout()
        gl.addLayout(grow)
        grow.addWidget(QLabel("Mode:"))
        self.require_all = QComboBox()
        self.require_all.addItems(["Choose-One (Max enabled limit)", "All-or-None (Required set)"])
        grow.addWidget(self.require_all)

        grow.addWidget(QLabel("Max enabled:"))
        self.max_enabled = QSpinBox()
        self.max_enabled.setRange(0, 100)
        self.max_enabled.setValue(1)
        grow.addWidget(self.max_enabled)

        self.group_action = QPushButton("Save Group")
        self.group_action.clicked.connect(self.add_group)
        gl.addWidget(self.group_action)

        self.library_tab = QWidget()
        self.tabs.addTab(self.library_tab, "Rules Library")
        lib = QVBoxLayout(self.library_tab)
        self.library_search = QLineEdit()
        self.library_search.setPlaceholderText("Filter existing rules and groups...")
        lib.addWidget(self.library_search)

        self.library = QListWidget()
        lib.addWidget(self.library)
        self.library.itemDoubleClicked.connect(lambda _item: self.edit_selected())
        self.library_search.textChanged.connect(self.refresh_library)

        brow = QHBoxLayout()
        lib.addLayout(brow)
        for label, fn in [
            ("Edit selected", self.edit_selected),
            ("Duplicate", self.duplicate_selected),
            ("Delete", self.delete_selected),
            ("Export JSON...", self.export_data),
            ("Import JSON...", self.import_data),
        ]:
            btn = QPushButton(label)
            btn.clicked.connect(fn)
            brow.addWidget(btn)

        rescan = QPushButton("Sync / Import Installed MO2 Mods")
        rescan.clicked.connect(self.refresh_mods)
        layout.addWidget(rescan)

        self.status = QLabel()
        layout.addWidget(self.status)

        self._selected_targets = set()
        self._selected_group = set()
        self.targets.itemSelectionChanged.connect(lambda: self._capture_selections(self.targets, "_selected_targets"))
        self.group_members.itemSelectionChanged.connect(lambda: self._capture_selections(self.group_members, "_selected_group"))
        self.search.textChanged.connect(self.filter_mods)
        self.group_search.textChanged.connect(self.filter_mods)
        self.kind.currentTextChanged.connect(self.rule_type_changed)

        self.refresh_mods()
        self.refresh_library()
        self.rule_type_changed()

    def refresh_mods(self):
        ml = self.organizer.modList()
        self.installed = {}
        for internal in ml.allMods():
            mod = ml.getMod(internal)
            if mod is None or mod.isSeparator() or mod.isOverwrite():
                continue
            try:
                name = ml.displayName(internal)
            except Exception:
                name = internal
            try:
                inst_file = os.path.basename(str(mod.installationFile() or ""))
            except Exception:
                inst_file = ""

            self.installed[internal] = name
            existing_entry = next(
                (m for m in self.data["mods"].values() if name == m.get("name") or internal in m.get("aliases", [])),
                None,
            )
            if existing_entry is None:
                cid = mod_id(name, self.data["mods"])
                try:
                    nid = int(mod.nexusId())
                except Exception:
                    nid = 0
                self.data["mods"][cid] = {
                    "name": name,
                    "aliases": [internal] if internal != name else [name],
                    "nexus_id": nid if nid > 0 else None,
                    "installation_files": [inst_file] if inst_file else [],
                }
            elif inst_file and inst_file not in existing_entry.setdefault("installation_files", []):
                existing_entry["installation_files"].append(inst_file)

        self.filter_mods()
        self.status.setText(
            f"Synced {len(self.installed)} MO2 mods | {len(self.data['mods'])} tracked mods | "
            f"{len(self.data['rules'])} rules | {len(self.data['groups'])} groups."
        )

    def _capture_selections(self, widget, attr):
        if getattr(self, "_populating", False):
            return
        chosen = getattr(self, attr)
        visible = {widget.item(i).data(Qt.ItemDataRole.UserRole) for i in range(widget.count())}
        chosen.difference_update(visible)
        chosen.update(i.data(Qt.ItemDataRole.UserRole) for i in widget.selectedItems())

    def filter_mods(self):
        self._populating = True
        try:
            def populate(widget, needle, selected):
                widget.clear()
                for cid, meta in sorted(self.data["mods"].items(), key=lambda x: x[1].get("name", "").casefold()):
                    name = meta.get("name", cid)
                    if needle.casefold() not in name.casefold():
                        continue
                    item = QListWidgetItem(name)
                    item.setData(Qt.ItemDataRole.UserRole, cid)
                    widget.addItem(item)
                    if cid in selected:
                        item.setSelected(True)

            selected_source = self.sources.currentItem()
            source_id = selected_source.data(Qt.ItemDataRole.UserRole) if selected_source else None
            populate(self.sources, self.search.text(), {source_id})
            populate(self.targets, self.search.text(), self._selected_targets)
            populate(self.group_members, self.group_search.text(), self._selected_group)
        finally:
            self._populating = False

    def _select_source(self, cid):
        self.search.clear()
        for i in range(self.sources.count()):
            if self.sources.item(i).data(Qt.ItemDataRole.UserRole) == cid:
                self.sources.setCurrentRow(i)
                break

    def rule_type_changed(self, *args):
        single = self.kind.currentText() in ("DO_NOT_DISABLE", "DO_NOT_ENABLE", "NEW_GAME_ONLY", "PERFORMANCE")
        self.targets.setEnabled(not single)

    def persist(self):
        self.data["collection_name"] = self.collection_name.text().strip() or "Stalker 2 Mod Collection"
        try:
            save_atomic(self.path, self.data)
        except Exception as e:
            QMessageBox.critical(self, "Save failed", str(e))
            return False
        self.refresh_library()
        return True

    def add_rule(self):
        source = self.sources.currentItem()
        if not source:
            QMessageBox.warning(self, "Select source", "Select one source mod.")
            return
        kind = self.kind.currentText()
        targets = list(sorted(self._selected_targets))
        if kind in ("REQUIRES", "INCOMPATIBLE", "RECOMMENDS", "NOT_RECOMMENDED", "REDUNDANT") and not targets:
            QMessageBox.warning(self, "Select targets", "Select at least one target mod.")
            return
        sid = source.data(Qt.ItemDataRole.UserRole)
        if sid in targets:
            QMessageBox.warning(self, "Invalid rule", "A mod cannot target itself.")
            return

        rule = {
            "type": kind,
            "source": sid,
            "targets": targets,
            "severity": self.severity.currentText(),
            "message": self.message.toPlainText().strip(),
        }
        if self.edit_rule_index is None:
            self.data["rules"].append(rule)
        else:
            self.data["rules"][self.edit_rule_index] = rule

        if self.persist():
            self.edit_rule_index = None
            self.rule_action.setText("Save Rule")
            self.status.setText("Rule saved to compatibility.json.")

    def add_group(self):
        name = self.group_name.text().strip()
        members = list(sorted(self._selected_group))
        if not name or len(members) < 2:
            QMessageBox.warning(self, "Incomplete group", "Enter a group name and select at least two mods.")
            return
        gid = self.edit_group_id or mod_id(name, self.data["groups"])
        group = {
            "name": name,
            "members": members,
            "message": self.group_message.toPlainText().strip() or f"Check enabled mods in {name}.",
        }
        if self.require_all.currentIndex() == 1:
            group["require_all_if_any"] = True
        else:
            group["max_enabled"] = self.max_enabled.value()

        self.data["groups"][gid] = group
        if self.persist():
            self.edit_group_id = None
            self.group_action.setText("Save Group")
            self.status.setText("Group saved to compatibility.json.")

    def refresh_library(self):
        self.library.clear()
        needle = self.library_search.text().casefold()
        for idx, r in enumerate(self.data["rules"]):
            name = self.data["mods"].get(r.get("source"), {}).get("name", r.get("source", ""))
            targets = ", ".join(self.data["mods"].get(t, {}).get("name", t) for t in r.get("targets", []))
            label = f"[{r.get('severity', 'WARNING')}] {r.get('type')} | {name} -> {targets or '(self)'}"
            if needle not in (label + " " + r.get("message", "")).casefold():
                continue
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, ("rule", idx))
            self.library.addItem(item)

        for gid, g in self.data["groups"].items():
            label = f"[GROUP] {g.get('name')} ({len(g.get('members', []))} mods)"
            member_names = " ".join(self.data["mods"].get(m, {}).get("name", m) for m in g.get("members", []))
            if needle not in (label + " " + member_names + " " + g.get("message", "")).casefold():
                continue
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, ("group", gid))
            self.library.addItem(item)

    def edit_selected(self):
        item = self.library.currentItem()
        if item is None:
            return
        typ, key = item.data(Qt.ItemDataRole.UserRole)
        if typ == "rule":
            r = self.data["rules"][key]
            self.edit_rule_index = key
            self._select_source(r.get("source"))
            kind = r.get("type", "INCOMPATIBLE")
            if self.kind.findText(kind) < 0:
                self.kind.addItem(kind)
            self.kind.setCurrentText(kind)
            self.severity.setCurrentText(r.get("severity", "WARNING"))
            self.message.setPlainText(r.get("message", ""))
            self._selected_targets = set(r.get("targets", []))
            self.filter_mods()
            self.rule_action.setText("Update Rule")
            self.tabs.setCurrentWidget(self.rule_tab)
        else:
            g = self.data["groups"][key]
            self.edit_group_id = key
            self.group_name.setText(g.get("name", ""))
            self.group_message.setPlainText(g.get("message", ""))
            self._selected_group = set(g.get("members", []))
            self.group_search.clear()
            self.filter_mods()
            self.require_all.setCurrentIndex(1 if g.get("require_all_if_any") else 0)
            self.max_enabled.setValue(int(g.get("max_enabled", 1)))
            self.group_action.setText("Update Group")
            self.tabs.setCurrentWidget(self.group_tab)

    def duplicate_selected(self):
        item = self.library.currentItem()
        if item is None:
            return
        typ, key = item.data(Qt.ItemDataRole.UserRole)
        if typ == "rule":
            self.data["rules"].append(copy.deepcopy(self.data["rules"][key]))
        else:
            new_id = mod_id(self.data["groups"][key].get("name", "group") + "_copy", self.data["groups"])
            self.data["groups"][new_id] = copy.deepcopy(self.data["groups"][key])
            self.data["groups"][new_id]["name"] += " (copy)"
        self.persist()

    def delete_selected(self):
        item = self.library.currentItem()
        if not item:
            return
        if QMessageBox.question(self, "Delete", "Delete selected rule or group?") != QMessageBox.StandardButton.Yes:
            return
        typ, key = item.data(Qt.ItemDataRole.UserRole)
        if typ == "rule":
            del self.data["rules"][key]
            self.edit_rule_index = None
        else:
            del self.data["groups"][key]
            self.edit_group_id = None
        self.persist()

    def export_data(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export rules", "compatibility.json", "JSON (*.json)")
        if path:
            try:
                self.data["collection_name"] = self.collection_name.text().strip() or "Stalker 2 Mod Collection"
                save_atomic(path, self.data)
            except Exception as e:
                QMessageBox.critical(self, "Export failed", str(e))

    def import_data(self):
        path, _ = QFileDialog.getOpenFileName(self, "Import rule database", "", "JSON (*.json)")
        if not path:
            return
        try:
            obj = json.loads(Path(path).read_text(encoding="utf-8"))
            if not isinstance(obj.get("mods"), dict) or not isinstance(obj.get("rules"), list) or not isinstance(obj.get("groups"), dict):
                raise ValueError("Invalid JSON structure.")
        except Exception as e:
            QMessageBox.critical(self, "Invalid database", str(e))
            return
        if QMessageBox.question(self, "Replace database", "Overwrite current rules with imported file?") != QMessageBox.StandardButton.Yes:
            return
        self.data = obj
        self.collection_name.setText(self.data.get("collection_name", "Stalker 2 Mod Collection"))
        self._selected_targets.clear()
        self._selected_group.clear()
        self.edit_rule_index = None
        self.edit_group_id = None
        self.refresh_mods()
        self.persist()


class RuleEditorTool(mobase.IPluginTool):
    def name(self):
        return "Collection Compatibility - Rule Editor"

    def localizedName(self):
        return self.name()

    def author(self):
        return "Collection Author"

    def description(self):
        return "Create and manage compatibility rules for your mod collection."

    def version(self):
        return mobase.VersionInfo(1, 1, 1, 0)

    def settings(self):
        return []

    def init(self, organizer):
        self.organizer = organizer
        return True

    def displayName(self):
        return "Collection — Edit Compatibility Rules"

    def tooltip(self):
        return "Create, edit, import, and export compatibility rules."

    def icon(self):
        return QIcon()

    def display(self):
        RuleEditor(self.organizer).exec()
