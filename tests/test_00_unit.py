"""Config, text limits, and the engine registry. These do not load weights."""

from __future__ import annotations

from pathlib import Path

import pytest

from taiwan_tts.config import Settings, resolve_model_dir
from taiwan_tts.engines.registry import build_engines, known_engine_ids
from taiwan_tts.errors import ConfigError, TTSError
from taiwan_tts.text import clean_text


def test_default_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("TTS_HOST", "TTS_PORT", "TTS_ENGINES", "TTS_MAX_TEXT_CHARS", "TTS_THREADS"):
        monkeypatch.delenv(name, raising=False)
    settings = Settings.from_env()
    assert settings.host == "127.0.0.1"
    assert settings.port == 8000
    assert settings.engines == ("gua-hang",)
    assert settings.max_text_chars == 2000
    assert settings.threads == 4


def test_rejects_bad_port(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TTS_PORT", "0")
    with pytest.raises(ConfigError):
        Settings.from_env()


def test_model_dir_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GUA_HANG_MODEL_DIR", raising=False)
    monkeypatch.delenv("TTS_MODEL_DIR", raising=False)
    assert resolve_model_dir("gua-hang", "gua_hang_tts.py") == Path.cwd() / "models" / "gua-hang"


def test_model_dir_parent_and_explicit(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("GUA_HANG_MODEL_DIR", raising=False)
    parent = tmp_path / "models"
    monkeypatch.setenv("TTS_MODEL_DIR", str(parent))
    assert resolve_model_dir("gua-hang", "gua_hang_tts.py") == parent / "gua-hang"

    named = tmp_path / "gua-hang"
    monkeypatch.setenv("TTS_MODEL_DIR", str(named))
    assert resolve_model_dir("gua-hang", "gua_hang_tts.py") == named

    snapshot = tmp_path / "custom-name"
    snapshot.mkdir()
    (snapshot / "gua_hang_tts.py").write_text("# marker\n", encoding="utf-8")
    monkeypatch.setenv("TTS_MODEL_DIR", str(snapshot))
    assert resolve_model_dir("gua-hang", "gua_hang_tts.py") == snapshot

    explicit = tmp_path / "elsewhere"
    monkeypatch.setenv("GUA_HANG_MODEL_DIR", str(explicit))
    assert resolve_model_dir("gua-hang", "gua_hang_tts.py") == explicit


def test_clean_text() -> None:
    assert clean_text("  歹勢。  ", 20) == "歹勢。"
    with pytest.raises(TTSError, match="empty"):
        clean_text("   ", 20)
    with pytest.raises(TTSError, match="exceeds"):
        clean_text("啊" * 21, 20)


def test_registry_lists_gua_hang() -> None:
    assert "gua-hang" in known_engine_ids()


def test_unknown_engine_is_config_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TTS_ENGINES", "not-a-voice")
    with pytest.raises(ConfigError, match="unknown engine"):
        build_engines(Settings.from_env())


def test_sandhi_options(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TTS_ENGINES", "gua-hang")
    engine = build_engines(Settings.from_env())[0]
    assert engine.normalize_options({}) == {"sandhi": "learned"}
    assert engine.normalize_options({"sandhi": "rules"}) == {"sandhi": "rules"}
    with pytest.raises(TTSError, match="sandhi"):
        engine.normalize_options({"sandhi": "c2"})
    with pytest.raises(TTSError, match="unknown option"):
        engine.normalize_options({"accent": "moe"})
    assert engine.sample_rate == 24000
    assert engine.supports_tailo is True
