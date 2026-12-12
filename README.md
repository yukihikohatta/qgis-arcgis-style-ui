# QGIS ArcGIS-style UIs

Two QGIS plugins that rearrange the QGIS interface to feel familiar to Esri users. Both were tested on QGIS 4.2.3 (Windows).

| Plugin | Folder | Looks like |
|---|---|---|
| ArcGIS Pro Style UI | [`arcpro_ui`](arcpro_ui) | ArcGIS Pro: tabbed ribbon, light theme with blue accents |
| ArcMap 10.8 Style UI | [`arcmap_ui`](arcmap_ui) | ArcMap 10.x: classic menus and toolbars, grey theme |

Every button and menu item runs QGIS's own action or processing algorithm. Only the arrangement and labels change. Install one plugin per QGIS profile; they aren't meant to run together.

## ArcGIS Pro Style UI (`arcpro_ui`)

- **Ribbon.** Tabs for Map, Insert, Analysis, View, Edit and Share replace the classic toolbars. Buttons are grouped and labelled the way Pro does it (Navigate, Selection, Inquiry, Manage Edits; "Explore", "Select By Attributes", "Calculate Field" and so on).
- **Project button.** A blue Project button opens the QGIS Project menu.
- **Quick access icons.** New, Open, Save, Undo and Redo sit at the top right of the ribbon.
- **Analysis tab.** One-click Buffer, Clip, Intersect, Union, Dissolve, Spatial Join and Project, plus Model Builder, History and Python.
- **Pane names.** Layers is renamed Contents, Browser is Catalog, Processing Toolbox is Geoprocessing and Layer Styling is Symbology.
- **Pane layout.** Contents is on the left. Catalog, Geoprocessing and Symbology are stacked as tabs on the right. Attribute tables open docked under the map.
- **Reset.** View tab → Reset Panes, or Plugins → ArcGIS Pro Style → Reset to ArcGIS Pro Layout.

## ArcMap 10.8 Style UI (`arcmap_ui`)

- **Menu bar.** ArcMap's menus: File, Edit, View, Bookmarks, Insert, Selection, Geoprocessing, Customize, Windows and Help. The original QGIS menus (Layer, Vector, Raster, Plugins, Settings and so on) are kept under a **QGIS** menu.
- **Toolbars.** Small icons, arranged like ArcMap:
  - **Standard:** New, Open, Save, Print, Cut, Copy, Paste, Delete, Undo, Redo and Add Data, plus toggles for Editor, Table Of Contents, Catalog, ArcToolbox, Python and ModelBuilder.
  - **Tools:** Zoom In and Out, Fixed Zoom In and Out, Pan, Full Extent, Back and Forward, Select, Clear Selection, Identify, Find, Measure and Time Slider.
  - **Editor:** an "Editor ▾" dropdown (Start/Stop Editing, Save Edits and more), then Edit, Create Features, Split, Rotate, Reshape, Attributes and Snapping.
  - **Draw:** along the bottom, next to Data View and Layout View buttons.
- **Panes.** Table Of Contents is on the left. Catalog and ArcToolbox are tabs down the right edge, like ArcMap's side tabs.
- **Differences from ArcMap.** "Layout View" opens a QGIS print layout window, and "Find" opens the QGIS search box.
- **Reset.** Customize → Reset to ArcMap Layout.

## Install

1. Copy the plugin folder (`arcpro_ui` or `arcmap_ui`) into your QGIS profile's plugin folder:
   - Windows: `%APPDATA%\QGIS\QGIS4\profiles\<profile>\python\plugins\` (use `QGIS3` for QGIS 3.x)
   - Linux: `~/.local/share/QGIS/QGIS4/profiles/<profile>/python/plugins/`
   - macOS: `~/Library/Application Support/QGIS/QGIS4/profiles/<profile>/python/plugins/`
2. Restart QGIS and enable the plugin in Plugins → Manage and Install Plugins. With the ArcMap plugin active, this is under QGIS → Plugins.

Tip: give each style its own user profile (Settings → User Profiles → New Profile). Your normal QGIS setup stays as it is, and you can switch styles from the same menu.

## Usage

- The layout is applied automatically the first time a plugin loads. Later, QGIS remembers where you move panes and toolbars.
- Hidden QGIS toolbars aren't removed. Right-click the menu bar to show them, or use View → Toolbars in the ArcMap plugin.
- To customise buttons or menus, edit the plugin's `.py` file. Buttons are looked up by QGIS action names such as `mActionPan`.
- To change the colours, edit the files in the plugin's `theme/` folder.

## Disclaimer

These plugins are not affiliated with or endorsed by Esri. ArcGIS, ArcGIS Pro and ArcMap are trademarks of Esri.

## License

MIT. See [LICENSE](LICENSE).
