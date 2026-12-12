"""ArcGIS Pro-style ribbon and pane layout for QGIS.

Every ribbon button drives an existing QGIS action (looked up by objectName),
a processing algorithm, or a dock panel's show/hide toggle, so behaviour is
exactly QGIS's own; only the arrangement and labels follow ArcGIS Pro.
"""

import os

from qgis.PyQt.QtCore import Qt, QSize, QTimer
from qgis.PyQt.QtGui import QColor, QPalette
from qgis.PyQt.QtWidgets import (
    QAction,
    QDockWidget,
    QFrame,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QTabWidget,
    QToolBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)
from qgis.core import QgsApplication, QgsSettings

SETTINGS_KEY = "arcpro_ui/layout_applied_v1"

# Pane objectName -> ArcGIS Pro name
PANE_NAMES = {
    "Layers": "Contents",
    "Browser": "Catalog",
    "ProcessingToolbox": "Geoprocessing",
    "LayerStyling": "Symbology",
    "ResultsViewer": "Results",
    "MessageLog": "Messages",
}

LARGE = 32
SMALL = 16


class ArcProUI:
    def __init__(self, iface):
        self.iface = iface
        self.mw = iface.mainWindow()
        self.ribbon_bar = None
        self.reset_action = None
        self.own_actions = []
        self._built = False

    # ------------------------------------------------------------------ setup
    def initGui(self):
        self.reset_action = QAction("Reset to ArcGIS Pro Layout", self.mw)
        self.reset_action.triggered.connect(self.apply_layout)
        self.iface.addPluginToMenu("ArcGIS Pro Style", self.reset_action)

        if self.mw.isVisible():
            # Enabled from the Plugin Manager after startup.
            QTimer.singleShot(0, self._late_init)
        else:
            self.iface.initializationCompleted.connect(self._late_init)

    def _late_init(self):
        if self._built:
            return
        self._built = True
        # QGIS sets its own UI theme during startup, so style after it.
        self._apply_theme()
        self._rename_panes()
        self._build_ribbon()
        settings = QgsSettings()
        if not settings.value(SETTINGS_KEY, False, type=bool):
            self.apply_layout()
            settings.setValue(SETTINGS_KEY, True)

    def _apply_theme(self):
        """Light frame, white panes, blue accent (theme/ folder next to this file)."""
        folder = os.path.join(os.path.dirname(__file__), "theme")
        app = QgsApplication.instance()
        try:
            variables = {}
            with open(os.path.join(folder, "variables.qss"), encoding="utf-8") as f:
                for line in f:
                    if line.startswith("@") and ":" in line:
                        key, value = line.split(":", 1)
                        variables[key.strip()] = value.strip().rstrip(";")
            with open(os.path.join(folder, "style.qss"), encoding="utf-8") as f:
                qss = f.read()
            for key in sorted(variables, key=len, reverse=True):
                qss = qss.replace(key, variables[key])

            self._old_palette = QPalette(app.palette())
            self._old_qss = app.styleSheet()
            palette = QPalette(app.palette())
            with open(os.path.join(folder, "palette.txt"), encoding="utf-8") as f:
                for line in f:
                    if ":" in line:
                        role, color = line.strip().split(":", 1)
                        palette.setColor(QPalette.ColorRole(int(role)), QColor(color))
            app.setPalette(palette)
            app.setStyleSheet(self._old_qss + "\n" + qss)
        except OSError as err:
            self._old_palette = None
            from qgis.core import QgsMessageLog
            QgsMessageLog.logMessage(f"Theme not applied: {err}", "ArcGIS Pro Style")

    def unload(self):
        if getattr(self, "_old_palette", None) is not None:
            app = QgsApplication.instance()
            app.setPalette(self._old_palette)
            app.setStyleSheet(self._old_qss)
        try:
            self.iface.initializationCompleted.disconnect(self._late_init)
        except (TypeError, RuntimeError):
            pass
        if self.reset_action:
            self.iface.removePluginMenu("ArcGIS Pro Style", self.reset_action)
        if self.ribbon_bar:
            self.mw.removeToolBar(self.ribbon_bar)
            self.ribbon_bar.deleteLater()
            self.ribbon_bar = None

    # ---------------------------------------------------------------- lookups
    def act(self, name):
        return self.mw.findChild(QAction, name)

    def dock(self, name):
        return self.mw.findChild(QDockWidget, name)

    def dock_toggle(self, name):
        d = self.dock(name)
        return d.toggleViewAction() if d else None

    def alg(self, alg_id):
        algorithm = QgsApplication.processingRegistry().algorithmById(alg_id)
        if algorithm is None:
            return None
        action = QAction(algorithm.icon(), algorithm.displayName(), self.mw)
        action.setToolTip(algorithm.displayName())

        def run():
            import processing

            processing.execAlgorithmDialog(alg_id)

        action.triggered.connect(run)
        self.own_actions.append(action)
        return action

    # ---------------------------------------------------------------- buttons
    def _button(self, action, label, large):
        if action is None:
            return None
        btn = QToolButton()
        btn.setObjectName("ArcProLarge" if large else "ArcProSmall")
        btn.setAutoRaise(True)
        size = LARGE if large else SMALL
        btn.setIconSize(QSize(size, size))
        btn.setToolButtonStyle(
            Qt.ToolButtonStyle.ToolButtonTextUnderIcon
            if large
            else Qt.ToolButtonStyle.ToolButtonTextBesideIcon
        )
        text = label or action.text().replace("&", "").replace("…", "").rstrip(".")
        btn.setText(text)
        if large:
            btn.setMinimumWidth(52)
            btn.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        else:
            btn.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)

        def sync():
            btn.setIcon(action.icon())
            btn.setEnabled(action.isEnabled())
            btn.setCheckable(action.isCheckable())
            btn.setChecked(action.isChecked())
            tip = action.toolTip() or action.text()
            shortcut = action.shortcut().toString()
            btn.setToolTip(f"{tip} ({shortcut})" if shortcut else tip)

        def clicked():
            action.trigger()
            btn.setChecked(action.isChecked())

        sync()
        action.changed.connect(sync)
        btn.clicked.connect(clicked)
        return btn

    def _group(self, title, columns):
        """columns: list of ("L", action, label) or ("S", [(action, label), ...])."""
        frame = QFrame()
        frame.setObjectName("ArcProGroup")
        outer = QVBoxLayout(frame)
        outer.setContentsMargins(4, 2, 6, 0)
        outer.setSpacing(0)
        row = QHBoxLayout()
        row.setSpacing(1)
        count = 0
        for col in columns:
            if col[0] == "L":
                b = self._button(col[1], col[2], True)
                if b:
                    row.addWidget(b)
                    count += 1
            else:
                stack = QVBoxLayout()
                stack.setSpacing(0)
                added = 0
                for action, label in col[1]:
                    b = self._button(action, label, False)
                    if b:
                        stack.addWidget(b)
                        added += 1
                if added:
                    stack.addStretch(1)
                    row.addLayout(stack)
                    count += added
        if not count:
            frame.deleteLater()
            return None
        outer.addLayout(row, 1)
        caption = QLabel(title)
        caption.setObjectName("ArcProGroupLabel")
        caption.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        outer.addWidget(caption)
        return frame

    def _tab(self, groups):
        page = QWidget()
        lay = QHBoxLayout(page)
        lay.setContentsMargins(2, 2, 2, 2)
        lay.setSpacing(4)
        for g in groups:
            if g is not None:
                lay.addWidget(g)
        lay.addStretch(1)
        return page

    # ----------------------------------------------------------------- ribbon
    def _build_ribbon(self):
        a, d, p = self.act, self.dock_toggle, self.alg
        G = self._group

        tabs = QTabWidget()
        tabs.setObjectName("ArcProRibbon")
        tabs.setDocumentMode(True)
        tabs.setUsesScrollButtons(True)

        # Blue "Project" tab -> QGIS Project menu (Pro's backstage view)
        project_btn = QToolButton()
        project_btn.setObjectName("ArcProProjectTab")
        project_btn.setText("Project")
        project_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        project_btn.setMenu(self.iface.projectMenu())
        tabs.setCornerWidget(project_btn, Qt.Corner.TopLeftCorner)

        # Quick Access Toolbar (top right)
        qat = QToolBar()
        qat.setIconSize(QSize(16, 16))
        for name in ("mActionNewProject", "mActionOpenProject", "mActionSaveProject", "mActionUndo", "mActionRedo"):
            action = a(name)
            if action:
                qat.addAction(action)
        tabs.setCornerWidget(qat, Qt.Corner.TopRightCorner)

        clipboard = G("Clipboard", [
            ("S", [(a("mActionPasteFeatures"), "Paste"),
                   (a("mActionCutFeatures"), "Cut"),
                   (a("mActionCopyFeatures"), "Copy")]),
        ])

        tabs.addTab(self._tab([
            clipboard,
            G("Navigate", [
                ("L", a("mActionPan"), "Explore"),
                ("S", [(a("mActionZoomFullExtent"), "Full Extent"),
                       (a("mActionZoomIn"), "Fixed Zoom In"),
                       (a("mActionZoomOut"), "Fixed Zoom Out")]),
                ("S", [(a("mActionZoomLast"), "Previous Extent"),
                       (a("mActionZoomNext"), "Next Extent"),
                       (a("mActionZoomToLayer"), "Zoom To Layer")]),
                ("L", a("mActionShowBookmarks"), "Bookmarks"),
            ]),
            G("Layer", [
                ("L", a("mActionDataSourceManager"), "Add\nData"),
                ("L", a("mActionAddXyzLayer"), "Basemap"),
                ("S", [(a("mActionAddOgrLayer"), "Add Vector"),
                       (a("mActionAddRasterLayer"), "Add Raster"),
                       (a("mActionAddDelimitedText"), "XY Table")]),
            ]),
            G("Selection", [
                ("L", a("mActionSelectFeatures"), "Select"),
                ("L", a("mActionSelectByExpression"), "Select By\nAttributes"),
                ("L", p("native:selectbylocation"), "Select By\nLocation"),
                ("S", [(a("mActionOpenTable"), "Attributes"),
                       (a("mActionDeselectAll"), "Clear"),
                       (a("mActionZoomToSelected"), "Zoom To")]),
            ]),
            G("Inquiry", [
                ("L", a("mActionMeasure"), "Measure"),
                ("S", [(a("mActionIdentify"), "Identify"),
                       (a("mActionMeasureArea"), "Measure Area"),
                       (a("mActionMapTips"), "Map Tips")]),
            ]),
            G("Labeling", [
                ("L", a("mActionLabeling"), "Labeling"),
                ("S", [(a("mActionShowHideLabels"), "Show/Hide"),
                       (a("mActionShowUnplacedLabels"), "Unplaced"),
                       (a("mActionPinLabels"), "Pin Labels")]),
            ]),
        ]), "Map")

        tabs.addTab(self._tab([
            G("Project", [
                ("L", a("mActionNewMapCanvas"), "New\nMap"),
                ("L", a("mActionNewPrintLayout"), "New\nLayout"),
                ("L", a("mActionNew3DMapCanvas"), "New 3D\nScene"),
                ("S", [(a("mActionShowLayoutManager"), "Layouts"),
                       (a("mActionNewReport"), "New Report"),
                       (a("mActionElevationProfile"), "Elevation Profile")]),
            ]),
            G("Layer", [
                ("L", a("mActionNewGeoPackageLayer"), "New\nLayer"),
                ("S", [(a("mActionNewVectorLayer"), "Shapefile"),
                       (a("mActionNewMemoryLayer"), "Scratch Layer"),
                       (a("mActionNewVirtualLayer"), "Virtual Layer")]),
            ]),
            G("Graphics and Text", [
                ("L", a("mActionCreateAnnotationLayer"), "New\nAnnotation"),
                ("S", [(a("mActionTextAnnotationatPoint"), "Text"),
                       (a("mActionMarkerAnnotation"), "Marker"),
                       (a("mActionPolygonAnnotation"), "Polygon")]),
            ]),
            G("Map Surrounds", [
                ("S", [(a("mActionDecorationNorthArrow"), "North Arrow"),
                       (a("mActionDecorationScaleBar"), "Scale Bar"),
                       (a("mActionDecorationTitle"), "Title")]),
                ("S", [(a("mActionDecorationGrid"), "Grid"),
                       (a("mActionDecorationCopyright"), "Copyright"),
                       (a("mActionDecorationImage"), "Picture")]),
            ]),
            G("Favorites", [
                ("L", a("mActionNewBookmark"), "New\nBookmark"),
                ("L", a("mActionStyleManager"), "Styles"),
            ]),
        ]), "Insert")

        tabs.addTab(self._tab([
            G("Geoprocessing", [
                ("L", a("toolboxAction"), "Tools"),
                ("L", a("historyAction"), "History"),
                ("L", a("modelerAction"), "Model\nBuilder"),
                ("L", a("mActionShowPythonDialog"), "Python"),
            ]),
            G("Tools", [
                ("L", p("native:buffer"), "Buffer"),
                ("L", p("native:clip"), "Clip"),
                ("L", p("native:intersection"), "Intersect"),
                ("L", p("native:union"), "Union"),
                ("L", p("native:dissolve"), "Dissolve"),
                ("L", p("native:joinattributesbylocation"), "Spatial\nJoin"),
                ("L", p("native:reprojectlayer"), "Project"),
            ]),
            G("Raster", [
                ("L", a("mActionShowRasterCalculator"), "Raster\nCalculator"),
                ("S", [(p("gdal:hillshade"), "Hillshade"),
                       (p("gdal:slope"), "Slope"),
                       (p("gdal:cliprasterbymasklayer"), "Extract by Mask")]),
            ]),
            G("Statistics", [
                ("S", [(a("mActionOpenFieldCalc"), "Calculate Field"),
                       (p("native:basicstatisticsforfields"), "Summary Statistics"),
                       (a("mActionStatisticalSummary"), "Statistics Pane")]),
            ]),
        ]), "Analysis")

        tabs.addTab(self._tab([
            G("Windows", [
                ("L", d("Layers"), "Contents"),
                ("L", d("Browser"), "Catalog\nPane"),
                ("L", a("toolboxAction") or d("ProcessingToolbox"), "Geo-\nprocessing"),
                ("L", d("LayerStyling"), "Symbology"),
                ("S", [(d("BookmarksDockWidget"), "Bookmarks"),
                       (d("Overview"), "Overview"),
                       (d("MessageLog"), "Messages")]),
                ("S", [(d("ResultsViewer"), "Results"),
                       (d("StatisticalSummaryDockWidget"), "Statistics"),
                       (d("LayerOrder"), "Drawing Order")]),
                ("L", self.reset_action, "Reset\nPanes"),
            ]),
            G("Display", [
                ("L", a("mActionToggleFullScreen"), "Full\nScreen"),
                ("S", [(a("mActionToggleMapOnly"), "Map Only"),
                       (a("mActionTogglePanelsVisibility"), "Toggle Panes"),
                       (a("mActionRefresh"), "Refresh")]),
            ]),
            G("Animation", [
                ("L", a("mActionTemporalController"), "Time"),
            ]),
            G("Customize", [
                ("S", [(a("mActionOptions"), "Options"),
                       (a("mActionCustomization"), "Customize UI"),
                       (a("mActionConfigureShortcuts"), "Shortcuts")]),
            ]),
        ]), "View")

        tabs.addTab(self._tab([
            G("Clipboard", [
                ("S", [(a("mActionPasteFeatures"), "Paste"),
                       (a("mActionCutFeatures"), "Cut"),
                       (a("mActionCopyFeatures"), "Copy")]),
            ]),
            G("Manage Edits", [
                ("L", a("mActionToggleEditing"), "Edit\nLayer"),
                ("L", a("mActionSaveLayerEdits"), "Save"),
                ("L", a("mActionRollbackEdits"), "Discard"),
                ("S", [(a("mActionUndo"), "Undo"),
                       (a("mActionRedo"), "Redo"),
                       (a("mActionSaveAllEdits"), "Save All")]),
            ]),
            G("Snapping", [
                ("L", a("EnableSnappingAction"), "Snapping"),
                ("S", [(a("mActionSnappingOptions"), "Snapping Options"),
                       (a("EnableTracingAction"), "Tracing")]),
            ]),
            G("Features", [
                ("L", a("mActionAddFeature"), "Create"),
                ("L", a("mActionVertexTool"), "Modify"),
                ("S", [(a("mActionMoveFeature"), "Move"),
                       (a("mActionRotateFeature"), "Rotate"),
                       (a("mActionDeleteSelected"), "Delete")]),
                ("S", [(a("mActionSplitFeatures"), "Split"),
                       (a("mActionMergeFeatures"), "Merge"),
                       (a("mActionReshapeFeatures"), "Reshape")]),
            ]),
            G("Selection", [
                ("L", a("mActionSelectFeatures"), "Select"),
                ("S", [(a("mActionOpenTable"), "Attributes"),
                       (a("mActionDeselectAll"), "Clear"),
                       (a("mActionMultiEditAttributes"), "Edit Attributes")]),
            ]),
            G("Tools", [
                ("L", a("mActionOpenFieldCalc"), "Calculate\nField"),
                ("S", [(d("AdvancedDigitizingTools"), "Advanced Digitizing"),
                       (d("VertexEditor"), "Vertex Editor"),
                       (d("undo/redo dock"), "Edit History")]),
            ]),
        ]), "Edit")

        tabs.addTab(self._tab([
            G("Output", [
                ("L", a("mActionSaveMapAsImage"), "Export\nMap"),
                ("L", a("mActionSaveMapAsPdf"), "Export\nPDF"),
                ("L", a("mActionDxfExport"), "Export\nDXF"),
            ]),
            G("Layout", [
                ("L", a("mActionNewPrintLayout"), "New\nLayout"),
                ("L", a("mActionShowLayoutManager"), "Layouts"),
            ]),
            G("Package", [
                ("L", a("mActionLayerSaveAs"), "Export\nLayer"),
                ("L", a("mActionSaveLayerDefinition"), "Layer\nFile"),
            ]),
        ]), "Share")

        tabs.setFixedHeight(122)

        bar = QToolBar("Ribbon", self.mw)
        bar.setObjectName("ArcProRibbonBar")
        bar.setMovable(False)
        bar.setFloatable(False)
        bar.addWidget(tabs)
        tabs.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        tops = [
            t for t in self.mw.findChildren(QToolBar)
            if t.parent() is self.mw
            and self.mw.toolBarArea(t) == Qt.ToolBarArea.TopToolBarArea
        ]
        if tops:
            first = min(tops, key=lambda t: (t.y(), t.x()))
            self.mw.insertToolBar(first, bar)
            self.mw.insertToolBarBreak(first)
        else:
            self.mw.addToolBar(Qt.ToolBarArea.TopToolBarArea, bar)
        self.ribbon_bar = bar
        self.ribbon_tabs = tabs

    # ----------------------------------------------------------------- panes
    def _rename_panes(self):
        for obj, title in PANE_NAMES.items():
            dock = self.dock(obj)
            if dock:
                dock.setWindowTitle(title)

    def apply_layout(self):
        mw = self.mw

        # Ribbon replaces the classic toolbars.
        for tb in mw.findChildren(QToolBar):
            if tb.parent() is mw and tb is not self.ribbon_bar:
                tb.setVisible(False)
        if self.ribbon_bar:
            self.ribbon_bar.setVisible(True)

        keep_left = ["Layers"]
        keep_right = ["Browser", "ProcessingToolbox", "LayerStyling"]

        for dock in mw.findChildren(QDockWidget):
            if dock.parent() is mw and dock.objectName() not in keep_left + keep_right:
                dock.setVisible(False)

        left = [self.dock(n) for n in keep_left if self.dock(n)]
        right = [self.dock(n) for n in keep_right if self.dock(n)]

        for dock in left:
            dock.setFloating(False)
            mw.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, dock)
            dock.setVisible(True)

        for dock in right:
            dock.setFloating(False)
            mw.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, dock)
            dock.setVisible(True)
        for dock in right[1:]:
            mw.tabifyDockWidget(right[0], dock)
        if right:
            right[0].raise_()

        mw.setTabPosition(Qt.DockWidgetArea.LeftDockWidgetArea, QTabWidget.TabPosition.South)
        mw.setTabPosition(Qt.DockWidgetArea.RightDockWidgetArea, QTabWidget.TabPosition.South)

        if left:
            mw.resizeDocks(left[:1], [290], Qt.Orientation.Horizontal)
        if right:
            mw.resizeDocks(right[:1], [330], Qt.Orientation.Horizontal)

        if hasattr(self, "ribbon_tabs"):
            self.ribbon_tabs.setCurrentIndex(0)

        # Attribute tables open docked under the map, as in Pro.
        QgsSettings().setValue("qgis/dockAttributeTable", True)
