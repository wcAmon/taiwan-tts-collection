"""Process environment for the localhost server."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from taiwan_tts.errors import ConfigError

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8000
DEFAULT_ENGINES = ("gua-hang",)
DEFAULT_MAX_TEXT_CHARS = 2000
DEFAULT_THREADS = 4
DEFAULT_CORS_ORIGINS = (
    "http://127.0.0.1:8000",
    "http://localhost:8000",
    "http://127.0.0.1:3000",
    "http://localhost:3000",
    "http://127.0.0.1:5173",
    "http://localhost:5173",
    "http://127.0.0.1:8080",
    "http://localhost:8080",
)


def _raw(name: str) -> str | None:
    if name not in os.environ:
        return None
    return os.environ[name]


def _positive_int(name: str, default: int, *, upper: int | None = None) -> int:
    raw = _raw(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = int(raw.strip())
    except ValueError as exc:
        raise ConfigError(f"{name} must be an integer, got {raw!r}") from exc
    if value < 1 or (upper is not None and value > upper):
        limit = f"1..{upper}" if upper is not None else ">= 1"
        raise ConfigError(f"{name} must be {limit}, got {value}")
    return value


def _csv(name: str, default: tuple[str, ...]) -> tuple[str, ...]:
    raw = _raw(name)
    if raw is None:
        return default
    # Preserve order, drop blanks and duplicates.
    seen: dict[str, None] = {}
    for part in raw.split(","):
        item = part.strip()
        if item and item not in seen:
            seen[item] = None
    return tuple(seen)


@dataclass(frozen=True)
class Settings:
    host: str
    port: int
    engines: tuple[str, ...]
    cors_origins: tuple[str, ...]
    max_text_chars: int
    threads: int

    @classmethod
    def from_env(cls) -> Settings:
        host_raw = _raw("TTS_HOST")
        host = DEFAULT_HOST if host_raw is None or host_raw.strip() == "" else host_raw.strip()
        if any(ch.isspace() for ch in host):
            raise ConfigError(f"TTS_HOST must not contain whitespace, got {host!r}")
        return cls(
            host=host,
            port=_positive_int("TTS_PORT", DEFAULT_PORT, upper=65535),
            engines=_csv("TTS_ENGINES", DEFAULT_ENGINES),
            cors_origins=_csv("TTS_CORS_ORIGINS", DEFAULT_CORS_ORIGINS),
            max_text_chars=_positive_int("TTS_MAX_TEXT_CHARS", DEFAULT_MAX_TEXT_CHARS),
            threads=_positive_int("TTS_THREADS", DEFAULT_THREADS),
        )


def resolve_model_dir(engine_id: str, marker: str | None = None) -> Path:
    """Directory for one engine's downloaded snapshot.

    ``<ENGINE>_MODEL_DIR`` (for example ``GUA_HANG_MODEL_DIR``) wins.
    ``TTS_MODEL_DIR`` is a parent folder (``TTS_MODEL_DIR/<engine>``), unless
    that folder is already the snapshot: its name is the engine id, or
    ``marker`` is already present inside it. The default is ``./models/<engine>``.
    """
    specific_name = engine_id.upper().replace("-", "_") + "_MODEL_DIR"
    specific = _raw(specific_name)
    if specific is not None and specific.strip():
        return Path(specific.strip()).expanduser().resolve()

    root_raw = _raw("TTS_MODEL_DIR")
    if root_raw is not None and root_raw.strip():
        root = Path(root_raw.strip()).expanduser().resolve()
        if marker and (root / marker).is_file():
            return root
        if root.name == engine_id:
            return root
        return root / engine_id

    return (Path.cwd() / "models" / engine_id).resolve()
