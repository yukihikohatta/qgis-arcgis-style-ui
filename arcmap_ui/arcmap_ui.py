"""ArcMap 10.x-style menus, toolbars and window layout for QGIS.

Menu items and toolbar buttons are QGIS's own actions (looked up by
objectName), processing algorithms, or panel toggles; only the names and
arrangement follow ArcMap. The original QGIS menus stay reachable under
the "QGIS" menu.
"""

import os

from qgis.PyQt.QtCore import Qt, QSize, QTimer
from qgis.PyQt.QtGui import QColor, QPalette
from qgis.PyQt.QtWidgets import (
    QAction,
    QDockWidget,
    QMenu,
    QTabWidget,
    QToolBar,
    QToolButton,
)
from qgis.core import QgsApplication, QgsMessageLog, QgsProject, QgsSettings

SETTINGS_KEY = "arcmap_ui/layout_applied_v1"
TAG = "ArcMap 10.8 Style"

# Pane objectName -> ArcMap window name
PANE_NAMES = {
    "Layers": "Table Of Contents",
    "Browser": "Catalog",
    "ProcessingToolbox": "ArcToolbox",
    "LayerStyling": "Symbology",
    "ResultsViewer": "Results",
    "MessageLog": "Messages",
    "Overview": "Overview",
}

SEP = "-"


class ArcMapUI:
    def __init__(self, iface):
        self.iface = iface
        self.mw = iface.mainWindow()
        self.toolbars = []
        self.menus = []
        self.hidden_menu_actions = []
        self.own_actions = []
        self.reset_action = None
        self._built = False
        self._old_palette = None

    # ------------------------------------------------------------------ setup
    def initGui(self):
        self.reset_action = QAction("Reset to ArcMap Layout", self.mw)
        self.reset_action.triggered.connect(self.apply_layout)
        self.iface.addPluginToMenu(TAG, self.reset_action)
        if self.mw.isVisible():
            QTimer.singleShot(0, self._late_init)
        else:
            self.iface.initializationCompleted.connect(self._late_init)

    def _late_init(self):
        if self._built:
            return
        self._built = True
        self._apply_theme()
        self._rename_panes()
        self._build_toolbars()
        self._build_menus()
        # ArcMap shows Catalog / ArcToolbox as tabs on the right edge.
        # Tab position is not part of the saved window state, so set it each start.
        self.mw.setTabPosition(Qt.DockWidgetArea.RightDockWidgetArea, QTabWidget.TabPosition.East)

        settings = QgsSettings()
        if not settings.value(SETTINGS_KEY, False, type=bool):
            self.apply_layout()
            settings.setValue(SETTINGS_KEY, True)
        else:
            # Our toolbars are created after QGIS restored the window, so
            # restore again to put them back where the user left them.
            state = settings.value("UI/state")
            if state:
                self.mw.restoreState(state)

    def unload(self):
        try:
            self.iface.initializationCompleted.disconnect(self._late_init)
        except (TypeError, RuntimeError):
            pass
        if self.reset_action:
            self.iface.removePluginMenu(TAG, self.reset_action)
        bar = self.mw.menuBar()
        for menu in self.menus:
            bar.removeAction(menu.menuAction())
        for action in self.hidden_menu_actions:
            action.setVisible(True)
        for tb in self.toolbars:
            self.mw.removeToolBar(tb)
            tb.deleteLater()
        self.menus, self.toolbars, self.hidden_menu_actions = [], [], []
        if self._old_palette is not None:
            app = QgsApplication.instance()
            app.setPalette(self._old_palette)
            app.setStyleSheet(self._old_qss)

    # ----------------------------------------------------------------- theme
    def _apply_theme(self):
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
            QgsMessageLog.logMessage(f"Theme not applied: {err}", TAG)

    # --------------------------------------------------------------- lookups
    def a(self, name):
        return self.mw.findChild(QAction, name)

    def dock(self, name):
        return self.mw.findChild(QDockWidget, name)

    def d(self, name):
        dock = self.dock(name)
        return dock.toggleViewAction() if dock else None

    def p(self, alg_id, text=None):
        algorithm = QgsApplication.processingRegistry().algorithmById(alg_id)
        if algorithm is None:
            return None

        def run():
            import processing

            processing.execAlgorithmDialog(alg_id)

        return self.own(text or algorithm.displayName(), run, icon=algorithm.icon())

    def own(self, text, slot, icon_name=None, icon=None):
        if icon is None and icon_name:
            icon = QgsApplication.getThemeIcon(icon_name)
        action = QAction(text, self.mw)
        if icon is not None:
            action.setIcon(icon)
        action.triggered.connect(slot)
        self.own_actions.append(action)
        return action

    # ------------------------------------------------------- own commands
    def _fixed_zoom(self, factor):
        canvas = self.iface.mapCanvas()
        canvas.zoomByFactor(factor)

    def _data_view(self):
        self.iface.mapCanvas().setFocus()

    def _layout_view(self):
        layouts = QgsProject.instance().layoutManager().printLayouts()
        if layouts:
            self.iface.openLayoutDesigner(layouts[0])
        else:
            action = self.a("mActionNewPrintLayout")
            if action:
                action.trigger()

    def _find(self):
        from qgis.gui import QgsLocatorWidget

        locator = self.mw.findChild(QgsLocatorWidget)
        if locator:
            locator.search("")

    def _toggle_status_bar(self, checked):
        self.mw.statusBar().setVisible(checked)

    # -------------------------------------------------------------- toolbars
    def _toolbar(self, obj, title, items):
        tb = QToolBar(title, self.mw)
        tb.setObjectName(obj)
        tb.setIconSize(QSize(16, 16))
        for item in items:
            if item == SEP:
                tb.addSeparator()
            elif isinstance(item, QToolButton):
                tb.addWidget(item)
            elif item is not None:
                tb.addAction(item)
        self.toolbars.append(tb)
        return tb

    def _menu_button(self, text, menu):
        btn = QToolButton()
        btn.setObjectName("ArcMapMenuButton")
        btn.setText(text)
        btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        btn.setMenu(menu)
        return btn

    def _icon_for_pane(self, dock_name, icon_names, fallback_action):
        """Panel toggles have no icon; give them one so toolbars stay icon-only."""
        from qgis.PyQt.QtCore import QFile

        toggle = self.d(dock_name)
        if toggle is None or not toggle.icon().isNull():
            return
        for name in icon_names:
            if QFile.exists(":/images/themes/default" + name):
                toggle.setIcon(QgsApplication.getThemeIcon(name))
                return
        fallback = self.a(fallback_action)
        if fallback is not None:
            toggle.setIcon(fallback.icon())

    def _build_toolbars(self):
        a, d, p, own = self.a, self.d, self.p, self.own

        self._icon_for_pane("Layers", ["/mIconLayerTree.svg", "/mActionLayerTree.svg"], "mActionShowAllLayers")
        self._icon_for_pane("Browser", ["/mIconBrowser.svg", "/mActionBrowser.svg"], "mActionDataSourceManager")
        self._icon_for_pane("VertexEditor", ["/mActionVertexToolActiveLayer.svg"], "mActionVertexToolActiveLayer")

        self.fixed_zoom_in = own("Fixed Zoom In", lambda: self._fixed_zoom(0.75), "/mActionZoomIn.svg")
        self.fixed_zoom_out = own("Fixed Zoom Out", lambda: self._fixed_zoom(1 / 0.75), "/mActionZoomOut.svg")
        self.find_action = own("Find", self._find, "/search.svg")
        self.layout_view = own("Layout View", self._layout_view, "/mActionNewLayout.svg")
        self.data_view = own("Data View", self._data_view, "/mActionShowAllLayers.svg")

        standard = self._toolbar("ArcMapStandard", "Standard", [
            a("mActionNewProject"), a("mActionOpenProject"), a("mActionSaveProject"),
            a("mActionNewPrintLayout"), SEP,
            a("mActionCutFeatures"), a("mActionCopyFeatures"), a("mActionPasteFeatures"),
            a("mActionDeleteSelected"), SEP,
            a("mActionUndo"), a("mActionRedo"), SEP,
            a("mActionDataSourceManager"), a("mActionAddXyzLayer"), SEP,
            None,  # Editor toolbar toggle added below
            d("Layers"), d("Browser"), a("toolboxAction"),
            a("mActionShowPythonDialog"), a("modelerAction"),
        ])

        tools = self._toolbar("ArcMapTools", "Tools", [
            a("mActionZoomIn"), a("mActionZoomOut"),
            self.fixed_zoom_in, self.fixed_zoom_out,
            a("mActionPan"), a("mActionZoomFullExtent"),
            a("mActionZoomLast"), a("mActionZoomNext"), SEP,
            a("mActionSelectFeatures"), a("mActionDeselectAll"),
            a("mActionSelectAnnotation"), SEP,
            a("mActionIdentify"), self.find_action, a("mActionMeasure"),
            a("mActionMapTips"), a("mActionTemporalController"),
        ])

        edit_menu = QMenu("Editor", self.mw)
        for item in [
            a("mActionToggleEditing"), a("mActionSaveLayerEdits"), a("mActionRollbackEdits"), SEP,
            a("mActionMoveFeature"), a("mActionSplitFeatures"), a("mActionMergeFeatures"),
            a("mActionReshapeFeatures"), a("mActionOffsetCurve"), SEP,
            a("mActionSnappingOptions"), d("AdvancedDigitizingTools"), SEP,
            a("mActionOptions"),
        ]:
            if item == SEP:
                edit_menu.addSeparator()
            elif item is not None:
                edit_menu.addAction(item)
        self.editor_menu = edit_menu

        editor = self._toolbar("ArcMapEditor", "Editor", [
            self._menu_button("Editor ▾", edit_menu),
            a("mActionVertexTool"), a("mActionAddFeature"), SEP,
            a("mActionSplitFeatures"), a("mActionRotateFeature"), a("mActionReshapeFeatures"), SEP,
            a("mActionMultiEditAttributes"), d("VertexEditor"), SEP,
            a("EnableSnappingAction"),
        ])
        # Pro and ArcMap both show the Editor toolbar toggle on Standard.
        editor_toggle = editor.toggleViewAction()
        editor_toggle.setIcon(QgsApplication.getThemeIcon("/mActionToggleEditing.svg"))
        standard.insertAction(d("Layers") or None, editor_toggle)

        draw = self._toolbar("ArcMapDraw", "Draw", [
            a("mActionSelectAnnotation"), a("mActionModifyAnnotation"), SEP,
            a("mActionTextAnnotationatPoint"), a("mActionMarkerAnnotation"),
            a("mActionLineAnnotation"), a("mActionPolygonAnnotation"),
            a("mActionPictureAnnotation"), SEP,
            a("mActionCreateAnnotationLayer"),
        ])

        views = self._toolbar("ArcMapViews", "Data/Layout View", [
            self.data_view, self.layout_view, a("mActionDraw") or a("mActionRefresh"),
        ])

        mw = self.mw
        mw.addToolBarBreak(Qt.ToolBarArea.TopToolBarArea)
        mw.addToolBar(Qt.ToolBarArea.TopToolBarArea, standard)
        mw.addToolBar(Qt.ToolBarArea.TopToolBarArea, tools)
        mw.addToolBarBreak(Qt.ToolBarArea.TopToolBarArea)
        mw.addToolBar(Qt.ToolBarArea.TopToolBarArea, editor)
        mw.addToolBar(Qt.ToolBarArea.BottomToolBarArea, views)
        mw.addToolBar(Qt.ToolBarArea.BottomToolBarArea, draw)

    # ----------------------------------------------------------------- menus
    def _fill(self, menu, entries):
        for e in entries:
            if e == SEP:
                menu.addSeparator()
            elif isinstance(e, QMenu):
                menu.addMenu(e)
            elif isinstance(e, tuple):
                sub = QMenu(e[0], menu)
                self._fill(sub, e[1])
                if sub.actions():
                    menu.addMenu(sub)
            elif e is not None:
                menu.addAction(e)
        return menu

    def _toolbars_menu(self, parent):
        menu = QMenu("Toolbars", parent)

        def populate():
            menu.clear()
            for tb in self.toolbars:
                menu.addAction(tb.toggleViewAction())
            menu.addSeparator()
            others = [
                t for t in self.mw.findChildren(QToolBar)
                if t.parent() is self.mw and t not in self.toolbars and t.windowTitle()
            ]
            for tb in sorted(others, key=lambda t: t.windowTitle().lower()):
                menu.addAction(tb.toggleViewAction())

        menu.aboutToShow.connect(populate)
        return menu

    def _proxy(self, original, parent):
        """A submenu that mirrors one of the hidden QGIS menus."""
        proxy = QMenu(original.title().replace("&", ""), parent)

        def populate():
            original.aboutToShow.emit()
            proxy.clear()
            proxy.addActions(original.actions())

        proxy.aboutToShow.connect(populate)
        return proxy

    def _build_menus(self):
        a, d, p = self.a, self.d, self.p
        bar = self.mw.menuBar()

        originals = [act for act in bar.actions() if act.isVisible()]
        qgis_menus = [act.menu() for act in originals if act.menu() is not None]
        help_menu = self.mw.findChild(QMenu, "mHelpMenu")
        recent = self.mw.findChild(QMenu, "mRecentProjectsMenu")

        self.status_bar_action = QAction("Status Bar", self.mw)
        self.status_bar_action.setCheckable(True)
        self.status_bar_action.setChecked(self.mw.statusBar().isVisible())
        self.status_bar_action.toggled.connect(self._toggle_status_bar)
        self.own_actions.append(self.status_bar_action)

        def m(title, entries):
            return self._fill(QMenu(title, bar), entries)

        file_menu = m("&File", [
            a("mActionNewProject"), a("mActionOpenProject"), a("mActionSaveProject"),
            a("mActionSaveProjectAs"), SEP,
            ("Add Data", [a("mActionDataSourceManager"), a("mActionAddXyzLayer"),
                          a("mActionAddOgrLayer"), a("mActionAddRasterLayer"),
                          a("mActionAddDelimitedText"), a("mActionAddAfsLayer")]),
            SEP,
            a("mActionShowLayoutManager"), a("mActionNewPrintLayout"),
            ("Export Map", [a("mActionSaveMapAsImage"), a("mActionSaveMapAsPdf"),
                            a("mActionDxfExport")]),
            SEP,
            a("mActionProjectProperties"),
            recent, SEP,
            a("mActionExit"),
        ])

        edit_menu = m("&Edit", [
            a("mActionUndo"), a("mActionRedo"), SEP,
            a("mActionCutFeatures"), a("mActionCopyFeatures"), a("mActionPasteFeatures"),
            a("mActionDeleteSelected"), SEP,
            a("mActionSelectAll"), a("mActionInvertSelection"), SEP,
            self.find_action,
        ])

        view_menu = m("&View", [
            self.data_view, self.layout_view, SEP,
            ("Zoom Data", [a("mActionZoomIn"), a("mActionZoomOut"),
                           self.fixed_zoom_in, self.fixed_zoom_out,
                           a("mActionZoomFullExtent"), a("mActionZoomLast"),
                           a("mActionZoomNext")]),
            a("mActionShowBookmarks"), SEP,
            self._toolbars_menu(bar), self.status_bar_action, SEP,
            a("mActionToggleFullScreen"), a("mActionRefresh"), SEP,
            a("mActionProjectProperties"),
        ])

        bookmarks_menu = m("&Bookmarks", [
            a("mActionNewBookmark"), a("mActionShowBookmarkManager"),
        ])

        insert_menu = m("&Insert", [
            a("mActionNewMapCanvas"), a("mActionNew3DMapCanvas"), SEP,
            a("mActionDecorationTitle"), a("mActionTextAnnotationatPoint"), SEP,
            a("mActionDecorationNorthArrow"), a("mActionDecorationScaleBar"),
            a("mActionDecorationGrid"), a("mActionDecorationCopyright"), SEP,
            a("mActionDecorationImage"), a("mActionPictureAnnotation"),
        ])

        selection_menu = m("&Selection", [
            a("mActionSelectByExpression"), p("native:selectbylocation", "Select By Location..."),
            a("mActionSelectPolygon"), SEP,
            a("mActionZoomToSelected"), a("mActionPanToSelected"),
            a("mActionStatisticalSummary"), SEP,
            a("mActionDeselectAll"), a("mActionSelectAll"), a("mActionInvertSelection"),
        ])

        geo_menu = m("&Geoprocessing", [
            p("native:buffer", "Buffer"), p("native:clip", "Clip"),
            p("native:intersection", "Intersect"), p("native:union", "Union"),
            p("native:mergevectorlayers", "Merge"), p("native:dissolve", "Dissolve"),
            SEP,
            a("toolboxAction"), a("resultsViewer") or d("ResultsViewer"),
            a("modelerAction"), a("mActionShowPythonDialog"), SEP,
            a("historyAction"),
        ])

        customize_menu = m("&Customize", [
            self._toolbars_menu(bar), SEP,
            a("mActionManagePlugins"), a("mActionCustomization"),
            a("mActionConfigureShortcuts"), a("mActionStyleManager"), SEP,
            self.reset_action, SEP,
            a("mActionOptions"),
        ])

        windows_menu = m("&Windows", [
            d("Overview"), d("MessageLog"), a("mActionNewMapCanvas"), SEP,
            d("Layers"), d("Browser"), d("ProcessingToolbox"),
            d("LayerStyling"), d("ResultsViewer"), d("BookmarksDockWidget"),
        ])

        qgis_menu = QMenu("&QGIS", bar)
        for menu in qgis_menus:
            if menu is not help_menu:
                qgis_menu.addMenu(self._proxy(menu, qgis_menu))

        ours = [file_menu, edit_menu, view_menu, bookmarks_menu, insert_menu,
                selection_menu, geo_menu, customize_menu, windows_menu]
        if help_menu is not None:
            ours.append(self._proxy(help_menu, bar))
        ours.append(qgis_menu)

        for act in originals:
            act.setVisible(False)
            self.hidden_menu_actions.append(act)
        for menu in ours:
            bar.addMenu(menu)
        self.menus = ours

    # ----------------------------------------------------------------- panes
    def _rename_panes(self):
        for obj, title in PANE_NAMES.items():
            dock = self.dock(obj)
            if dock:
                dock.setWindowTitle(title)

    def apply_layout(self):
        mw = self.mw

        for tb in mw.findChildren(QToolBar):
            if tb.parent() is mw:
                tb.setVisible(tb in self.toolbars)

        left_names = ["Layers"]
        right_names = ["Browser", "ProcessingToolbox"]

        for dock in mw.findChildren(QDockWidget):
            if dock.parent() is mw and dock.objectName() not in left_names + right_names:
                dock.setVisible(False)

        left = [self.dock(n) for n in left_names if self.dock(n)]
        right = [self.dock(n) for n in right_names if self.dock(n)]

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

        if left:
            mw.resizeDocks(left[:1], [260], Qt.Orientation.Horizontal)
        if right:
            mw.resizeDocks(right[:1], [280], Qt.Orientation.Horizontal)

        self.mw.statusBar().setVisible(True)
        self.status_bar_action.setChecked(True)
