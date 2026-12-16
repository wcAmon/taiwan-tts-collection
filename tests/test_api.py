"""HTTP API against the real gua-hang snapshot (download + CPU synthesis)."""

from __future__ import annotations

import io
import wave

import pytest
from fastapi.testclient import TestClient

from taiwan_tts.app import create_app

TAILO = "gua2 bin5-a2-tsai3 tsa2-khi2 lak8 tiam2 puann3 to7 ai3 tshut4-mng5."
SHORT = "歹勢，我毋知影。"
SHORT_TAILO = "phainn2-se3, gua2 m7 tsai1-iann2."
LONG = "我明仔載早起6點半就愛出門。"


@pytest.fixture(scope="session")
def client() -> TestClient:
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client


def _wav_ok(content: bytes) -> None:
    assert content[:4] == b"RIFF"
    assert content[8:12] == b"WAVE"
    with wave.open(io.BytesIO(content)) as handle:
        assert handle.getframerate() == 24000
        assert handle.getnchannels() == 1
        assert handle.getsampwidth() == 2
        assert handle.getnframes() > 1000


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["engines"] == ["gua-hang"]


def test_engines(client: TestClient) -> None:
    response = client.get("/engines")
    assert response.status_code == 200
    engines = response.json()["engines"]
    assert len(engines) == 1
    engine = engines[0]
    assert engine["id"] == "gua-hang"
    assert "nan" in engine["languages"]
    assert "nan-TW" in engine["languages"]
    assert engine["sample_rate"] == 24000
    assert engine["license"] == "CC-BY-SA-4.0"
    assert "Ryanjelly/gua-hang-taigi-tts" in engine["attribution"]
    assert engine["model_revision"] == "c436620d4d06566b3d2cbef76ea152906dc3f34c"
    sandhi = next(opt for opt in engine["options"] if opt["name"] == "sandhi")
    assert sandhi["choices"] == ["learned", "rules"]
    assert sandhi["default"] == "learned"
    assert engine["supports_tailo"] is True


def test_docs(client: TestClient) -> None:
    assert client.get("/docs").status_code == 200
    spec = client.get("/openapi.json")
    assert spec.status_code == 200
    paths = spec.json()["paths"]
    for path in ("/health", "/engines", "/tts", "/tailo", "/transcribe"):
        assert path in paths


def test_index(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "<textarea" in response.text
    assert "sandhi" in response.text


def test_tailo_sentence(client: TestClient) -> None:
    response = client.post("/tailo", json={"text": LONG})
    assert response.status_code == 200
    body = response.json()
    assert body["engine"] == "gua-hang"
    assert body["tailo"] == TAILO
    assert body["options"]["sandhi"] == "learned"

    rules = client.post("/tailo", json={"text": LONG, "options": {"sandhi": "rules"}})
    assert rules.status_code == 200
    assert rules.json()["tailo"] == TAILO

    alias = client.post("/transcribe", json={"text": LONG})
    assert alias.status_code == 200
    assert alias.json()["tailo"] == TAILO

    short = client.post("/tailo", json={"text": SHORT})
    assert short.status_code == 200
    assert short.json()["tailo"] == SHORT_TAILO


def test_synthesize_wav(client: TestClient) -> None:
    response = client.post(
        "/tts",
        json={"text": SHORT, "engine": "gua-hang", "options": {"sandhi": "learned"}},
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("audio/wav")
    _wav_ok(response.content)

    via_get = client.get("/tts", params={"text": SHORT, "engine": "gua-hang", "sandhi": "rules"})
    assert via_get.status_code == 200
    assert via_get.headers["content-type"].startswith("audio/wav")
    _wav_ok(via_get.content)


def test_rejects_bad_requests(client: TestClient) -> None:
    assert client.post("/tts", json={"text": ""}).status_code == 400
    assert client.post("/tts", json={"text": "   "}).status_code == 400
    assert client.get("/tts", params={"text": "  "}).status_code == 400
    assert client.post("/tailo", json={"text": ""}).status_code == 400
    assert client.post("/tts", json={"text": "啊" * 2001}).status_code == 400
    unknown = client.post("/tts", json={"text": SHORT, "engine": "no-such"})
    assert unknown.status_code == 404
    assert "unknown engine" in unknown.json()["detail"]
    assert client.get("/tts", params={"text": SHORT, "engine": "no-such"}).status_code == 404
    bad_sandhi = client.post("/tts", json={"text": SHORT, "options": {"sandhi": "nope"}})
    assert bad_sandhi.status_code == 400
    assert client.post("/tts", json={"text": SHORT, "sandhi": "learned"}).status_code == 422
    dropped = client.post("/tts", json={"text": "call"})
    assert dropped.status_code == 422
    assert client.post("/tailo", json={"text": "Google"}).status_code == 422


def test_cors_localhost(client: TestClient) -> None:
    response = client.get("/health", headers={"Origin": "http://localhost:3000"})
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"
