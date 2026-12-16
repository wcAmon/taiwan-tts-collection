"""Errors that map onto HTTP responses."""

from __future__ import annotations


class ConfigError(ValueError):
    """Invalid environment or configuration."""


class TTSError(Exception):
    """A request or engine failure with an HTTP status code."""

    def __init__(self, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.detail = detail
        self.status_code = status_code
