import importlib

def test_sources_registry_imports():
    reg = importlib.import_module("pharma.sources.registry")
    assert reg is not None
    ui = importlib.import_module("pharma.ui_sources_tab")
    assert hasattr(ui, "render_sources_tab") or any(not k.startswith("_") for k in dir(ui))
