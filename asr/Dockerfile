FROM python:3.11-slim

ARG APT_MIRROR=""
ARG PIP_INDEX_URL=""

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATA_DIR=/data \
    MODELS_DIR=/data/models \
    CORPUS_DIR=/data/corpus

RUN if [ -n "$APT_MIRROR" ]; then \
      if [ -f /etc/apt/sources.list.d/debian.sources ]; then \
        sed -i "s|http://deb.debian.org|${APT_MIRROR}|g; s|https://deb.debian.org|${APT_MIRROR}|g; s|http://security.debian.org|${APT_MIRROR}|g" /etc/apt/sources.list.d/debian.sources; \
      elif [ -f /etc/apt/sources.list ]; then \
        sed -i "s|http://deb.debian.org|${APT_MIRROR}|g; s|http://security.debian.org|${APT_MIRROR}|g" /etc/apt/sources.list; \
      fi; \
    fi && \
    apt-get update && \
    apt-get install -y --no-install-recommends ffmpeg libopus0 ca-certificates && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /srv

COPY asr/requirements.txt .
RUN if [ -n "$PIP_INDEX_URL" ]; then \
      pip install --no-cache-dir -i "$PIP_INDEX_URL" -r requirements.txt; \
    else \
      pip install --no-cache-dir -r requirements.txt; \
    fi

COPY shared/voice_sdk ./shared/voice_sdk
RUN pip install --no-cache-dir ./shared/voice_sdk

COPY asr/app ./app
COPY shared/web /shared/web

RUN mkdir -p /data /data/models /data/corpus

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
