"""Encode synthesized samples as a WAV file in memory."""

from __future__ import annotations

import io

import numpy as np
import soundfile as sf


def float_to_wav(samples: np.ndarray, sample_rate: int) -> bytes:
    audio = np.asarray(samples, dtype=np.float32).reshape(-1)
    buf = io.BytesIO()
    sf.write(buf, audio, sample_rate, format="WAV", subtype="PCM_16")
    return buf.getvalue()
