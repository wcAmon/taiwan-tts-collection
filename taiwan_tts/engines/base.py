"""Common interface for TTS engines.

A new engine is a module in this package. On import it calls ``register``
with a ``TTSEngine`` subclass. The server loads each enabled engine once
during startup and serializes inference with a lock.
"""

from __future__ import annotations

import threading
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Mapping

from taiwan_tts.config import Settings, resolve_model_dir
from taiwan_tts.errors import TTSError


@dataclass(frozen=True)
class EngineOption:
    name: str
    type: str
    description: str
    choices: tuple[str, ...] | None = None
    default: str | None = None

    def as_dict(self) -> dict[str, object]:
        return {
            "name": self.name,
            "type": self.type,
            "description": self.description,
            "choices": None if self.choices is None else list(self.choices),
            "default": self.default,
        }


class TTSEngine(ABC):
    """One loaded voice (or voice family) behind the HTTP API.

    Subclasses implement ``download``, ``_load``, and ``_synthesize``.
    ``synthesize`` and ``tailo`` hold ``self._lock`` for the whole call, so
    those hooks do not need their own lock and must not call back into
    ``synthesize`` or ``tailo``.
    """

    id: str
    name: str
    languages: tuple[str, ...]
    description: str
    sample_rate: int
    license: str
    attribution: str
    options: tuple[EngineOption, ...] = ()
    supports_tailo: bool = False
    # File that shows this directory is already the engine snapshot.
    snapshot_marker: str | None = None

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._lock = threading.Lock()
        self._loaded = False

    def model_dir(self):
        return resolve_model_dir(self.id, self.snapshot_marker)

    def download(self) -> None:
        """Fetch weights and the author's code. Default: nothing to fetch."""

    def load(self) -> None:
        if self._loaded:
            return
        self._load()
        self._loaded = True

    @abstractmethod
    def _load(self) -> None:
        """Import models and keep them on this instance."""

    def normalize_options(self, options: Mapping[str, str] | None) -> dict[str, str]:
        raw = dict(options or {})
        known = {opt.name: opt for opt in self.options}
        unknown = sorted(set(raw) - set(known))
        if unknown:
            raise TTSError(
                "unknown option(s): " + ", ".join(unknown),
                status_code=400,
            )
        out: dict[str, str] = {}
        for opt in self.options:
            if opt.name in raw:
                value = raw[opt.name]
            else:
                value = opt.default
            if value is None:
                continue
            if not isinstance(value, str):
                raise TTSError(f"option {opt.name} must be a string", status_code=400)
            if opt.choices is not None and value not in opt.choices:
                joined = ", ".join(opt.choices)
                raise TTSError(f"{opt.name} must be one of: {joined}", status_code=400)
            out[opt.name] = value
        return out

    def synthesize(self, text: str, options: Mapping[str, str] | None = None) -> bytes:
        if not self._loaded:
            raise TTSError(f"engine {self.id!r} is not loaded", status_code=500)
        opts = self.normalize_options(options)
        with self._lock:
            return self._synthesize(text, opts)

    @abstractmethod
    def _synthesize(self, text: str, options: dict[str, str]) -> bytes:
        """Return a WAV byte string."""

    def tailo(self, text: str, options: Mapping[str, str] | None = None) -> str:
        if not self.supports_tailo:
            raise TTSError(
                f"engine {self.id!r} does not provide Tâi-lô",
                status_code=400,
            )
        if not self._loaded:
            raise TTSError(f"engine {self.id!r} is not loaded", status_code=500)
        opts = self.normalize_options(options)
        with self._lock:
            return self._tailo(text, opts)

    def _tailo(self, text: str, options: dict[str, str]) -> str:
        raise TTSError(
            f"engine {self.id!r} does not provide Tâi-lô",
            status_code=400,
        )

    def describe(self) -> dict[str, object]:
        info: dict[str, object] = {
            "id": self.id,
            "name": self.name,
            "languages": list(self.languages),
            "description": self.description,
            "sample_rate": self.sample_rate,
            "license": self.license,
            "attribution": self.attribution,
            "options": [opt.as_dict() for opt in self.options],
            "supports_tailo": self.supports_tailo,
        }
        info.update(self.extra_info())
        return info

    def extra_info(self) -> dict[str, object]:
        return {}
