# Refactor Zipformer STT

## Mục tiêu

Tách implementation Zipformer ra thành các module nhỏ hơn, giữ nguyên API public và behavior hiện tại của STT provider.

## Trước khi refactor

`src/speech/speech_to_text/zipformer_stt.py` chứa toàn bộ logic:

- provider adapter theo `SpeechToTextService`
- đọc audio từ `SpeechAudio`
- resolve FFmpeg
- convert audio sang WAV 16kHz mono PCM
- đọc WAV thành samples
- kiểm tra model files
- lazy load `sherpa_onnx`
- decode transcript
- tạo `SpeechText`

## Sau khi refactor

`zipformer_stt.py` chỉ còn adapter mỏng:

```text
SpeechAudio
-> read_audio_bytes()
-> ZipformerRecognizer.transcribe()
-> SpeechText
```

Logic nội bộ được tách thành package:

```text
src/speech/speech_to_text/zipformer/
  __init__.py
  audio.py
  config.py
  errors.py
  recognizer.py
```

Vai trò từng module:

- `config.py`: khai báo `ZipformerConfig` và load env `STT_ZIPFORMER_MODEL_DIR`, `STT_FFMPEG_PATH`, `STT_TIMEOUT_SECONDS`, `STT_MAX_AUDIO_BYTES`.
- `errors.py`: khai báo `ZipformerSpeechToTextError`.
- `audio.py`: xử lý audio bytes, MIME suffix, FFmpeg decode, WAV PCM reader.
- `recognizer.py`: validate model files, lazy load `sherpa_onnx`, decode transcript.
- `zipformer_stt.py`: giữ public provider `ZipformerSpeechToTextService`.

## Những phần không đổi

- Endpoint vẫn là `POST /speech/transcribe`.
- Provider vẫn chọn bằng `STT_PROVIDER=zipformer`.
- Response vẫn có `provider="zipformer-30m"` và `latency_ms`.
- OpenAI/mock provider không đổi.
- Không commit model files, dataset, `.env`, hoặc logs.

## Lý do

- Giảm kích thước và trách nhiệm của `zipformer_stt.py`.
- Dễ test từng phần audio/config/model runtime.
- Giảm rủi ro khi thay đổi audio preprocessing hoặc model runtime sau này.
- Tuân thủ rule không dồn toàn bộ tính năng vào một function/file lớn.
