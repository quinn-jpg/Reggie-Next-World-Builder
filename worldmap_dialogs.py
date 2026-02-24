"""
worldmap_dialogs.py
===================
PyQt5 dialogs for the World Map Editor feature in Reggie-Next.

How to wire into reggie.py
---------------------------
1. Import at the top of reggie.py:
       from worldmap_dialogs import WorldMapEditorDialog

2. Add a menu action:
       worldMapAct = QtWidgets.QAction('World Map Editor...', self)
       worldMapAct.triggered.connect(self.handleWorldMapEditor)
       self.levelMenu.addAction(worldMapAct)

3. Add the handler method to your main window class:
       def handleWorldMapEditor(self):
           path = os.path.join(self.gamePath, 'Object', 'RouteInfo.arc')
           WorldMapEditorDialog(path, parent=self).exec()
"""

import os
from PyQt6 import QtCore, QtGui, QtWidgets
from worldmap import WorldMapManager, WorldMap, LevelNode

# ---------------------------------------------------------------------------
# Node ID naming conventions (for the helper tooltip)
# ---------------------------------------------------------------------------
NODE_ID_HELP = (
    "Node ID naming conventions:\n"
    "  W{n}01, W{n}02 …  Normal levels (e.g. W101 = World 1-1)\n"
    "  W{n}T0            Tower\n"
    "  W{n}C0            Castle\n"
    "  W{n}G0            Ghost House\n"
    "  W{n}W0            Cannon\n"
    "  W{n}K0, K1 …      Toad House\n"
    "  W{n}A0            Airship\n"
    "  W{n}X0            Bonus level\n"
    "  W{n}S0            World start point (do not duplicate)"
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _warning_label(text: str) -> QtWidgets.QLabel:
    lbl = QtWidgets.QLabel(text)
    lbl.setWordWrap(True)
    lbl.setStyleSheet(
        "background:#fff3cd;color:#856404;border:1px solid #ffc107;"
        "border-radius:4px;padding:6px;"
    )
    return lbl


def _section(text: str) -> QtWidgets.QLabel:
    lbl = QtWidgets.QLabel(f"<b>{text}</b>")
    return lbl


def _node_label(node: LevelNode) -> str:
    """Human-readable label for a node, used in combo boxes."""
    paths = ", ".join(node.open_paths) if node.open_paths else "—"
    return f"{node.node_id}  (opens: {paths})"


# ---------------------------------------------------------------------------
# AddLevelDialog
# ---------------------------------------------------------------------------

class AddLevelDialog(QtWidgets.QDialog):
    """
    Dialog for adding a new level node to an existing world map segment.

    After exec() == Accepted, read .result_data:
        {
            "node_id":      str,   e.g. "W108"
            "open_paths":   list,  node IDs unlocked by normal exit
            "secret_paths": list,  node IDs unlocked by secret exit
            "flags":        str,   event/demo flags (usually "")
        }
    """

    def __init__(self, world_map: WorldMap, parent=None):
        super().__init__(parent)
        self.world_map = world_map
        self.result_data = None
        self.setWindowTitle(f"Add Level — World {world_map.world}{world_map.segment}")
        self.setMinimumWidth(460)
        self._build_ui()

    def _existing_ids(self):
        return {n.node_id for n in self.world_map.nodes}

    def _build_ui(self):
        layout = QtWidgets.QVBoxLayout(self)
        layout.setSpacing(10)

        # ── Node identity ──────────────────────────────────────────────
        layout.addWidget(_section("Node Identity"))

        form = QtWidgets.QFormLayout()
        form.setLabelAlignment(QtCore.Qt.AlignmentFlag.AlignRight)

        self.nodeIdEdit = QtWidgets.QLineEdit()
        self.nodeIdEdit.setPlaceholderText(f"e.g. W{self.world_map.world}08")
        self.nodeIdEdit.setToolTip(NODE_ID_HELP)
        self.nodeIdEdit.textChanged.connect(self._validate)
        form.addRow("Node ID:", self.nodeIdEdit)

        self.flagsEdit = QtWidgets.QLineEdit()
        self.flagsEdit.setPlaceholderText("Leave blank unless you know what this does")
        self.flagsEdit.setToolTip(
            "Demo/event flags. Examples seen in game data: 'demo1', 'demo2', 'kuribo2,stop'.\n"
            "Leave blank for a standard level node."
        )
        form.addRow("Flags:", self.flagsEdit)

        layout.addLayout(form)

        self.conflictWarning = _warning_label("⚠ A node with this ID already exists.")
        self.conflictWarning.setVisible(False)
        layout.addWidget(self.conflictWarning)

        # ── Open paths (normal exit) ───────────────────────────────────
        layout.addWidget(_section("Normal Exit — opens these nodes"))
        layout.addWidget(QtWidgets.QLabel(
            "Which nodes become reachable after the player completes this level normally?\n"
            "Select all that apply. Usually 1 node (the next level)."
        ))

        self.openPathsList = QtWidgets.QListWidget()
        self.openPathsList.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.MultiSelection)
        self.openPathsList.setMaximumHeight(120)
        for node in self.world_map.nodes:
            self.openPathsList.addItem(node.node_id)
        layout.addWidget(self.openPathsList)

        # ── Secret paths ──────────────────────────────────────────────
        layout.addWidget(_section("Secret Exit — opens these nodes (optional)"))

        self.secretPathsList = QtWidgets.QListWidget()
        self.secretPathsList.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.MultiSelection)
        self.secretPathsList.setMaximumHeight(80)
        for node in self.world_map.nodes:
            self.secretPathsList.addItem(node.node_id)
        layout.addWidget(self.secretPathsList)

        # ── Buttons ───────────────────────────────────────────────────
        buttons = QtWidgets.QDialogButtonBox(
            QtWidgets.QDialogButtonBox.StandardButton.Ok | QtWidgets.QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        self.okButton = buttons.button(QtWidgets.QDialogButtonBox.StandardButton.Ok)
        self.okButton.setEnabled(False)
        layout.addWidget(buttons)

    def _validate(self):
        node_id = self.nodeIdEdit.text().strip()
        conflict = node_id in self._existing_ids()
        empty = len(node_id) == 0
        self.conflictWarning.setVisible(conflict)
        self.okButton.setEnabled(bool(node_id) and not conflict)

    def _selected_items(self, list_widget) -> list:
        return [item.text() for item in list_widget.selectedItems()]

    def _on_accept(self):
        self.result_data = {
            "node_id":      self.nodeIdEdit.text().strip(),
            "open_paths":   self._selected_items(self.openPathsList),
            "secret_paths": self._selected_items(self.secretPathsList),
            "flags":        self.flagsEdit.text().strip(),
        }
        self.accept()


# ---------------------------------------------------------------------------
# AddWorldDialog
# ---------------------------------------------------------------------------

class AddWorldDialog(QtWidgets.QDialog):
    """
    Dialog for creating a brand-new world map entry.

    After exec() == Accepted, read .result_data:
        { "world_num": int, "segment": str }
    """

    def __init__(self, existing_keys: list, parent=None):
        super().__init__(parent)
        self.existing_keys = existing_keys
        self.result_data = None
        self.setWindowTitle("Create New World Map")
        self.setMinimumWidth(380)
        self._build_ui()

    def _build_ui(self):
        layout = QtWidgets.QVBoxLayout(self)
        layout.setSpacing(10)

        layout.addWidget(_section("New World Map"))
        layout.addWidget(QtWidgets.QLabel(
            "Creates a new empty world map entry in RouteInfo.arc.\n"
            "You can add level nodes after creation."
        ))

        form = QtWidgets.QFormLayout()
        form.setLabelAlignment(QtCore.Qt.AlignmentFlag.AlignRight)

        self.worldSpin = QtWidgets.QSpinBox()
        self.worldSpin.setRange(1, 99)
        self.worldSpin.setValue(
            max((k[0] for k in self.existing_keys), default=0) + 1
        )
        self.worldSpin.valueChanged.connect(self._check_conflict)
        form.addRow("World number:", self.worldSpin)

        self.segmentEdit = QtWidgets.QLineEdit("")
        self.segmentEdit.setMaxLength(2)
        self.segmentEdit.setPlaceholderText('Leave blank, or "a", "b" for split worlds')
        self.segmentEdit.setToolTip(
            "Only needed for worlds split into multiple map screens,\n"
            "like World 3 which uses pointW3a.csv and pointW3b.csv."
        )
        self.segmentEdit.textChanged.connect(self._check_conflict)
        form.addRow("Segment suffix:", self.segmentEdit)

        layout.addLayout(form)

        self.conflictWarning = _warning_label(
            "⚠ This world/segment already exists in RouteInfo.arc."
        )
        self.conflictWarning.setVisible(False)
        layout.addWidget(self.conflictWarning)

        buttons = QtWidgets.QDialogButtonBox(
            QtWidgets.QDialogButtonBox.StandardButton.Ok | QtWidgets.QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        self.okButton = buttons.button(QtWidgets.QDialogButtonBox.StandardButton.Ok)
        layout.addWidget(buttons)

        self._check_conflict()

    def _check_conflict(self):
        key = (self.worldSpin.value(), self.segmentEdit.text().strip())
        conflict = key in self.existing_keys
        self.conflictWarning.setVisible(conflict)
        self.okButton.setEnabled(not conflict)

    def _on_accept(self):
        self.result_data = {
            "world_num": self.worldSpin.value(),
            "segment":   self.segmentEdit.text().strip(),
        }
        self.accept()


# ---------------------------------------------------------------------------
# WorldMapEditorDialog  (main dialog)
# ---------------------------------------------------------------------------

class WorldMapEditorDialog(QtWidgets.QDialog):
    """
    Main World Map Editor dialog.

    Args:
        route_info_path: Filesystem path to RouteInfo.arc
        parent: Parent QWidget
    """

    def __init__(self, route_info_path: str, parent=None):
        super().__init__(parent)
        self.route_info_path = route_info_path
        self.mgr = WorldMapManager()
        self._dirty = False

        self.setWindowTitle("World Map Editor")
        self.setMinimumSize(750, 540)
        self._build_ui()
        self._load_arc()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self):
        main = QtWidgets.QVBoxLayout(self)
        main.setSpacing(4)
        main.setContentsMargins(8, 8, 8, 8)

        splitter = QtWidgets.QSplitter(QtCore.Qt.Orientation.Horizontal)

        # ── Left: world list ──────────────────────────────────────────
        leftWidget = QtWidgets.QWidget()
        leftLayout = QtWidgets.QVBoxLayout(leftWidget)
        leftLayout.setContentsMargins(0, 0, 4, 0)
        leftLayout.setSpacing(4)
        leftLayout.addWidget(_section("Worlds"))

        self.worldList = QtWidgets.QListWidget()
        self.worldList.currentRowChanged.connect(self._on_world_selected)
        self.worldList.itemDoubleClicked.connect(self._on_world_double_clicked)
        leftLayout.addWidget(self.worldList)

        self.addWorldBtn = QtWidgets.QPushButton("+ New World")
        self.addWorldBtn.clicked.connect(self._on_add_world)
        leftLayout.addWidget(self.addWorldBtn)

        splitter.addWidget(leftWidget)

        # ── Right: node table ─────────────────────────────────────────
        rightWidget = QtWidgets.QWidget()
        rightLayout = QtWidgets.QVBoxLayout(rightWidget)
        rightLayout.setContentsMargins(4, 0, 0, 0)
        rightLayout.setSpacing(4)

        # Header row: "Level Nodes" label + node/route counts on the right
        headerRow = QtWidgets.QHBoxLayout()
        headerRow.addWidget(_section("Level Nodes"))
        headerRow.addStretch()
        self.nodeCountLabel = QtWidgets.QLabel("")
        self.nodeCountLabel.setStyleSheet("color:#555;font-size:11px;")
        headerRow.addWidget(self.nodeCountLabel)
        rightLayout.addLayout(headerRow)

        self.nodeTable = QtWidgets.QTableWidget()
        self.nodeTable.setColumnCount(4)
        self.nodeTable.setHorizontalHeaderLabels([
            "Index", "Node ID", "Normal Exit →", "Secret Exit →"
        ])
        self.nodeTable.horizontalHeader().setStretchLastSection(True)
        self.nodeTable.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows)
        self.nodeTable.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.nodeTable.setAlternatingRowColors(True)
        self.nodeTable.verticalHeader().setVisible(False)
        rightLayout.addWidget(self.nodeTable)

        self.addLevelBtn = QtWidgets.QPushButton("+ Add Level Node")
        self.addLevelBtn.setEnabled(False)
        self.addLevelBtn.clicked.connect(self._on_add_level)
        rightLayout.addWidget(self.addLevelBtn)

        splitter.addWidget(rightWidget)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([180, 560])
        main.addWidget(splitter)

        # ── Bottom bar ────────────────────────────────────────────────
        bottomBar = QtWidgets.QHBoxLayout()
        bottomBar.setSpacing(6)

        self.infoLabel = QtWidgets.QLabel("")
        self.infoLabel.setStyleSheet("color:#555;font-size:11px;")
        bottomBar.addWidget(self.infoLabel)

        self.statusLabel = QtWidgets.QLabel("")
        self.statusLabel.setStyleSheet("color:#198754;font-size:11px;")
        bottomBar.addWidget(self.statusLabel)

        bottomBar.addStretch()

        koopatlasBtnWidget = QtWidgets.QPushButton("🗺  Open Koopatlas")
        koopatlasBtnWidget.clicked.connect(self._on_open_koopatlas)
        bottomBar.addWidget(koopatlasBtnWidget)


        self.saveBtn = QtWidgets.QPushButton("💾  Save RouteInfo.arc")
        self.saveBtn.setEnabled(False)
        self.saveBtn.setStyleSheet(
            "QPushButton{background:#0d6efd;color:white;padding:6px 16px;"
            "border-radius:4px;font-weight:bold;}"
            "QPushButton:disabled{background:#aaa;color:#eee;}"
        )
        self.saveBtn.clicked.connect(self._on_save)
        bottomBar.addWidget(self.saveBtn)

        closeBtn = QtWidgets.QPushButton("Close")
        closeBtn.clicked.connect(self._on_close)
        bottomBar.addWidget(closeBtn)

        main.addLayout(bottomBar)

    # ------------------------------------------------------------------
    # Load
    # ------------------------------------------------------------------

    def _load_arc(self):
        if not os.path.isfile(self.route_info_path):
            self.infoLabel.setText(f"⚠ RouteInfo.arc not found: {self.route_info_path}")
            self.infoLabel.setStyleSheet("color:red;font-size:11px;")
            return
        try:
            with open(self.route_info_path, "rb") as f:
                self.mgr.load(f.read())
        except Exception as e:
            self.infoLabel.setText(f"⚠ Failed to load: {e}")
            self.infoLabel.setStyleSheet("color:red;font-size:11px;")
            return

        self.infoLabel.setText(
            f"{os.path.basename(self.route_info_path)}  —  {len(self.mgr.worlds)} world segments"
        )
        self.infoLabel.setStyleSheet("color:#555;font-size:11px;")
        self._populate_world_list()

    def _populate_world_list(self):
        self.worldList.clear()
        for world_num, segment in sorted(self.mgr.worlds.keys()):
            wmap = self.mgr.worlds[(world_num, segment)]
            lvl = len(wmap.level_nodes())
            total = len(wmap.nodes)
            self.worldList.addItem(
                f"W{world_num}{segment}  ({lvl} levels / {total} nodes)"
            )
        if self.worldList.count():
            self.worldList.setCurrentRow(0)

    def _current_world_map(self) -> WorldMap | None:
        row = self.worldList.currentRow()
        if row < 0:
            return None
        key = sorted(self.mgr.worlds.keys())[row]
        return self.mgr.worlds[key]

    # ------------------------------------------------------------------
    # World selection
    # ------------------------------------------------------------------

    def _on_world_selected(self, row: int):
        wmap = self._current_world_map()
        self.addLevelBtn.setEnabled(wmap is not None)
        if wmap is None:
            self.nodeTable.setRowCount(0)
            self.nodeCountLabel.setText("")
            return
        self._populate_node_table(wmap)

    def _on_world_double_clicked(self, item):
        wmap = self._current_world_map()
        if wmap is None:
            return
        dlg = WorldMapCanvasDialog(wmap, parent=self)
        if dlg.exec() == QtWidgets.QDialog.DialogCode.Accepted:
            self._mark_dirty()
            self._populate_node_table(wmap)
            self._refresh_world_list_item()
            self._set_status(f"World {wmap.world}{wmap.segment} updated.")

    def _populate_node_table(self, wmap: WorldMap):
        self.nodeTable.setRowCount(0)
        for node in wmap.nodes:
            r = self.nodeTable.rowCount()
            self.nodeTable.insertRow(r)

            is_route_point = not node.is_level_node()
            cells = [
                str(node.row_index),
                node.node_id,
                ", ".join(node.open_paths) if node.open_paths else "—",
                ", ".join(node.secret_paths) if node.secret_paths else "—",
            ]
            for col, val in enumerate(cells):
                item = QtWidgets.QTableWidgetItem(val)
                item.setTextAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
                # Grey out non-level route-point nodes
                if is_route_point:
                    item.setForeground(QtGui.QColor("#999"))
                self.nodeTable.setItem(r, col, item)

        self.nodeTable.resizeColumnsToContents()
        lvl_count = len(wmap.level_nodes())
        self.nodeCountLabel.setText(
            f"{lvl_count} levels  ·  {len(wmap.nodes)} nodes  ·  {len(wmap.routes)} routes"
        )

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def _on_add_world(self):
        dlg = AddWorldDialog(list(self.mgr.worlds.keys()), parent=self)
        if dlg.exec() != QtWidgets.QDialog.DialogCode.Accepted:
            return
        data = dlg.result_data
        try:
            self.mgr.create_world(data["world_num"], data["segment"])
        except ValueError as e:
            QtWidgets.QMessageBox.warning(self, "Error", str(e))
            return
        self._mark_dirty()
        self._populate_world_list()
        # Select the new world
        new_key = (data["world_num"], data["segment"])
        sorted_keys = sorted(self.mgr.worlds.keys())
        if new_key in sorted_keys:
            self.worldList.setCurrentRow(sorted_keys.index(new_key))
        self._set_status(
            f"Created World {data['world_num']}{data['segment']}. "
            "Add level nodes, then save."
        )

    def _on_add_level(self):
        wmap = self._current_world_map()
        if wmap is None:
            return
        dlg = AddLevelDialog(wmap, parent=self)
        if dlg.exec() != QtWidgets.QDialog.DialogCode.Accepted:
            return
        data = dlg.result_data
        try:
            new_node = wmap.add_level(
                node_id=data["node_id"],
                open_paths=data["open_paths"],
                secret_paths=data["secret_paths"],
                flags=data["flags"],
            )
        except ValueError as e:
            QtWidgets.QMessageBox.warning(self, "Error", str(e))
            return
        self._mark_dirty()
        self._populate_node_table(wmap)
        self._refresh_world_list_item()
        self._set_status(
            f"Added node '{new_node.node_id}' to "
            f"World {wmap.world}{wmap.segment}."
        )

    # ------------------------------------------------------------------
    # Save
    # ------------------------------------------------------------------

    def _on_open_koopatlas(self):
        """Launch Koopatlas in the background."""
        import subprocess
        koopatlas_dir = r"C:\Users\quinn\Desktop\Wii Hacks\Koopatlas-Updated"
        try:
            subprocess.Popen(
                ["python", "koopatlas.py"],
                cwd=koopatlas_dir,
                creationflags=subprocess.CREATE_NEW_CONSOLE,
            )
        except Exception as e:
            QtWidgets.QMessageBox.warning(
                self, "Koopatlas",
                f"Could not launch Koopatlas:\n{e}\n\n"
                f"Expected location:\n{koopatlas_dir}"
            )

    def _on_save(self):
        confirm = QtWidgets.QMessageBox.question(
            self,
            "Save RouteInfo.arc",
            f"Overwrite:\n{self.route_info_path}\n\n"
            "A .bak backup will be written automatically. Continue?",
            QtWidgets.QMessageBox.StandardButton.Save | QtWidgets.QMessageBox.StandardButton.Cancel,
            QtWidgets.QMessageBox.StandardButton.Cancel,
        )
        if confirm != QtWidgets.QMessageBox.StandardButton.Save:
            return
        try:
            new_bytes = self.mgr.save()
            backup_path = self.route_info_path + ".bak"
            if os.path.isfile(self.route_info_path):
                with open(self.route_info_path, "rb") as f:
                    orig = f.read()
                with open(backup_path, "wb") as f:
                    f.write(orig)
            with open(self.route_info_path, "wb") as f:
                f.write(new_bytes)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Save Failed", str(e))
            return
        self._dirty = False
        self.saveBtn.setEnabled(False)
        self._set_status(f"Saved. Backup: {backup_path}")
        QtWidgets.QMessageBox.information(
            self, "Saved",
            f"RouteInfo.arc saved.\nBackup: {backup_path}"
        )

    # ------------------------------------------------------------------
    # Close
    # ------------------------------------------------------------------

    def _on_close(self):
        if self._dirty:
            reply = QtWidgets.QMessageBox.question(
                self, "Unsaved Changes", "Close without saving?",
                QtWidgets.QMessageBox.StandardButton.Yes | QtWidgets.QMessageBox.StandardButton.No,
                QtWidgets.QMessageBox.StandardButton.No,
            )
            if reply != QtWidgets.QMessageBox.StandardButton.Yes:
                return
        self.reject()

    def closeEvent(self, event):
        if self._dirty:
            reply = QtWidgets.QMessageBox.question(
                self, "Unsaved Changes", "Close without saving?",
                QtWidgets.QMessageBox.StandardButton.Yes | QtWidgets.QMessageBox.StandardButton.No,
                QtWidgets.QMessageBox.StandardButton.No,
            )
            if reply != QtWidgets.QMessageBox.StandardButton.Yes:
                event.ignore()
                return
        event.accept()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _mark_dirty(self):
        self._dirty = True
        self.saveBtn.setEnabled(True)

    def _set_status(self, msg: str):
        self.statusLabel.setText(msg)

    def _refresh_world_list_item(self):
        row = self.worldList.currentRow()
        if row < 0:
            return
        wmap = self._current_world_map()
        if wmap is None:
            return
        lvl = len(wmap.level_nodes())
        total = len(wmap.nodes)
        self.worldList.item(row).setText(
            f"W{wmap.world}{wmap.segment}  ({lvl} levels / {total} nodes)"
        )




# ---------------------------------------------------------------------------
# WorldMapCanvas  (visual node/path editor opened by double-clicking a world)
# ---------------------------------------------------------------------------

class _NodeItem(QtWidgets.QGraphicsEllipseItem):
    """A draggable node on the world map canvas."""
    RADIUS = 14
    COLOR_LEVEL   = QtGui.QColor('#2196F3')
    COLOR_ROUTE   = QtGui.QColor('#9E9E9E')
    COLOR_CASTLE  = QtGui.QColor('#9C27B0')
    COLOR_TOWER   = QtGui.QColor('#FF9800')
    COLOR_GHOST   = QtGui.QColor('#607D8B')
    COLOR_SPECIAL = QtGui.QColor('#F44336')
    SEL_PEN       = QtGui.QPen(QtGui.QColor('#FF5722'), 3)

    def __init__(self, node: LevelNode, canvas):
        r = self.RADIUS
        super().__init__(-r, -r, r*2, r*2)
        self._node = node
        self._canvas = canvas
        self.setFlags(
            QtWidgets.QGraphicsItem.GraphicsItemFlag.ItemIsMovable |
            QtWidgets.QGraphicsItem.GraphicsItemFlag.ItemIsSelectable |
            QtWidgets.QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges
        )
        self.setZValue(10)
        self._update_color()

        # label
        self._label = QtWidgets.QGraphicsTextItem(node.node_id, self)
        self._label.setDefaultTextColor(QtGui.QColor('white'))
        font = self._label.font()
        font.setPointSize(7)
        font.setBold(True)
        self._label.setFont(font)
        br = self._label.boundingRect()
        self._label.setPos(-br.width()/2, -br.height()/2)

    def _update_color(self):
        nid = self._node.node_id
        if 'C0' in nid:
            col = self.COLOR_CASTLE
        elif 'T0' in nid:
            col = self.COLOR_TOWER
        elif 'G0' in nid:
            col = self.COLOR_GHOST
        elif nid.startswith('Fb'):
            col = self.COLOR_ROUTE
        elif any(x in nid for x in ['K0','K1','K2','A0','W0','X0','S0']):
            col = self.COLOR_SPECIAL
        else:
            col = self.COLOR_LEVEL
        self.setBrush(QtGui.QBrush(col))
        self.setPen(QtGui.QPen(col.darker(130), 2))

    def itemChange(self, change, value):
        if change == QtWidgets.QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged:
            # Update the underlying node position and redraw edges
            pos = self.scenePos()
            self._node._cols[0] = str(int(pos.x()))  # reuse col0 for X
            self._canvas._refresh_edges()
        return super().itemChange(change, value)

    def mouseDoubleClickEvent(self, event):
        self._canvas._edit_node(self)

    def contextMenuEvent(self, event):
        menu = QtWidgets.QMenu()
        menu.addAction('Edit Node...', lambda: self._canvas._edit_node(self))
        menu.addSeparator()
        menu.addAction('Delete Node', lambda: self._canvas._delete_node(self))
        menu.exec(event.screenPos())


class _EdgeItem(QtWidgets.QGraphicsLineItem):
    """A line connecting two nodes (represents a route)."""
    PEN_NORMAL = QtGui.QPen(QtGui.QColor('#78909C'), 2, QtCore.Qt.PenStyle.SolidLine)
    PEN_SECRET = QtGui.QPen(QtGui.QColor('#F44336'), 2, QtCore.Qt.PenStyle.DashLine)

    def __init__(self, src_item, dst_item, is_secret=False):
        super().__init__()
        self._src = src_item
        self._dst = dst_item
        self._is_secret = is_secret
        self.setPen(self.PEN_SECRET if is_secret else self.PEN_NORMAL)
        self.setZValue(1)
        self.update_position()

    def update_position(self):
        if self._src.scene() and self._dst.scene():
            p1 = self._src.scenePos()
            p2 = self._dst.scenePos()
            self.setLine(p1.x(), p1.y(), p2.x(), p2.y())


class WorldMapCanvasDialog(QtWidgets.QDialog):
    """
    Visual node/path editor for a single world map segment.
    Opened by double-clicking a world in WorldMapEditorDialog.
    """

    def __init__(self, wmap: WorldMap, parent=None):
        super().__init__(parent)
        self._wmap = wmap
        self._dirty = False
        self._node_items: dict = {}   # node_id -> _NodeItem
        self._edge_items: list = []

        self.setWindowTitle(f"World {wmap.world}{wmap.segment} — Map Editor")
        self.setMinimumSize(900, 600)
        self._build_ui()
        self._populate()

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------

    def _build_ui(self):
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(4)

        # Toolbar
        toolbar = QtWidgets.QHBoxLayout()

        addNodeBtn = QtWidgets.QPushButton('+ Add Node')
        addNodeBtn.clicked.connect(self._on_add_node)
        toolbar.addWidget(addNodeBtn)

        addPathBtn = QtWidgets.QPushButton('+ Connect Selected')
        addPathBtn.setToolTip('Select two nodes then click to connect them')
        addPathBtn.clicked.connect(self._on_connect_selected)
        toolbar.addWidget(addPathBtn)

        toolbar.addStretch()

        self._hintLabel = QtWidgets.QLabel('Double-click a node to edit · Right-click for options · Drag to reposition')
        self._hintLabel.setStyleSheet('color:#777;font-size:11px;')
        toolbar.addWidget(self._hintLabel)

        layout.addLayout(toolbar)

        # Legend
        legend = QtWidgets.QHBoxLayout()
        for color, label in [
            ('#2196F3', 'Level'), ('#9C27B0', 'Castle'), ('#FF9800', 'Tower'),
            ('#607D8B', 'Ghost House'), ('#F44336', 'Special'), ('#9E9E9E', 'Route Point'),
        ]:
            dot = QtWidgets.QLabel('●')
            dot.setStyleSheet(f'color:{color};font-size:16px;')
            legend.addWidget(dot)
            legend.addWidget(QtWidgets.QLabel(label))
            legend.addSpacing(8)
        legend.addStretch()
        layout.addLayout(legend)

        # Canvas
        self._scene = QtWidgets.QGraphicsScene()
        self._scene.setBackgroundBrush(QtGui.QBrush(QtGui.QColor('#1a1a2e')))
        self._view = QtWidgets.QGraphicsView(self._scene)
        self._view.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        self._view.setDragMode(QtWidgets.QGraphicsView.DragMode.RubberBandDrag)
        self._view.setTransformationAnchor(QtWidgets.QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self._view.wheelEvent = self._wheel_zoom
        layout.addWidget(self._view)

        # Bottom bar
        bar = QtWidgets.QHBoxLayout()
        self._statusLabel = QtWidgets.QLabel('')
        self._statusLabel.setStyleSheet('color:#198754;font-size:11px;')
        bar.addWidget(self._statusLabel)
        bar.addStretch()

        saveBtn = QtWidgets.QPushButton('✓  Apply Changes')
        saveBtn.setStyleSheet(
            'QPushButton{background:#198754;color:white;padding:5px 14px;'
            'border-radius:4px;font-weight:bold;}'
        )
        saveBtn.clicked.connect(self._on_apply)
        bar.addWidget(saveBtn)

        cancelBtn = QtWidgets.QPushButton('Cancel')
        cancelBtn.clicked.connect(self.reject)
        bar.addWidget(cancelBtn)

        layout.addLayout(bar)

    def _wheel_zoom(self, event):
        factor = 1.15 if event.angleDelta().y() > 0 else 1/1.15
        self._view.scale(factor, factor)

    # ------------------------------------------------------------------
    # Populate scene from world map data
    # ------------------------------------------------------------------

    def _populate(self):
        self._scene.clear()
        self._node_items.clear()
        self._edge_items.clear()

        nodes = self._wmap.nodes
        count = len(nodes)
        if count == 0:
            return

        # Arrange nodes in a grid if they have no stored position
        cols = max(1, int(count ** 0.5) + 1)
        SPACING = 100

        for i, node in enumerate(nodes):
            x = (i % cols) * SPACING + SPACING
            y = (i // cols) * SPACING + SPACING
            item = _NodeItem(node, self)
            item.setPos(x, y)
            self._scene.addItem(item)
            self._node_items[node.node_id] = item

        self._refresh_edges()
        self._view.fitInView(self._scene.itemsBoundingRect().adjusted(-40,-40,40,40),
                             QtCore.Qt.AspectRatioMode.KeepAspectRatio)

    def _refresh_edges(self):
        for edge in self._edge_items:
            if edge.scene():
                self._scene.removeItem(edge)
        self._edge_items.clear()

        for node in self._wmap.nodes:
            src = self._node_items.get(node.node_id)
            if src is None:
                continue
            for dest_id in node.open_paths:
                dst = self._node_items.get(dest_id)
                if dst:
                    edge = _EdgeItem(src, dst, is_secret=False)
                    self._scene.addItem(edge)
                    self._edge_items.append(edge)
            for dest_id in node.secret_paths:
                dst = self._node_items.get(dest_id)
                if dst:
                    edge = _EdgeItem(src, dst, is_secret=True)
                    self._scene.addItem(edge)
                    self._edge_items.append(edge)

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def _on_add_node(self):
        dlg = AddLevelDialog(self._wmap, parent=self)
        if dlg.exec() != QtWidgets.QDialog.DialogCode.Accepted:
            return
        data = dlg.result_data
        try:
            new_node = self._wmap.add_level(
                node_id=data['node_id'],
                open_paths=data['open_paths'],
                secret_paths=data['secret_paths'],
                flags=data['flags'],
            )
        except ValueError as e:
            QtWidgets.QMessageBox.warning(self, 'Error', str(e))
            return

        # Place new node in center of current view
        center = self._view.mapToScene(self._view.viewport().rect().center())
        item = _NodeItem(new_node, self)
        item.setPos(center.x(), center.y())
        self._scene.addItem(item)
        self._node_items[new_node.node_id] = item
        self._refresh_edges()
        self._dirty = True
        self._statusLabel.setText(f"Added node {new_node.node_id}")

    def _on_connect_selected(self):
        selected = [i for i in self._scene.selectedItems() if isinstance(i, _NodeItem)]
        if len(selected) != 2:
            QtWidgets.QMessageBox.information(self, 'Connect Nodes',
                'Select exactly two nodes first, then click Connect.')
            return

        src_node = selected[0]._node
        dst_node = selected[1]._node

        # Ask normal or secret
        choice, ok = QtWidgets.QInputDialog.getItem(self, 'Connection Type',
            'What type of path?', ['Normal Exit', 'Secret Exit'], 0, False)
        if not ok:
            return

        is_secret = (choice == 'Secret Exit')

        if is_secret:
            if dst_node.node_id not in src_node.secret_paths:
                src_node._cols[6] = ','.join(src_node.secret_paths + [dst_node.node_id])
        else:
            if dst_node.node_id not in src_node.open_paths:
                src_node._cols[3] = ','.join(src_node.open_paths + [dst_node.node_id])

        self._wmap.add_route(src_node.node_id, dst_node.node_id)
        self._refresh_edges()
        self._dirty = True
        self._statusLabel.setText(f"Connected {src_node.node_id} → {dst_node.node_id}")

    def _edit_node(self, item: _NodeItem):
        """Edit node properties inline."""
        node = item._node
        dlg = _EditNodeDialog(node, self._wmap, parent=self)
        if dlg.exec() == QtWidgets.QDialog.DialogCode.Accepted:
            # Update label
            item._label.setPlainText(node.node_id)
            br = item._label.boundingRect()
            item._label.setPos(-br.width()/2, -br.height()/2)
            item._update_color()
            self._refresh_edges()
            self._dirty = True
            self._statusLabel.setText(f"Updated node {node.node_id}")

    def _delete_node(self, item: _NodeItem):
        node = item._node
        reply = QtWidgets.QMessageBox.question(self, 'Delete Node',
            f"Delete node {node.node_id}?",
            QtWidgets.QMessageBox.StandardButton.Yes | QtWidgets.QMessageBox.StandardButton.No)
        if reply != QtWidgets.QMessageBox.StandardButton.Yes:
            return
        self._wmap.nodes.remove(node)
        self._node_items.pop(node.node_id, None)
        self._scene.removeItem(item)
        self._refresh_edges()
        self._dirty = True
        self._statusLabel.setText(f"Deleted node {node.node_id}")

    def _on_apply(self):
        self._dirty = False
        self.accept()


# ---------------------------------------------------------------------------
# EditNodeDialog  (edit a node's properties from the canvas)
# ---------------------------------------------------------------------------

class _EditNodeDialog(QtWidgets.QDialog):
    def __init__(self, node: LevelNode, wmap: WorldMap, parent=None):
        super().__init__(parent)
        self._node = node
        self._wmap = wmap
        self.setWindowTitle(f"Edit Node — {node.node_id}")
        self.setMinimumWidth(400)
        self._build_ui()

    def _build_ui(self):
        layout = QtWidgets.QVBoxLayout(self)
        form = QtWidgets.QFormLayout()
        form.setLabelAlignment(QtCore.Qt.AlignmentFlag.AlignRight)

        self.nodeIdEdit = QtWidgets.QLineEdit(self._node.node_id)
        form.addRow('Node ID:', self.nodeIdEdit)

        self.flagsEdit = QtWidgets.QLineEdit(self._node.flags)
        form.addRow('Flags:', self.flagsEdit)

        layout.addLayout(form)

        layout.addWidget(_section('Normal Exit — opens these nodes'))
        self.openList = QtWidgets.QListWidget()
        self.openList.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.MultiSelection)
        self.openList.setMaximumHeight(100)
        for n in self._wmap.nodes:
            if n.node_id != self._node.node_id:
                item = QtWidgets.QListWidgetItem(n.node_id)
                self.openList.addItem(item)
                if n.node_id in self._node.open_paths:
                    item.setSelected(True)
        layout.addWidget(self.openList)

        layout.addWidget(_section('Secret Exit — opens these nodes'))
        self.secretList = QtWidgets.QListWidget()
        self.secretList.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.MultiSelection)
        self.secretList.setMaximumHeight(80)
        for n in self._wmap.nodes:
            if n.node_id != self._node.node_id:
                item = QtWidgets.QListWidgetItem(n.node_id)
                self.secretList.addItem(item)
                if n.node_id in self._node.secret_paths:
                    item.setSelected(True)
        layout.addWidget(self.secretList)

        buttons = QtWidgets.QDialogButtonBox(
            QtWidgets.QDialogButtonBox.StandardButton.Ok |
            QtWidgets.QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _on_accept(self):
        self._node._cols[1] = self.nodeIdEdit.text().strip()
        self._node._cols[2] = self.flagsEdit.text().strip()
        self._node._cols[3] = ','.join(
            i.text() for i in self.openList.selectedItems()
        )
        self._node._cols[6] = ','.join(
            i.text() for i in self.secretList.selectedItems()
        )
        self.accept()

# ---------------------------------------------------------------------------
# Standalone test
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import sys
    app = QtWidgets.QApplication(sys.argv)
    arc_path = sys.argv[1] if len(sys.argv) > 1 else "RouteInfo.arc"
    dlg = WorldMapEditorDialog(arc_path)
    dlg.show()
    sys.exit(app.exec())
