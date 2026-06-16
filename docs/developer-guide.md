# Hướng Dẫn Cho Lập Trình Viên V-VoiceRide

Tài liệu này hướng dẫn dev mới setup project, chạy local, test API/web, và hiểu cấu trúc hiện tại của codebase.

## Yêu Cầu

- Python 3.11.x
- PowerShell trên Windows
- OpenAI API key nếu muốn chạy provider thật

Project yêu cầu Python trong khoảng:

```text
>=3.11,<3.12
```

## Thiết Lập Local

Từ thư mục gốc project:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python --version
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
copy .env.example .env
```

Kiểm tra `python --version` phải là Python 3.11.x.

## Cấu Hình `.env`

File `.env.example` là mẫu cấu hình. Sau khi copy sang `.env`, cập nhật key thật nếu dùng OpenAI:

```env
OPENAI_API_KEY=sk-...
```

Các biến chính:

```env
STT_PROVIDER=openai
TTS_PROVIDER=openai

OPENAI_STT_MODEL=gpt-4o-mini-transcribe
OPENAI_TTS_MODEL=gpt-4o-mini-tts
OPENAI_TTS_VOICE=alloy

DIALOGUE_PROVIDER=agent
LLM_PROVIDER=openai
OPENAI_DIALOGUE_MODEL=gpt-4o-mini
```

Ý nghĩa:

- `STT_PROVIDER`: chọn provider speech-to-text. Hiện hỗ trợ `openai`, `mock`, và stub `zipformer`.
- `TTS_PROVIDER`: chọn provider text-to-speech. Hiện hỗ trợ `openai`, `mock`, và stub `fpt_ai`.
- `DIALOGUE_PROVIDER`: chọn service xử lý hội thoại. Hiện dùng `agent`.
- `LLM_PROVIDER`: chọn provider LLM JSON. Hiện hỗ trợ `openai`.

Để test không tốn chi phí OpenAI cho speech:

```env
STT_PROVIDER=mock
TTS_PROVIDER=mock
```

Dialogue hiện dùng LLM provider thật, nên cần `OPENAI_API_KEY` nếu test `/conversation/chat` bằng flow thật.

## Chạy App Local

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn app:app --app-dir src --reload --host 127.0.0.1 --port 8000
```

Mở browser:

```text
http://127.0.0.1:8000
```

Trang local có:

- Khu test ghi âm, STT, TTS.
- Khu chat đặt xe để test logic hội thoại.

Nếu thay `.env`, hãy restart server.

## Chạy Test Và Lint

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check src tests
.\.venv\Scripts\python.exe -m compileall src tests
```

Kỳ vọng hiện tại:

```text
pytest: all tests pass
ruff: All checks passed
compileall: OK
```

## Các API Hiện Có

### Web

```http
GET /
```

Serve `src/web/index.html`.

### Chuyển Giọng Nói Thành Văn Bản

```http
POST /speech/transcribe
```

Input là `SpeechAudio`:

```json
{
  "session_id": "session-1",
  "audio_base64": "...",
  "audio_path": null,
  "mime_type": "audio/webm",
  "language": "vi"
}
```

Output là `SpeechText`:

```json
{
  "session_id": "session-1",
  "text": "Đặt xe từ VinUni đến Bệnh viện Bạch Mai",
  "language": "vi",
  "speaker": "user",
  "is_final": true
}
```

### Chuyển Văn Bản Thành Giọng Nói

```http
POST /speech/synthesize
```

Input là `SpeechText`:

```json
{
  "session_id": "session-1",
  "text": "Bạn muốn đi đến đâu?",
  "language": "vi",
  "speaker": "assistant",
  "is_final": true
}
```

Output là `SpeechAudio`:

```json
{
  "session_id": "session-1",
  "audio_base64": "...",
  "audio_path": null,
  "mime_type": "audio/mpeg",
  "language": "vi"
}
```

### Chat Hội Thoại Đặt Xe

```http
POST /conversation/chat
```

Input là `ConversationTurn`:

```json
{
  "session_id": "session-1",
  "message": "Tôi muốn đặt xe từ VinUni đến Bệnh viện Bạch Mai",
  "context": null
}
```

Output là `ConversationReply`:

```json
{
  "session_id": "session-1",
  "assistant_message": "Bạn muốn đi loại xe nào?",
  "context": {
    "session_id": "session-1",
    "slots": {
      "pickup": "VinUni",
      "destination": "Bệnh viện Bạch Mai",
      "vehicle_type": null
    },
    "last_assistant_message": "Bạn muốn đi loại xe nào?",
    "confirmed": false
  },
  "missing_fields": ["vehicle_type"],
  "reply_type": "ask_missing_field",
  "audio_key": "ask_vehicle_type",
  "tts_text": "Bạn muốn đi loại xe nào?",
  "ready_for_confirmation": false,
  "confirmed": false
}
```

## Cấu Trúc Project

```text
src/
  app.py
  core/
    config.py
    logging.py

  api/
    conversation_routes.py
    speech_routes.py

  schemas/
    conversation.py
    speech.py

  dialogue/
    agent.py
    base.py
    booking_service.py
    context_tools.py
    factory.py
    templates.py
    extractors/
      base.py
      llm_booking_slot_extractor.py

  llm/
    base.py
    factory.py
    openai_json_provider.py

  prompts/
    booking.py
    booking_slot_extraction_system.txt

  speech/
    factory.py
    speech_to_text/
      base.py
      mock_stt.py
      openai_stt.py
      zipformer_stt.py
    text_to_speech/
      base.py
      mock_tts.py
      openai_tts.py
      fpt_ai_tts.py

  web/
    index.html
    static/
      app.js
      styles.css
```

## Vai Trò Từng Package

### `src/app.py`

Entrypoint FastAPI:

- load `.env`
- mount static web
- include API routers

### `src/core`

Chứa tiện ích lõi dùng chung:

- `config.py`: load `.env` từ thư mục gốc project.
- `logging.py`: cấu hình logging chung cho app.

### `src/api`

Chỉ chứa HTTP routes:

- `conversation_routes.py`: `/conversation/chat`
- `speech_routes.py`: `/speech/transcribe`, `/speech/synthesize`

API layer không chứa logic nghiệp vụ sâu.

### `src/schemas`

Là hợp đồng dữ liệu giữa các module.

Quan trọng:

- `SpeechAudio`: audio input/output cho STT/TTS.
- `SpeechText`: text input/output cho STT/TTS.
- `ConversationContext`: trạng thái form đặt xe.
- `ConversationTurn`: input mỗi lượt chat/voice.
- `ConversationReply`: output mỗi lượt hội thoại.

### `src/dialogue`

Xử lý hội thoại đặt xe.

Luồng:

```text
ConversationTurn
-> AgentBookingDialogueService
-> BookingDialogueAgent
-> BookingSlotExtractor
-> LLMProvider
-> ConversationReply
```

Các file chính:

- `booking_service.py`: service public cho API dùng.
- `agent.py`: điều phối form-filling.
- `context_tools.py`: thao tác deterministic với context/form.
- `templates.py`: câu trả lời, `reply_type`, `audio_key`.
- `extractors/base.py`: interface extractor.
- `extractors/llm_booking_slot_extractor.py`: dùng LLM provider để trích slot.

### `src/llm`

Provider LLM dùng chung cho nhiều task.

Hiện có:

- `LLMProvider`: interface chung.
- `OpenAILLMProvider`: gọi OpenAI và yêu cầu JSON object.
- `create_llm_provider()`: chọn provider qua `.env`.

Sau này muốn thêm Gemini/Claude/local model, thêm provider mới tại đây.

### `src/prompts`

Chứa prompt tách khỏi Python code.

Hiện prompt booking nằm ở:

```text
src/prompts/booking_slot_extraction_system.txt
```

Dev có thể sửa prompt text trực tiếp mà không cần sửa logic Python.

### `src/speech`

Điều phối STT/TTS.

STT và TTS tách provider riêng:

```text
STT_PROVIDER=openai
TTS_PROVIDER=openai
```

Speech-to-text:

- `speech_to_text/base.py`: interface.
- `speech_to_text/openai_stt.py`: OpenAI STT.
- `speech_to_text/mock_stt.py`: mock test.
- `speech_to_text/zipformer_stt.py`: stub cho Zipformer.

Text-to-speech:

- `text_to_speech/base.py`: interface.
- `text_to_speech/openai_tts.py`: OpenAI TTS.
- `text_to_speech/mock_tts.py`: mock test.
- `text_to_speech/fpt_ai_tts.py`: stub cho FPT.AI.

### `src/web`

Web test đơn giản:

- `index.html`: markup
- `static/app.js`: logic ghi âm, STT/TTS, chat
- `static/styles.css`: style

Đây chưa phải frontend production; mục tiêu là test local nhanh.

## Luồng Hội Thoại Đặt Xe

Mỗi lượt chat:

```text
User message + ConversationContext
-> LLMBookingSlotExtractor
-> ExtractedBookingSlots
-> update context
-> check missing fields
-> ask missing field / ask confirmation / confirm booking
```

Context chỉ giữ trạng thái cần thiết:

```text
pickup
destination
vehicle_type
last_assistant_message
confirmed
```

Không lưu audio trong context.

## `audio_key` Và Audio Thu Sẵn

Các câu lặp lại có `audio_key` để sau này map tới audio thu sẵn:

```text
ask_pickup
ask_destination
ask_vehicle_type
```

Ví dụ:

```json
{
  "assistant_message": "Bạn muốn đi đến đâu?",
  "reply_type": "ask_missing_field",
  "audio_key": "ask_destination",
  "tts_text": "Bạn muốn đi đến đâu?"
}
```

Ý tưởng:

- Nếu có audio thu sẵn: frontend phát theo `audio_key`.
- Nếu chưa có audio thu sẵn: dùng `tts_text` để gọi TTS.

## Thêm Provider Mới

### Thêm LLM Provider

Tạo file mới:

```text
src/llm/gemini_json_provider.py
```

Implement:

```python
class GeminiLLMProvider(LLMProvider):
    def generate_json(self, system_prompt, user_payload):
        ...
```

Sau đó cập nhật:

```text
src/llm/factory.py
```

và `.env`:

```env
LLM_PROVIDER=gemini
```

### Thêm STT Provider

Ví dụ Zipformer:

```text
src/speech/speech_to_text/zipformer_stt.py
```

Implement:

```python
class ZipformerSpeechToTextService(SpeechToTextService):
    def transcribe(self, speech_audio):
        ...
```

Sau đó dùng:

```env
STT_PROVIDER=zipformer
```

### Thêm TTS Provider

Ví dụ FPT.AI:

```text
src/speech/text_to_speech/fpt_ai_tts.py
```

Implement:

```python
class FPTAITextToSpeechService(TextToSpeechService):
    def synthesize(self, speech_text):
        ...
```

Sau đó dùng:

```env
TTS_PROVIDER=fpt_ai
```

## Lưu Ý Khi Dev

- Không commit `.env` vì chứa API key thật.
- Không để API key trong frontend.
- Nếu đổi `.env`, restart server.
- Nếu sửa prompt `.txt`, restart server để prompt được load lại.
- Giữ schema là hợp đồng giữa module; đổi schema thì cần cập nhật tests.
- Ưu tiên test bằng mock provider khi không cần gọi API thật.
