# Local CPU image for the localhost API.
# Publish the port to loopback only. This server has no authentication.
#   docker build -t taiwan-tts .
#   docker run --rm -p 127.0.0.1:8000:8000 taiwan-tts
# The first start downloads the pinned gua-hang snapshot into /app/models.
FROM python:3.11-slim-bookworm

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates libgomp1 libsndfile1 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.13.16 /uv /uvx /bin/

WORKDIR /app
COPY pyproject.toml uv.lock README.md LICENSE ./
COPY taiwan_tts ./taiwan_tts
COPY scripts ./scripts

RUN uv sync --frozen --no-dev

ENV TTS_HOST=0.0.0.0 \
    TTS_PORT=8000 \
    HF_HUB_DISABLE_TELEMETRY=1

EXPOSE 8000
CMD ["uv", "run", "taiwan-tts"]
