#!/usr/bin/env bash
# Install deps, download enabled engine snapshots, start the localhost API.
set -euo pipefail
cd "$(dirname "$0")"

if ! command -v uv >/dev/null 2>&1; then
  if [[ -x "${HOME}/.local/bin/uv" ]]; then
    export PATH="${HOME}/.local/bin:${PATH}"
  else
    echo "uv is not installed. See https://docs.astral.sh/uv/" >&2
    exit 1
  fi
fi

uv sync
uv run python scripts/download_models.py
exec uv run taiwan-tts "$@"
