"""Shared checks for text sent to any engine."""

from __future__ import annotations

from taiwan_tts.errors import TTSError


def clean_text(text: str, max_chars: int) -> str:
    """Reject empty or over-long text and return the stripped string.

    Length is counted on the raw string, before stripping, so a payload of
    spaces cannot sneak past the cap.
    """
    if len(text) > max_chars:
        raise TTSError(f"text exceeds {max_chars} characters", status_code=400)
    stripped = text.strip()
    if not stripped:
        raise TTSError("text is empty", status_code=400)
    return stripped
