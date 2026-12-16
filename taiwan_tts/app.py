"""FastAPI application. Engines are loaded once in the lifespan."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel, ConfigDict, Field

from taiwan_tts import __version__
from taiwan_tts.config import Settings
from taiwan_tts.engines.base import TTSEngine
from taiwan_tts.engines.registry import build_engines
from taiwan_tts.errors import ConfigError, TTSError
from taiwan_tts.text import clean_text

log = logging.getLogger(__name__)

_STATIC = Path(__file__).resolve().parent / "static" / "index.html"

_WAV_RESPONSE = {
    200: {
        "content": {"audio/wav": {}},
        "description": "16-bit PCM WAV. gua-hang is 24 kHz mono.",
    },
    400: {"description": "Empty text, text too long, or invalid options."},
    404: {"description": "Unknown or disabled engine."},
    422: {"description": "The front end produced no speech, or the JSON shape is invalid."},
}


class TTSRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(description="Text for the engine. gua-hang expects Taigi Han characters.")
    engine: str = Field(default="gua-hang", description="Engine id. Default gua-hang.")
    options: dict[str, str] = Field(
        default_factory=dict,
        description='Engine options. gua-hang accepts {"sandhi": "learned"} or {"sandhi": "rules"}.',
    )


class TailoRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str
    engine: str = "gua-hang"
    options: dict[str, str] = Field(default_factory=dict)


class TailoResponse(BaseModel):
    engine: str
    text: str
    tailo: str
    options: dict[str, str]


class EngineOptionModel(BaseModel):
    name: str
    type: str
    description: str
    choices: list[str] | None = None
    default: str | None = None


class EngineModel(BaseModel):
    id: str
    name: str
    languages: list[str]
    description: str
    sample_rate: int
    license: str
    attribution: str
    options: list[EngineOptionModel]
    supports_tailo: bool
    model_repo: str | None = None
    model_revision: str | None = None


class EnginesResponse(BaseModel):
    engines: list[EngineModel]


class HealthResponse(BaseModel):
    status: str
    engines: list[str]


def _engine(request: Request, engine_id: str) -> TTSEngine:
    engines: dict[str, TTSEngine] = request.app.state.engines
    engine = engines.get(engine_id)
    if engine is None:
        enabled = ", ".join(engines) or "(none)"
        raise TTSError(f"unknown engine: {engine_id}. enabled: {enabled}", status_code=404)
    return engine


def _checked_text(request: Request, text: str) -> str:
    settings: Settings = request.app.state.settings
    return clean_text(text, settings.max_text_chars)


def _wav_response(wav: bytes) -> Response:
    return Response(
        content=wav,
        media_type="audio/wav",
        headers={
            "Content-Disposition": 'inline; filename="speech.wav"',
            "Cache-Control": "no-store",
        },
    )


def create_app() -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        settings = Settings.from_env()
        try:
            engines = build_engines(settings)
        except ConfigError as exc:
            raise RuntimeError(str(exc)) from exc
        loaded: dict[str, TTSEngine] = {}
        for engine in engines:
            log.info("preparing engine %s", engine.id)
            engine.download()
            engine.load()
            loaded[engine.id] = engine
        app.state.settings = settings
        app.state.engines = loaded
        log.info("ready: %s", ", ".join(loaded) or "(no engines)")
        yield
        app.state.engines = {}

    app = FastAPI(
        title="Taiwan TTS Collection",
        version=__version__,
        summary="Localhost API for Taiwanese-language text-to-speech engines.",
        description=(
            "One HTTP API in front of plug-in TTS engines. "
            "The server binds to loopback by default and loads each enabled engine once. "
            "This wrapper is MIT. Each engine's weights and the audio it produces "
            "stay under that model's licence. gua-hang is CC BY-SA 4.0."
        ),
        lifespan=lifespan,
    )

    @app.exception_handler(TTSError)
    async def _tts_error(_request: Request, exc: TTSError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})

    @app.exception_handler(ConfigError)
    async def _config_error(_request: Request, exc: ConfigError) -> JSONResponse:
        return JSONResponse(status_code=500, content={"detail": str(exc)})

    def _cors_origins() -> list[str]:
        # Built when the app is created, before lifespan, so tests can set
        # TTS_CORS_ORIGINS and then call create_app().
        try:
            settings = Settings.from_env()
        except ConfigError:
            return []
        origins = list(settings.cors_origins)
        for origin in (
            f"http://127.0.0.1:{settings.port}",
            f"http://localhost:{settings.port}",
        ):
            if origin not in origins:
                origins.append(origin)
        return origins

    app.add_middleware(
        CORSMiddleware,
        allow_origins=_cors_origins(),
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(_STATIC, media_type="text/html; charset=utf-8")

    @app.get("/favicon.ico", include_in_schema=False)
    def favicon() -> Response:
        return Response(status_code=204)

    @app.get("/health", response_model=HealthResponse)
    def health(request: Request) -> HealthResponse:
        engines: dict[str, TTSEngine] = request.app.state.engines
        return HealthResponse(status="ok", engines=list(engines))

    @app.get("/engines", response_model=EnginesResponse)
    def engines(request: Request) -> EnginesResponse:
        loaded: dict[str, TTSEngine] = request.app.state.engines
        return EnginesResponse(engines=[EngineModel.model_validate(e.describe()) for e in loaded.values()])

    @app.post("/tts", responses=_WAV_RESPONSE)
    def tts_post(request: Request, body: TTSRequest) -> Response:
        engine = _engine(request, body.engine)
        text = _checked_text(request, body.text)
        log.info("POST /tts engine=%s chars=%d", engine.id, len(text))
        return _wav_response(engine.synthesize(text, body.options))

    @app.get("/tts", responses=_WAV_RESPONSE)
    def tts_get(
        request: Request,
        text: str = Query(description="Text for the engine."),
        engine: str = Query(default="gua-hang"),
        sandhi: str | None = Query(default=None, description="gua-hang tone sandhi: learned or rules."),
    ) -> Response:
        engine_obj = _engine(request, engine)
        cleaned = _checked_text(request, text)
        options: dict[str, str] = {}
        if sandhi is not None and sandhi.strip():
            options["sandhi"] = sandhi.strip()
        log.info("GET /tts engine=%s chars=%d", engine_obj.id, len(cleaned))
        return _wav_response(engine_obj.synthesize(cleaned, options))

    def _tailo_response(request: Request, body: TailoRequest) -> TailoResponse:
        engine = _engine(request, body.engine)
        text = _checked_text(request, body.text)
        options = engine.normalize_options(body.options)
        reading = engine.tailo(text, options)
        return TailoResponse(engine=engine.id, text=text, tailo=reading, options=options)

    @app.post("/tailo", response_model=TailoResponse)
    def tailo(request: Request, body: TailoRequest) -> TailoResponse:
        """Tâi-lô from the engine front end. gua-hang reads Han characters, numbers, dates, and times."""
        return _tailo_response(request, body)

    @app.post("/transcribe", response_model=TailoResponse, include_in_schema=True)
    def transcribe(request: Request, body: TailoRequest) -> TailoResponse:
        """Alias of POST /tailo."""
        return _tailo_response(request, body)

    return app


app = create_app()
