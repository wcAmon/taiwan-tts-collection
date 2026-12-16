"""Find engine classes and build the ones this process should load."""

from __future__ import annotations

import importlib
import pkgutil

from taiwan_tts.config import Settings
from taiwan_tts.engines.base import TTSEngine
from taiwan_tts.errors import ConfigError

_REGISTRY: dict[str, type[TTSEngine]] = {}
_LOADED = False


def register(engine_id: str):
    """Class decorator. ``engine_id`` must match the class attribute ``id``."""

    def deco(cls: type[TTSEngine]) -> type[TTSEngine]:
        declared = getattr(cls, "id", None)
        if declared != engine_id:
            raise RuntimeError(
                f"{cls.__name__}.id is {declared!r}, but it was registered as {engine_id!r}"
            )
        previous = _REGISTRY.get(engine_id)
        if previous is not None and previous is not cls:
            raise RuntimeError(f"engine id already registered: {engine_id}")
        _REGISTRY[engine_id] = cls
        return cls

    return deco


def _ensure_imports() -> None:
    global _LOADED
    if _LOADED:
        return
    # Mark first so a plugin that calls back into the registry cannot recurse.
    _LOADED = True
    import taiwan_tts.engines as pkg

    for mod in pkgutil.iter_modules(pkg.__path__):
        if mod.name in {"base", "registry"} or mod.name.startswith("_"):
            continue
        importlib.import_module(f"{pkg.__name__}.{mod.name}")


def known_engine_ids() -> tuple[str, ...]:
    _ensure_imports()
    return tuple(sorted(_REGISTRY))


def build_engines(settings: Settings) -> list[TTSEngine]:
    _ensure_imports()
    if not settings.engines:
        return []
    unknown = [engine_id for engine_id in settings.engines if engine_id not in _REGISTRY]
    if unknown:
        known = ", ".join(sorted(_REGISTRY)) or "(none)"
        raise ConfigError(
            "unknown engine(s): " + ", ".join(unknown) + f". known: {known}"
        )
    return [_REGISTRY[engine_id](settings) for engine_id in settings.engines]
