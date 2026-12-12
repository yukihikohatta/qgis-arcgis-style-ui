# QGIS ArcGIS Pro-style UI

A QGIS plugin that rearranges the QGIS interface to feel familiar to ArcGIS Pro users. Tested on QGIS 4.2.3 (Windows).

## What it does

- **Ribbon.** Tabs for Map, Insert, Analysis, View, Edit and Share replace the classic toolbars. Buttons are grouped and labelled the way Pro does it (Navigate, Selection, Inquiry, Manage Edits; "Explore", "Select By Attributes", "Calculate Field" and so on).
- **Project button.** A blue Project button opens the QGIS Project menu.
- **Quick access icons.** New, Open, Save, Undo and Redo sit at the top right of the ribbon.
- **Analysis tab.** One-click Buffer, Clip, Intersect, Union, Dissolve, Spatial Join and Project, plus Model Builder, History and Python.
- **Pane names.** Layers is renamed Contents, Browser is Catalog, Processing Toolbox is Geoprocessing and Layer Styling is Symbology.
- **Pane layout.** Contents is on the left. Catalog, Geoprocessing and Symbology are stacked as tabs on the right. Attribute tables open docked under the map.
- **Light theme.** A light grey frame, white panes and a blue accent colour.

Every button runs QGIS's own action or processing algorithm. Only the arrangement and labels change.

## Install

1. Copy the `arcpro_ui` folder into your QGIS profile's plugin folder:
   - Windows: `%APPDATA%\QGIS\QGIS4\profiles\<profile>\python\plugins\` (use `QGIS3` for QGIS 3.x)
   - Linux: `~/.local/share/QGIS/QGIS4/profiles/<profile>/python/plugins/`
   - macOS: `~/Library/Application Support/QGIS/QGIS4/profiles/<profile>/python/plugins/`
2. Restart QGIS and enable **ArcGIS Pro Style UI** in Plugins → Manage and Install Plugins.

Tip: install the plugin in a separate user profile (Settings → User Profiles → New Profile) so your normal QGIS setup stays as it is.

## Usage

- The Pro-style layout is applied automatically the first time the plugin loads.
- To restore it later, use View tab → **Reset Panes**, or Plugins → ArcGIS Pro Style → Reset to ArcGIS Pro Layout.
- The classic toolbars are hidden, not removed. Right-click the menu bar to show any of them again.
- To customise the ribbon, edit `arcpro_ui/arcpro_ui.py`. Buttons are looked up by QGIS action names such as `mActionPan`.
- To change the colours, edit the files in `arcpro_ui/theme/`.

## Disclaimer

This plugin is not affiliated with or endorsed by Esri. ArcGIS and ArcGIS Pro are trademarks of Esri.

## License

MIT. See [LICENSE](LICENSE).
