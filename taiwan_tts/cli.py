"""``uv run taiwan-tts`` entry point."""

from __future__ import annotations

import logging
import sys

import uvicorn

from taiwan_tts.config import Settings
from taiwan_tts.errors import ConfigError


def main(argv: list[str] | None = None) -> int:
    del argv  # reserved; configuration is environment variables
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    try:
        settings = Settings.from_env()
    except ConfigError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(
        f"taiwan-tts http://{settings.host}:{settings.port}  engines={','.join(settings.engines) or '(none)'}",
        flush=True,
    )
    uvicorn.run(
        "taiwan_tts.app:app",
        host=settings.host,
        port=settings.port,
        log_level="info",
        access_log=True,
    )
    return 0
