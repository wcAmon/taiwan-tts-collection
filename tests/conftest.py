"""Run from the repository root so ./models/gua-hang is the default snapshot."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
