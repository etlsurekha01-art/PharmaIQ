def test_import_pharmaiq():
    import importlib
    pkg = importlib.import_module("pharmaiq")
    assert hasattr(pkg, "__version__")
