def classFactory(iface):
    from .arcmap_ui import ArcMapUI
    return ArcMapUI(iface)
