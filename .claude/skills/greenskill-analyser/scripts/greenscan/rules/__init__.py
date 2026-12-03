"""Detectors, one module per category. Importing this package registers every rule."""
import importlib

for _mod in ("cpu", "memory", "io", "network", "db", "sql", "frontend", "idle", "infra", "ai", "native_c"):
    try:
        importlib.import_module(f"{__name__}.{_mod}")
    except ModuleNotFoundError as _exc:  # modules are added progressively
        if _exc.name != f"{__name__}.{_mod}":
            raise

from . import rust_native
