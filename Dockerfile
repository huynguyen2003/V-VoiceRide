FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV STT_ENABLED=true
ENV TTS_ENABLED=true
ENV STT_PROVIDER=zipformer
ENV TTS_PROVIDER=piper
ENV STT_FFMPEG_PATH=imageio
ENV STT_ZIPFORMER_MODEL_DIR=tmp/stt/zipformer-30m
ENV TTS_PIPER_MODEL_PATH=tmp/tts/baohan250626.onnx
ENV TTS_PIPER_CONFIG_PATH=tmp/tts/config.json
ENV TTS_PIPER_USE_CUDA=false

RUN apt-get update && apt-get install -y --no-install-recommends \
    espeak-ng \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY src ./src
COPY tmp/stt/zipformer-30m ./tmp/stt/zipformer-30m
COPY tmp/tts ./tmp/tts

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -e ".[local-tts]"

EXPOSE 7860

CMD ["uvicorn", "app:app", "--app-dir", "src", "--host", "0.0.0.0", "--port", "7860"]
