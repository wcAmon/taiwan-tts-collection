#!/usr/bin/env python3
"""Download snapshots for every engine listed in TTS_ENGINES.

Weights and the author's code are stored under the engine directory
(default ``./models/<engine>``) and are not part of this repository.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

# `python scripts/download_models.py` puts scripts/ on sys.path, not the repo root.
_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from taiwan_tts.config import Settings
from taiwan_tts.engines.registry import build_engines
from taiwan_tts.errors import ConfigError, TTSError


def main(argv: list[str] | None = None) -> int:
    del argv
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    try:
        settings = Settings.from_env()
        engines = build_engines(settings)
    except ConfigError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if not engines:
        print("TTS_ENGINES is empty; nothing to download")
        return 0
    for engine in engines:
        print(f"download {engine.id} -> {engine.model_dir()}")
        try:
            engine.download()
        except TTSError as exc:
            print(f"error: {exc.detail}", file=sys.stderr)
            return 1
        print(f"ready {engine.id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
