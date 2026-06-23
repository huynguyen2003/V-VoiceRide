# Hướng Dẫn Cho Lập Trình Viên V-VoiceRide

Tài liệu này hướng dẫn dev mới setup project, chạy local, test API/web, và hiểu cấu trúc hiện tại của codebase.

## Yêu Cầu

- Python 3.11.x
- PowerShell trên Windows
- Zipformer model local nếu muốn chạy STT mặc định
- OpenAI API key nếu muốn chạy OpenAI STT/TTS hoặc dialogue provider thật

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
STT_ENABLED=true
TTS_ENABLED=true
STT_PROVIDER=zipformer
TTS_PROVIDER=openai

STT_ZIPFORMER_MODEL_DIR=eval/stt/models/zipformer-30m
STT_FFMPEG_PATH=imageio
STT_MAX_AUDIO_BYTES=10485760
STT_TIMEOUT_SECONDS=30

OPENAI_STT_MODEL=gpt-4o-mini-transcribe
OPENAI_TTS_MODEL=gpt-4o-mini-tts
OPENAI_TTS_VOICE=alloy

DIALOGUE_PROVIDER=agent
LLM_PROVIDER=openai
OPENAI_DIALOGUE_MODEL=gpt-4o-mini

MAP_PROVIDER=vietmap
VIETMAP_API_KEY=
VIETMAP_SEARCH_URL=https://maps.vietmap.vn/api/search/v4
VIETMAP_DISPLAY_TYPE=5
VIETMAP_FOCUS=21.028511,105.804817
VIETMAP_TIMEOUT_SECONDS=5
```

Ý nghĩa:

- `STT_PROVIDER`: chọn provider speech-to-text. Hiện hỗ trợ `zipformer`, `openai`, và `mock`. Mặc định code là `zipformer`.
- `TTS_PROVIDER`: chọn provider text-to-speech. Hiện hỗ trợ `openai`, `mock`, và stub `fpt_ai`.
- `STT_ENABLED=false`: tắt `/conversation/voice` và `/speech/transcribe`; chat text vẫn hoạt động.
- `TTS_ENABLED=false`: không gọi provider TTS; response vẫn có text và `tts_audio=null`.
- `STT_ZIPFORMER_MODEL_DIR`: thư mục model Zipformer local, không commit model vào git.
- `STT_FFMPEG_PATH`: dùng `imageio` để lấy FFmpeg từ package `imageio-ffmpeg`, hoặc trỏ tới binary FFmpeg thật.
- `DIALOGUE_PROVIDER`: chọn service xử lý hội thoại. Hiện dùng `agent`.
- `LLM_PROVIDER`: chọn provider LLM JSON. Hiện hỗ trợ `openai`.

Để test không tốn chi phí OpenAI cho speech và không cần model Zipformer:

```env
STT_PROVIDER=mock
TTS_PROVIDER=mock
```

Để chuyển STT sang OpenAI thay vì Zipformer:

```env
STT_PROVIDER=openai
OPENAI_API_KEY=sk-...
```

Dialogue hiện dùng LLM provider thật, nên cần `OPENAI_API_KEY` nếu test `/conversation/chat` bằng flow thật.

Location search hiện dùng `MAP_PROVIDER=vietmap`. Khi chạy flow thật, backend cần `VIETMAP_API_KEY` để gọi Vietmap Search v4. Vietmap key không được gọi từ frontend. `VIETMAP_FOCUS` đang set sẵn tọa độ khu vực demo để Vietmap ưu tiên kết quả gần khu vực đó; nếu sau này frontend gửi vị trí người dùng thì backend có thể ưu tiên focus động.

## Thiết Lập Zipformer Local

Zipformer là STT provider mặc định của project. Dev mới cần chuẩn bị cả Python packages và model files local.

Dependencies được khai báo trong `pyproject.toml`, nên lệnh setup chuẩn là:

```powershell
python -m pip install -e ".[dev]"
```

Kiểm tra runtime Zipformer:

```powershell
python -c "import numpy, sherpa_onnx, imageio_ffmpeg; print('zipformer deps ok')"
```

Kết quả mong muốn:

```text
zipformer deps ok
```

Model Zipformer không được commit vào git. Code hiện tại đang load model theo đúng các tên file sau trong
`src/speech/speech_to_text/zipformer/recognizer.py`:

```text
encoder-epoch-20-avg-10.int8.onnx
decoder-epoch-20-avg-10.int8.onnx
joiner-epoch-20-avg-10.int8.onnx
config.json
```

Nguồn model khuyến nghị cho project này:

```text
https://huggingface.co/hynt/Zipformer-30M-RNNT-6000h
```

Lý do dùng nguồn này: repo đó có đúng bộ file mà code hiện tại đang yêu cầu. Sherpa-onnx cũng có bản
Vietnamese 30M int8 mới hơn tại `csukuangfj2/sherpa-onnx-zipformer-vi-30M-int8-2026-02-09`, nhưng bản
đó dùng tên file khác (`encoder.int8.onnx`, `decoder.onnx`, `joiner.int8.onnx`, `tokens.txt`). Nếu dùng
bản đó thì phải đổi code hoặc map lại tên file, nên không dùng làm mặc định cho repo này.

### Cách 1: Tải bằng Git LFS

Cài Git LFS nếu máy chưa có:

```powershell
git lfs install
```

Tải model ra thư mục tạm ngoài git:

```powershell
New-Item -ItemType Directory -Force tmp
git clone https://huggingface.co/hynt/Zipformer-30M-RNNT-6000h tmp\Zipformer-30M-RNNT-6000h
```

Tạo thư mục model local trong project:

```powershell
New-Item -ItemType Directory -Force eval\stt\models\zipformer-30m
```

Copy đúng 4 file app cần:

```powershell
Copy-Item tmp\Zipformer-30M-RNNT-6000h\encoder-epoch-20-avg-10.int8.onnx eval\stt\models\zipformer-30m\
Copy-Item tmp\Zipformer-30M-RNNT-6000h\decoder-epoch-20-avg-10.int8.onnx eval\stt\models\zipformer-30m\
Copy-Item tmp\Zipformer-30M-RNNT-6000h\joiner-epoch-20-avg-10.int8.onnx eval\stt\models\zipformer-30m\
Copy-Item tmp\Zipformer-30M-RNNT-6000h\config.json eval\stt\models\zipformer-30m\
```

### Cách 2: Tải thủ công từ Hugging Face

Nếu không dùng Git LFS, mở:

```text
https://huggingface.co/hynt/Zipformer-30M-RNNT-6000h/tree/main
```

Tải thủ công 4 file sau và đặt vào:

```text
eval/stt/models/zipformer-30m/
  config.json
  encoder-epoch-20-avg-10.int8.onnx
  decoder-epoch-20-avg-10.int8.onnx
  joiner-epoch-20-avg-10.int8.onnx
```

Kiểm tra đủ file:

```powershell
$modelDir = "eval\stt\models\zipformer-30m"
$required = @(
  "config.json",
  "encoder-epoch-20-avg-10.int8.onnx",
  "decoder-epoch-20-avg-10.int8.onnx",
  "joiner-epoch-20-avg-10.int8.onnx"
)
$required | ForEach-Object {
  if (-not (Test-Path (Join-Path $modelDir $_))) {
    throw "Missing Zipformer model file: $_"
  }
}
"zipformer model files ok"
```

Kết quả mong muốn:

```text
zipformer model files ok
```

Cấu hình `.env` tối thiểu cho Zipformer:

```env
STT_PROVIDER=zipformer
STT_ZIPFORMER_MODEL_DIR=eval/stt/models/zipformer-30m
STT_FFMPEG_PATH=imageio
STT_MAX_AUDIO_BYTES=10485760
STT_TIMEOUT_SECONDS=30
```

Nếu chưa có model local nhưng vẫn muốn chạy app để test UI/API, dùng mock:

```env
STT_PROVIDER=mock
```

Nếu muốn dùng OpenAI STT thay Zipformer:

```env
STT_PROVIDER=openai
OPENAI_API_KEY=sk-...
```

Không commit model, dataset, `.env`, hoặc raw audio/logs lên git.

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

Smoke test Zipformer bằng web:

1. Đảm bảo `.env` đang có `STT_PROVIDER=zipformer`.
2. Chạy app local.
3. Mở `http://127.0.0.1:8000`.
4. Bấm ghi âm, nói tiếng Việt, rồi bấm dừng.
5. Kết quả mong muốn: transcript xuất hiện và status có dạng `Đã tạo transcript bằng zipformer-30m trong ...ms`.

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
  "is_final": true,
  "provider": "zipformer-30m",
  "latency_ms": 1234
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
    factory.py
    actions/
      models.py
      selector.py
      policy.py
      executor.py
    workflows/
      context.py
      slots.py
      location.py
      confirmation.py
      result.py
    replies/
      builder.py
      templates.py
    locations/
      base.py
      factory.py
      vietmap.py

  llm/
    base.py
    factory.py
    openai_json_provider.py

  prompts/
    booking.py
    dialogue_action_selection_system.txt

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
-> DialogueActionSelector (LLM structured action)
-> DialogueActionPolicy (state guardrail)
-> DialogueActionExecutor (deterministic transition)
-> LocationResolver (nếu action cần geocode)
-> DialogueReplyBuilder (deterministic template)
-> ConversationReply
```

Các file chính:

- `booking_service.py`: service public cho API dùng.
- `agent.py`: orchestration mỏng cho một lượt hội thoại.
- `actions/models.py`: Pydantic discriminated union cho proposal từ LLM.
- `actions/selector.py`: LLM hiểu ý định và trả về một typed action.
- `actions/policy.py`: whitelist action theo `DialogueState`.
- `actions/executor.py`: dispatcher mỏng tới workflow phù hợp.
- `workflows/slots.py`: cập nhật booking slots và revision.
- `workflows/location.py`: resolve, select, refine và deferred location.
- `workflows/confirmation.py`: sửa field, xác nhận và từ chối booking.
- `workflows/context.py`: copy context và các phép biến đổi state dùng chung.
- `replies/builder.py`: tạo `ConversationReply`.
- `replies/templates.py`: câu trả lời, `reply_type`, `audio_key`.
- `locations/base.py`: interface `LocationResolver` và helper chuyển candidate thành booking location.
- `locations/vietmap.py`: implementation Vietmap Search v4.
- `locations/factory.py`: chọn map provider qua `MAP_PROVIDER`.

### `src/llm`

Provider LLM dùng chung cho nhiều task.

Hiện có:

- `LLMProvider`: interface chung.
- `OpenAILLMProvider`: gọi OpenAI và yêu cầu JSON object.
- `create_llm_provider()`: chọn provider qua `.env`.

Sau này muốn thêm Gemini/Claude/local model, thêm provider mới tại đây.

### `src/prompts`

Chứa prompt tách khỏi Python code.

Prompt hội thoại nằm ở:

```text
src/prompts/dialogue_action_selection_system.txt
```

- Prompt duy nhất phân loại cập nhật slot, chọn/làm rõ địa điểm, thay đổi field,
  xác nhận, từ chối hoặc yêu cầu ngoài phạm vi.
- LLM output được ràng buộc bằng JSON Schema sinh từ Pydantic discriminated union.

Dev có thể sửa prompt text trực tiếp mà không cần sửa logic Python.

### `src/speech`

Điều phối STT/TTS.

STT và TTS tách provider riêng:

```text
STT_PROVIDER=zipformer
TTS_PROVIDER=openai
```

Speech-to-text:

- `speech_to_text/base.py`: interface.
- `speech_to_text/zipformer_stt.py`: local Zipformer STT qua `sherpa-onnx`.
- `speech_to_text/openai_stt.py`: OpenAI STT.
- `speech_to_text/mock_stt.py`: mock test.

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
-> LLM đề xuất đúng một DialogueAction có schema
-> server validate action theo DialogueState
-> executor thực hiện transition deterministic
-> LocationResolver xử lý địa điểm nếu cần
-> ReplyBuilder hỏi field còn thiếu / readback / trả booking
```

```mermaid
flowchart TD
  A["Message + ConversationContext"] --> B["DialogueActionSelector<br/>LLM structured output"]
  B --> C{"Schema và state policy hợp lệ?"}
  C -->|"Không"| F["ReplyBuilder hỏi lại"]
  C -->|"Có"| D["DialogueActionExecutor"]
  D --> S["SlotUpdateWorkflow"]
  D --> L["LocationWorkflow"]
  D --> K["ConfirmationWorkflow"]
  S --> L
  L --> G["LocationResolver"]
  S --> H["Cập nhật state + revision"]
  L --> H
  K --> H
  H --> I["ReplyBuilder deterministic"]
  F --> J["ConversationReply"]
  I --> J
```

Context chỉ giữ trạng thái cần thiết:

```text
state
pickup
destination
vehicle_type
pending_location
deferred_locations
last_assistant_message
confirmed
booking
draft_revision
confirmation_revision
```

`state` là nguồn sự thật của workflow; không suy luận nghiệp vụ từ nội dung
`last_assistant_message`. Mỗi lần draft thay đổi, `draft_revision` tăng và
`confirmation_revision` bị vô hiệu. Booking chỉ được tạo khi hai revision khớp,
nhờ đó một câu xác nhận cũ không thể xác nhận draft mới.

Không lưu audio trong context.

`pickup` và `destination` có thể là object `BookingLocation` sau khi đã chốt qua map provider:

```json
{
  "ref_id": "geocode:...",
  "name": "Bệnh viện Bạch Mai",
  "display": "Bệnh viện Bạch Mai, Hà Nội",
  "address": "Hà Nội"
}
```

Khi Vietmap trả nhiều ứng viên, agent set `pending_location` và hỏi user chọn. Nếu user đã nói cả pickup và destination nhưng pickup cần clarify trước, destination được lưu tạm trong `deferred_locations` để xử lý sau khi pickup được chốt.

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

### Thêm Map Provider

Map provider được đóng gói trong `src/dialogue/locations`.

Tạo file mới, ví dụ:

```text
src/dialogue/locations/mapbox.py
```

Implement interface:

```python
class MapboxLocationResolver:
    def search(self, text: str) -> list[LocationCandidate]:
        ...
```

Sau đó cập nhật:

```text
src/dialogue/locations/factory.py
```

và `.env`:

```env
MAP_PROVIDER=mapbox
```

`BookingDialogueAgent` chỉ phụ thuộc `LocationResolver`, nên không cần sửa agent khi đổi provider.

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
