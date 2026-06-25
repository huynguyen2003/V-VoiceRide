---
title: V-VoiceRide
emoji: 🎙️
colorFrom: blue
colorTo: green
sdk: docker
app_port: 7860
---

# V-VoiceRide

V-VoiceRide là ứng dụng web mô phỏng quy trình đặt xe bằng giọng nói tiếng Việt. Sản phẩm hướng đến người lớn tuổi, người có thị lực kém và người gặp khó khăn khi thao tác trên các ứng dụng gọi xe truyền thống.


## Tính năng hiện có

- Nhập yêu cầu đặt xe bằng văn bản hoặc giọng nói.
- Chuyển giọng nói tiếng Việt thành văn bản bằng Zipformer local, OpenAI hoặc mock provider.
- Dùng LLM để trích xuất điểm đón, điểm đến và loại xe.
- Tìm kiếm địa điểm qua Vietmap và yêu cầu người dùng chọn khi kết quả mơ hồ.
- Hỏi lại khi thiếu thông tin và cho phép sửa từng phần của chuyến đi.
- Đọc phản hồi bằng giọng nói qua OpenAI TTS, Piper local hoặc mock provider.
- Chỉ tạo booking mô phỏng sau bước xác nhận cuối cùng.
- Giao diện web mobile-friendly để theo dõi hội thoại và trạng thái chuyến đi.

## Kiến trúc hiện tại

| Thành phần | Công nghệ |
| --- | --- |
| Backend/API | Python 3.11, FastAPI, Uvicorn |
| Giao diện | HTML, CSS, JavaScript thuần |
| Hội thoại | Hybrid tool agent + explicit stateful booking workflow |
| LLM | OpenAI |
| STT | Zipformer local, OpenAI hoặc mock |
| TTS | OpenAI, Piper local, mock hoặc FPT AI stub |
| Tìm kiếm địa điểm | Vietmap Search API |
| Kiểm thử | Pytest |
| Lint | Ruff |

Trạng thái hội thoại được frontend gửi lại trong mỗi request. Phiên bản hiện tại chưa có database, đăng nhập, dashboard admin hoặc tích hợp dịch vụ gọi xe thật.

## Yêu cầu

- Python `3.11.x` (`pyproject.toml` yêu cầu `>=3.11,<3.12`).
- OpenAI API key để chạy dialogue và OpenAI TTS/STT.
- Vietmap API key để tìm kiếm địa điểm thật.
- Bộ model Zipformer local nếu dùng STT mặc định.

## Cài đặt nhanh

Chạy từ thư mục gốc dự án trên PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
Copy-Item .env.example .env
```

Kiểm tra môi trường:

```powershell
python --version
```

Kết quả phải là Python `3.11.x`.

## Cấu hình

Mở `.env` và điền tối thiểu:

```env
OPENAI_API_KEY=sk-...
VIETMAP_API_KEY=...

DIALOGUE_PROVIDER=agent
LLM_PROVIDER=openai
OPENAI_DIALOGUE_MODEL=gpt-4o-mini

STT_ENABLED=true
TTS_ENABLED=true
STT_PROVIDER=zipformer
TTS_PROVIDER=openai
MAP_PROVIDER=vietmap
```

Các lựa chọn provider:

| Biến | Giá trị hỗ trợ |
| --- | --- |
| `STT_PROVIDER` | `zipformer`, `openai`, `mock` |
| `TTS_PROVIDER` | `openai`, `piper`, `mock`, `fpt_ai` |
| `STT_ENABLED` | `false` để tắt các endpoint voice/transcribe |
| `TTS_ENABLED` | `false` để bỏ qua sinh audio nhưng vẫn trả text |
| `DIALOGUE_PROVIDER` | `agent` |
| `LLM_PROVIDER` | `openai` |
| `MAP_PROVIDER` | `vietmap` |

Để chạy giao diện và test speech mà không cần model Zipformer hoặc không phát sinh chi phí speech:

```env
STT_PROVIDER=mock
TTS_PROVIDER=mock
```

Để chỉ test luồng chat text mà không chạy STT/TTS:

```env
STT_ENABLED=false
TTS_ENABLED=false
```

Dialogue thật vẫn cần `OPENAI_API_KEY`; tìm kiếm địa điểm thật vẫn cần `VIETMAP_API_KEY`.

Để dùng model TTS local trong `tmp\tts`, cài runtime Piper rồi đổi provider:

```powershell
python -m pip install -e ".[local-tts]"
```

```env
TTS_PROVIDER=piper
TTS_PIPER_MODEL_PATH=tmp/tts/vi_VN-vais1000-medium.onnx
TTS_PIPER_CONFIG_PATH=tmp/tts/vi_VN-vais1000-medium.onnx.json
TTS_PIPER_USE_CUDA=false
```

Model Piper cần `espeak-ng`. Nếu import/chạy Piper báo thiếu phonemizer hoặc espeak trên Windows,
hãy cài `espeak-ng` và đảm bảo binary/thư viện của nó nằm trong `PATH`, rồi khởi động lại server.

Hướng dẫn tải và cấu hình model Zipformer nằm trong [docs/developer-guide.md](docs/developer-guide.md).

## Chạy ứng dụng

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn app:app --app-dir src --reload --host 127.0.0.1 --port 8000
```

Sau đó mở:

- Web app: <http://127.0.0.1:8000>
- Swagger UI: <http://127.0.0.1:8000/docs>
- OpenAPI schema: <http://127.0.0.1:8000/openapi.json>

Nếu thay đổi `.env`, hãy khởi động lại server.

## API

| Method | Endpoint | Mục đích |
| --- | --- | --- |
| `POST` | `/conversation/chat` | Xử lý một lượt hội thoại bằng văn bản |
| `POST` | `/conversation/voice` | Chuyển audio thành text rồi xử lý hội thoại |
| `POST` | `/speech/transcribe` | Chuyển audio thành văn bản |
| `POST` | `/speech/synthesize` | Chuyển văn bản thành audio |

Ví dụ gửi một lượt chat:

```powershell
$body = @{
  session_id = "demo-01"
  message = "Tôi muốn đặt xe máy từ VinUni đến Bệnh viện Bạch Mai"
} | ConvertTo-Json

Invoke-RestMethod `
  -Method Post `
  -Uri "http://127.0.0.1:8000/conversation/chat" `
  -ContentType "application/json" `
  -Body $body
```

Response chứa câu trả lời của trợ lý, thông tin còn thiếu, trạng thái hội thoại và audio TTS nếu provider khả dụng. Client cần gửi lại trường `context` ở lượt tiếp theo để duy trì trạng thái.

## Test và lint

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check src tests
.\.venv\Scripts\python.exe -m compileall src tests
```

## Cấu trúc dự án

```text
├── docs/                       # Brief, PRD, kiến trúc, wireframe và hướng dẫn dev
├── eval/                       # Tài nguyên đánh giá STT
├── presentation/               # Tài liệu trình bày
├── scripts/                    # Script hỗ trợ workflow và logging
├── src/
│   ├── api/                    # FastAPI routes
│   ├── core/                   # Cấu hình và logging
│   ├── dialogue/               # Action selector/policy/executor, state và booking mock
│   ├── llm/                    # LLM provider
│   ├── prompts/                # System prompts
│   ├── schemas/                # Request/response models
│   ├── speech/                 # STT và TTS providers
│   ├── web/                    # Giao diện HTML/CSS/JavaScript
│   └── app.py                  # FastAPI entrypoint
└── tests/
    ├── integration/
    └── unit/
```

## Tài liệu

- [Product brief](docs/brief.md)
- [Product requirements](docs/prd.md)
- [Architecture](docs/architecture.md)
- [Wireframe](docs/wireframe.md)
- [Developer guide](docs/developer-guide.md)
- [Kết quả đánh giá thủ công](docs/eval.md)

## Demo video

[Xem video demo V-VoiceRide trên Google Drive](https://drive.google.com/file/d/1HJPkD4OYThkyynwcHL69hyj8o6D4jPbD/view?usp=drive_link)

## License

MIT
