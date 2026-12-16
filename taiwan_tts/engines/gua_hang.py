"""Guā-hâng (外行) Taigi TTS, driven from a local Hugging Face snapshot.

The author's code and weights stay out of this repository. ``download``
fetches a pinned revision of ``Ryanjelly/gua-hang-taigi-tts`` into the
engine directory, and ``_load`` imports ``GuaHangTTS`` from that directory.

``learned`` and ``rules`` are two acoustic checkpoints (c2 and c1). Both are
loaded at startup so a request can pick either one without a second load.
"""

from __future__ import annotations

import importlib.util
import logging
import os
import sys
import threading
from pathlib import Path

from taiwan_tts.audio import float_to_wav
from taiwan_tts.engines.base import EngineOption, TTSEngine
from taiwan_tts.engines.registry import register
from taiwan_tts.errors import TTSError

log = logging.getLogger(__name__)

HF_REPO_ID = "Ryanjelly/gua-hang-taigi-tts"
# Commit on 2026-11-25, the release the model card documents.
HF_REVISION = "c436620d4d06566b3d2cbef76ea152906dc3f34c"
SAMPLE_RATE = 24000
SANDHI_VALUES = ("learned", "rules")

_NEEDED = (
    "gua_hang_tts.py",
    "taigi_tts_lib/frontend.py",
    "taigi_tts_lib/model.py",
    "taigi_tts_lib/vocos_model.py",
    "models/acoustic.json",
    "models/c1.safetensors",
    "models/c2.safetensors",
    "models/ctx_v1_lc.json",
    "models/seg_v1.json",
    "models/vocos-mel-24khz/vocos.safetensors",
    "models/vocos-mel-24khz/config.yaml",
    "data/moe_kautian/kautian.ods",
    "data/chhoetaigi_clean/ChhoeTaigi_TaihoaSoanntengTuichiautian.csv",
    "data/chhoetaigi_clean/ChhoeTaigi_iTaigiHoataiTuichiautian.csv",
    "data/cv_nantw_sentences/sentence-collector.txt",
)

_REVISION_FILE = ".tts_revision"
_import_lock = threading.Lock()


def _snapshot_ready(dest: Path) -> bool:
    marker = dest / _REVISION_FILE
    if not marker.is_file() or marker.read_text(encoding="utf-8").strip() != HF_REVISION:
        return False
    return all((dest / rel).is_file() for rel in _NEEDED)


@register("gua-hang")
class GuaHangEngine(TTSEngine):
    id = "gua-hang"
    name = "Guā-hâng（外行）"
    languages = ("nan", "nan-TW")
    description = (
        "Small CPU Taiwanese Hokkien (台語) voice. Input is Taigi Han characters; "
        "a rule-based front end reads them as Tâi-lô. 18.3M acoustic model plus "
        "a 13.5M Vocos vocoder, 24 kHz, one studio speaker."
    )
    sample_rate = SAMPLE_RATE
    license = "CC-BY-SA-4.0"
    attribution = (
        "Ryan Jelinek, Guā-hâng TTS "
        "(https://huggingface.co/Ryanjelly/gua-hang-taigi-tts). "
        "Speaker: Ông Siù-iông 王秀容, Suí-siann 台灣媠聲. "
        "Acoustic model in the style of Matcha-TTS; vocoder Vocos "
        "(charactr/vocos-mel-24khz)."
    )
    supports_tailo = True
    snapshot_marker = "gua_hang_tts.py"
    options = (
        EngineOption(
            name="sandhi",
            type="string",
            description=(
                "Tone sandhi. learned (default, checkpoint c2) learned the changes "
                "from the recordings. rules (checkpoint c1) applies textbook sandhi."
            ),
            choices=SANDHI_VALUES,
            default="learned",
        ),
    )

    def __init__(self, settings) -> None:
        super().__init__(settings)
        self._voices: dict[str, object] = {}

    def extra_info(self) -> dict[str, object]:
        return {"model_repo": HF_REPO_ID, "model_revision": HF_REVISION}

    def download(self) -> None:
        dest = self.model_dir()
        if _snapshot_ready(dest):
            log.info("gua-hang snapshot present at %s (%s)", dest, HF_REVISION[:12])
            return
        dest.mkdir(parents=True, exist_ok=True)
        log.info(
            "downloading %s@%s into %s",
            HF_REPO_ID,
            HF_REVISION,
            dest,
        )
        os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
        try:
            from huggingface_hub import snapshot_download
        except ImportError as exc:
            raise TTSError(
                "huggingface_hub is not installed; cannot download gua-hang",
                status_code=500,
            ) from exc
        try:
            snapshot_download(
                repo_id=HF_REPO_ID,
                revision=HF_REVISION,
                local_dir=str(dest),
                ignore_patterns=["samples/*", "assets/*"],
            )
        except Exception as exc:
            raise TTSError(
                f"failed to download {HF_REPO_ID}@{HF_REVISION}: {exc}",
                status_code=500,
            ) from exc
        missing = [rel for rel in _NEEDED if not (dest / rel).is_file()]
        if missing:
            raise TTSError(
                "gua-hang snapshot is incomplete, missing: " + ", ".join(missing),
                status_code=500,
            )
        (dest / _REVISION_FILE).write_text(HF_REVISION + "\n", encoding="utf-8")
        log.info("downloaded gua-hang into %s", dest)

    def _load(self) -> None:
        dest = self.model_dir()
        if not _snapshot_ready(dest):
            raise TTSError(
                f"gua-hang is not downloaded at {dest}. "
                "Run: uv run python scripts/download_models.py",
                status_code=500,
            )
        threads = str(self.settings.threads)
        for var in (
            "OMP_NUM_THREADS",
            "MKL_NUM_THREADS",
            "OPENBLAS_NUM_THREADS",
            "NUMBA_NUM_THREADS",
        ):
            os.environ.setdefault(var, threads)
        module = _load_author_module(dest)
        voices: dict[str, object] = {}
        for sandhi in SANDHI_VALUES:
            log.info("loading gua-hang sandhi=%s from %s", sandhi, dest)
            try:
                voices[sandhi] = module.GuaHangTTS(
                    sandhi=sandhi,
                    device="cpu",
                    accent="moe",
                    threads=self.settings.threads,
                    models=str(dest / "models"),
                    data=str(dest / "data"),
                    cache=str(dest / "cache"),
                )
            except Exception as exc:
                raise TTSError(
                    f"failed to load gua-hang ({sandhi}) from {dest}: {exc}",
                    status_code=500,
                ) from exc
        self._voices = voices
        log.info("gua-hang ready (sandhi=%s)", ", ".join(SANDHI_VALUES))

    def _voice(self, options: dict[str, str]):
        sandhi = options.get("sandhi", "learned")
        try:
            return self._voices[sandhi]
        except KeyError as exc:
            raise TTSError(f"sandhi must be one of: {', '.join(SANDHI_VALUES)}") from exc

    def _synthesize(self, text: str, options: dict[str, str]) -> bytes:
        voice = self._voice(options)
        try:
            wav, sr = voice.say(text, seed=1)
        except Exception as exc:
            raise _front_end_error(exc, "synthesis") from exc
        if getattr(wav, "size", 0) == 0:
            raise TTSError(
                "no speech produced; lowercase English words are dropped",
                status_code=422,
            )
        if int(sr) != SAMPLE_RATE:
            raise TTSError(
                f"gua-hang returned sample rate {sr}, expected {SAMPLE_RATE}",
                status_code=500,
            )
        return float_to_wav(wav, int(sr))

    def _tailo(self, text: str, options: dict[str, str]) -> str:
        voice = self._voice(options)
        try:
            reading = voice.tailo(text)
        except Exception as exc:
            raise _front_end_error(exc, "front end") from exc
        if not str(reading).strip():
            raise TTSError(
                "no Tâi-lô produced; lowercase English words are dropped",
                status_code=422,
            )
        return str(reading)


def _front_end_error(exc: Exception, what: str) -> TTSError:
    """The segmenter raises IndexError when a sentence is only dropped English.

    The model card says lowercase English is removed and nothing is spoken.
    That path currently throws instead of returning an empty reading, so the
    wrapper turns that one failure into a client error. Other failures stay 500.
    """
    if isinstance(exc, IndexError):
        return TTSError(
            "no speech produced; lowercase English words are dropped",
            status_code=422,
        )
    return TTSError(f"gua-hang {what} failed: {exc}", status_code=500)


def _load_author_module(dest: Path):
    """Import ``gua_hang_tts.py`` from the snapshot once per process."""
    with _import_lock:
        cached = sys.modules.get("gua_hang_tts")
        if cached is not None:
            return cached
        script = dest / "gua_hang_tts.py"
        spec = importlib.util.spec_from_file_location("gua_hang_tts", script)
        if spec is None or spec.loader is None:
            raise TTSError(f"cannot import {script}", status_code=500)
        module = importlib.util.module_from_spec(spec)
        # The author's file inserts taigi_tts_lib on sys.path at import time.
        sys.modules["gua_hang_tts"] = module
        try:
            spec.loader.exec_module(module)
        except Exception:
            sys.modules.pop("gua_hang_tts", None)
            raise
        return module
