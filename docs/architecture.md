# Kiến trúc: V-VoiceRide

## 1. Mục đích

Tài liệu này mô tả kiến trúc triển khai hiện tại của V-VoiceRide. Trọng tâm là cách hệ thống được tổ chức, cách dữ liệu đi qua backend, cách state hội thoại được bảo vệ, và cách các API/web pages phối hợp để tạo booking giả lập an toàn.

V-VoiceRide là ứng dụng web FastAPI phục vụ cả API và web UI. Backend là nguồn sự thật cho auth, RBAC, conversation state, booking, speech processing, LLM action selection, geocoding và admin operations.

## 2. Tổng quan hệ thống

```mermaid
flowchart TD
    User["Trình duyệt user"] --> Web["FastAPI web pages<br/>index.html / app.html / admin.html"]
    Web --> Static["Static assets<br/>auth.js / app.js / admin.js / styles.css"]
    Static --> API["FastAPI API routers"]

    API --> Auth["Module auth"]
    API --> Conversation["Module conversation"]
    API --> Speech["Module speech"]
    API --> Admin["Module admin"]

    Conversation --> Dialogue["Dialogue agent<br/>LLM action + workflow deterministic"]
    Conversation --> TTS["TTS provider"]
    Speech --> STT["STT provider"]
    Dialogue --> LLM["OpenAI JSON LLM provider"]
    Dialogue --> Geo["Vietmap location resolver"]

    Auth --> DB[(PostgreSQL)]
    Conversation --> DB
    Admin --> DB
```

### Công nghệ runtime

- Python `>=3.11,<3.12`
- FastAPI
- Uvicorn
- PostgreSQL
- SQLAlchemy 2
- Alembic
- HTML/CSS/JavaScript thuần
- Docker Compose cho local Postgres/Mailpit
- Dockerfile cho một service FastAPI trên port `7860`

### Điểm vào

| Path | Mục đích |
| --- | --- |
| `/` | Trang auth: đăng ký, verify, đăng nhập, gửi lại verification. |
| `/app` | Trang user đặt booking bằng voice/text. |
| `/admin` | Trang admin quản trị user, booking và audit log. |
| `/static/*` | Static assets cho các trang web. |
| `/auth/*` | API auth. |
| `/conversation/*` | Conversation/booking API. |
| `/speech/*` | Speech utility API. |
| `/admin/*` | API admin. |

## 3. Cấu trúc mã nguồn

```txt
src/
  app.py
  api/
    conversation_routes.py
    speech_routes.py
  admin/
    routes.py
    schemas.py
  auth/
    bootstrap.py
    dependencies.py
    mailer.py
    rate_limit.py
    routes.py
    schemas.py
    security.py
  core/
    config.py
    logging.py
    telemetry.py
  database/
    base.py
    conversation_store.py
    models.py
    serialization.py
    session.py
  dialogue/
    actions/
    locations/
    replies/
    workflows/
    agent.py
    booking_service.py
    factory.py
  llm/
    base.py
    factory.py
    openai_json_provider.py
  prompts/
  schemas/
  speech/
    speech_to_text/
    text_to_speech/
  web/
    index.html
    app.html
    admin.html
    static/
      auth.js
      app.js
      admin.js
      styles.css
```

## 4. Kiến trúc request

### 4.1 Điều hướng theo auth

```mermaid
flowchart TD
    Start["GET /, /app hoặc /admin"] --> ReadCookie["Đọc session cookie"]
    ReadCookie --> SessionLookup["Tìm AuthSession bằng token hash"]
    SessionLookup --> UserLookup["Load User"]
    UserLookup --> Role{"Role"}
    Role -->|"user"| UserApp["Serve hoặc redirect tới /app"]
    Role -->|"admin"| AdminApp["Serve hoặc redirect tới /admin"]
    SessionLookup -->|"missing / expired / revoked"| LoginPage["Serve / redirect tới trang auth"]
```

Các page route của FastAPI xử lý điều hướng cùng origin và redirect theo role. API endpoint vẫn enforce auth/role qua dependencies.

### 4.2 Luồng conversation bằng text

```mermaid
sequenceDiagram
    participant B as Trình duyệt app.js
    participant API as /conversation/chat
    participant Store as ConversationStore
    participant Agent as BookingDialogueAgent
    participant DB as PostgreSQL
    participant TTS as TTS provider

    B->>API: POST session_id + message + CSRF
    API->>Store: load_context(user_id, session_id)
    Store->>DB: SELECT conversation session
    DB-->>Store: context_json
    Store-->>API: ConversationContext
    API->>Agent: handle_turn(message, context)
    Agent-->>API: ConversationReply
    API->>TTS: synthesize(reply.tts_text)
    TTS-->>API: audio payload
    API->>Store: save_reply(user turn, assistant turn, context)
    Store->>DB: UPSERT conversation + turns + booking if confirmed
    API-->>B: ConversationReply
```

### 4.3 Luồng conversation bằng voice

```mermaid
sequenceDiagram
    participant B as Trình duyệt MediaRecorder
    participant API as /conversation/voice
    participant STT as STT provider
    participant Store as ConversationStore
    participant Agent as BookingDialogueAgent
    participant TTS as TTS provider
    participant DB as PostgreSQL

    B->>API: POST session_id + audio_base64 + mime_type + CSRF
    API->>Store: load_context(user_id, session_id)
    Store->>DB: SELECT context_json
    DB-->>Store: ConversationContext
    API->>STT: transcribe(audio)
    STT-->>API: transcript
    API->>Agent: handle_turn(transcript, context)
    Agent-->>API: ConversationReply
    API->>TTS: synthesize(reply.tts_text)
    TTS-->>API: audio payload
    API->>Store: save transcript, reply, context, booking if confirmed
    Store->>DB: COMMIT
    API-->>B: transcript + ConversationReply
```

### 4.4 Luồng dashboard admin

```mermaid
sequenceDiagram
    participant A as Trình duyệt admin.js
    participant API as API admin
    participant DB as PostgreSQL

    A->>API: GET /admin/users
    API->>DB: SELECT users
    DB-->>API: users
    API-->>A: AdminUserResponse[]

    A->>API: GET /admin/bookings
    API->>DB: SELECT bookings JOIN users
    DB-->>API: booking rows
    API-->>A: AdminBookingResponse[]

    A->>API: PATCH /admin/bookings/{id}/status + CSRF
    API->>DB: update booking + insert audit log
    DB-->>API: committed booking
    API-->>A: AdminBookingResponse
```

## 5. Quyết định thiết kế cốt lõi

### 5.1 FastAPI quản lý ranh giới ứng dụng

FastAPI phục vụ web pages, static files và JSON APIs từ cùng origin. Cách này giúp xử lý session cookie, CSRF protection và local deployment gọn hơn.

### 5.2 Backend quản lý conversation state

Trình duyệt gửi `session_id` và input mới nhất của user. Backend load `ConversationContext` từ `conversation_sessions.context_json`, áp dụng rule trong dialogue workflow, rồi lưu context đã cập nhật.

Nhờ vậy các state quan trọng cho booking luôn nằm dưới quyền kiểm soát của backend:

- required slots
- pending location choices
- draft revision
- confirmation revision
- confirmed flag
- mock booking payload

### 5.3 LLM chọn action, workflow áp dụng rule

Dialogue layer tách việc AI diễn giải câu nói khỏi việc mutate state:

```mermaid
flowchart LR
    Input["Tin nhắn user / STT transcript"] --> Selector["LLMDialogueActionSelector"]
    Selector --> Action["DialogueAction có cấu trúc"]
    Action --> Policy["DialogueActionPolicy"]
    Policy --> Executor["DialogueActionExecutor"]
    Executor --> Workflow["Slot / Location / Confirmation workflow"]
    Workflow --> Reply["DialogueReplyBuilder"]
    Reply --> Store["ConversationStore"]
```

LLM đề xuất một action có cấu trúc. Policy và deterministic workflows quyết định state có được thay đổi hay không.

### 5.4 ConversationContext là bản nháp booking

Booking draft nằm trong `ConversationContext.slots`:

- `pickup`
- `destination`
- `vehicle_type`

Location fields có thể là raw string hoặc object `BookingLocation` đã resolve. Khi assistant chuẩn bị readback, hệ thống ghi `confirmation_revision = draft_revision`. Khi draft thay đổi, `draft_revision` tăng.

### 5.5 Booking chỉ được lưu sau confirmation

`ConfirmationWorkflow.confirm()` kiểm tra required slots và revision freshness, sau đó tạo `MockBooking`. `ConversationStore.save_reply()` lưu booking row khi reply context đã confirmed.

## 6. Mô hình dữ liệu

```mermaid
erDiagram
    USERS ||--o{ AUTH_SESSIONS : owns
    USERS ||--o{ EMAIL_VERIFICATION_TOKENS : owns
    USERS ||--o{ CONVERSATION_SESSIONS : owns
    USERS ||--o{ BOOKINGS : owns
    USERS ||--o{ AUDIT_LOGS : acts
    CONVERSATION_SESSIONS ||--o{ CONVERSATION_TURNS : contains

    USERS {
        int id PK
        string email
        string display_name
        string password_hash
        string role
        datetime email_verified_at
        datetime disabled_at
        datetime created_at
        datetime updated_at
    }

    AUTH_SESSIONS {
        int id PK
        string token_hash
        string csrf_token_hash
        int user_id FK
        datetime expires_at
        datetime revoked_at
        datetime created_at
    }

    EMAIL_VERIFICATION_TOKENS {
        int id PK
        string token_hash
        int user_id FK
        datetime expires_at
        datetime consumed_at
        datetime created_at
    }

    CONVERSATION_SESSIONS {
        int id PK
        int user_id FK
        string client_session_id
        json context_json
        datetime created_at
        datetime updated_at
    }

    CONVERSATION_TURNS {
        int id PK
        int user_id FK
        int conversation_session_id FK
        string role
        text text
        string reply_type
        datetime created_at
    }

    BOOKINGS {
        int id PK
        string booking_id
        int owner_user_id FK
        json pickup_json
        text pickup_text
        json destination_json
        text destination_text
        string vehicle_type
        string status
        datetime created_at
        datetime updated_at
    }

    AUDIT_LOGS {
        int id PK
        int actor_user_id FK
        string action
        string entity_type
        string entity_id
        json before_json
        json after_json
        datetime created_at
    }

    RATE_LIMIT_EVENTS {
        int id PK
        string key
        string action
        datetime created_at
    }
```

### Các bảng

| Bảng | Mục đích |
| --- | --- |
| `users` | Danh tính account, role, trạng thái verification và disabled. |
| `auth_sessions` | Login sessions dạng opaque và CSRF token hashes. |
| `email_verification_tokens` | Vòng đời email verification. |
| `conversation_sessions` | Conversation state và draft context theo từng user. |
| `conversation_turns` | Lịch sử transcript user/assistant. |
| `bookings` | Mock bookings đã được lưu sau confirmation. |
| `audit_logs` | Audit trail cho thao tác admin. |
| `rate_limit_events` | Bản ghi rate limit của auth flow. |

## 7. State machine của conversation

### 7.1 Mã trạng thái

| State | Ý nghĩa |
| --- | --- |
| `collecting_details` | Đang thu thập pickup, destination và vehicle type. |
| `clarifying_location` | Đang chờ user chọn hoặc refine location candidate. |
| `awaiting_confirmation` | Required slots đã đủ và readback đã sẵn sàng. |
| `selecting_field_to_change` | User từ chối confirmation và đang chọn field cần sửa. |
| `booking_confirmed` | Booking đã được confirmed trong conversation context. |

### 7.2 Luồng trạng thái

```mermaid
flowchart TD
    Start["Bắt đầu"] --> Collect["collecting_details"]
    Collect -->|"Cập nhật slot"| Collect
    Collect -->|"Nhiều candidate"| Clarify["clarifying_location"]
    Clarify -->|"Chọn sai / refine"| Clarify
    Clarify -->|"Đã chọn location"| Collect
    Collect -->|"Đủ slot"| Await["awaiting_confirmation"]
    Await -->|"Sửa slot"| Collect
    Await -->|"Từ chối"| Change["selecting_field_to_change"]
    Change -->|"Chọn field / cập nhật"| Collect
    Await -->|"Confirm hợp lệ"| Confirmed["booking_confirmed"]
    Confirmed -->|"Confirm lại"| Confirmed
    Confirmed -->|"Sửa booking"| Collect
```

### 7.3 Required slots

Confirmation workflow yêu cầu:

- pickup
- destination
- vehicle type

### 7.4 Revision guard

```mermaid
flowchart TD
    Draft["Draft slots"] --> Readback["Readback được tạo"]
    Readback --> Revision["confirmation_revision = draft_revision"]
    Revision --> UserEdit{"User sửa slot?"}
    UserEdit -->|"có"| Increment["draft_revision tăng"]
    Increment --> NewReadback["Cần readback mới"]
    UserEdit -->|"không"| Confirm["Confirm booking"]
    Confirm --> Check{"confirmation_revision == draft_revision"}
    Check -->|"đúng"| Persist["Lưu booking"]
    Check -->|"sai"| NewReadback
```

Revision guard bảo vệ app khỏi việc confirm một readback cũ sau khi user thay đổi pickup, destination hoặc vehicle type.

## 8. Bề mặt API

### API auth

| Phương thức | Endpoint | Quyền | Mục đích |
| --- | --- | --- | --- |
| `POST` | `/auth/register` | Public | Tạo user và gửi verification email. |
| `GET` | `/auth/verify?token=...` | Public | Consume verification token và redirect về trang auth. |
| `POST` | `/auth/resend-verification` | Public | Gửi verification email mới. |
| `POST` | `/auth/login` | Public | Tạo auth session và CSRF token. |
| `POST` | `/auth/logout` | Auth + CSRF | Revoke session hiện tại. |
| `GET` | `/auth/me` | Auth | Trả về current user. |
| `GET` | `/auth/csrf` | Auth | Rotate CSRF token. |

### API conversation

| Phương thức | Endpoint | Quyền | Mục đích |
| --- | --- | --- | --- |
| `GET` | `/conversation/sessions` | User | Liệt kê conversation của current user. |
| `POST` | `/conversation/chat` | User + CSRF | Xử lý một text turn. |
| `POST` | `/conversation/voice` | User + CSRF | Chuyển audio thành transcript rồi xử lý một dialogue turn. |

### API speech

| Phương thức | Endpoint | Quyền | Mục đích |
| --- | --- | --- | --- |
| `POST` | `/speech/transcribe` | User + CSRF | STT utility endpoint trực tiếp. |
| `POST` | `/speech/synthesize` | User + CSRF | TTS utility endpoint trực tiếp. |

### API admin

| Phương thức | Endpoint | Quyền | Mục đích |
| --- | --- | --- | --- |
| `GET` | `/admin/users` | Admin | Liệt kê users. |
| `PATCH` | `/admin/users/{user_id}/disabled` | Admin + CSRF | Bật/tắt trạng thái disabled của user thường. |
| `GET` | `/admin/bookings` | Admin | Liệt kê bookings. |
| `PATCH` | `/admin/bookings/{booking_id}/status` | Admin + CSRF | Đổi booking status sang `cancelled` hoặc `completed`. |
| `GET` | `/admin/audit-logs` | Admin | Liệt kê audit logs gần nhất. |

## 9. Kiến trúc frontend

### Trang và script

| Trang | Script | Trách nhiệm |
| --- | --- | --- |
| `src/web/index.html` | `auth.js` | Register, verify status, resend verification, login. |
| `src/web/app.html` | `app.js` | UI đặt xe bằng voice/text, conversation history, TTS playback, booking summary. |
| `src/web/admin.html` | `admin.js` | Bảng admin cho users, bookings và audit logs. |

### API trình duyệt

- `MediaRecorder` ghi voice input.
- `navigator.mediaDevices.getUserMedia` xin quyền microphone.
- `crypto.randomUUID()` tạo client conversation id.
- `fetch()` gọi same-origin JSON APIs.
- `Audio` phát TTS audio backend trả về.
- `sessionStorage` cache CSRF token cho JS requests.

### UI state của user app

Trình duyệt giữ state tương tác ngắn hạn:

- active conversation id
- selected conversation option
- backend conversation context mới nhất
- recording state
- TTS audio URL mới nhất
- chat log DOM
- CSRF token cache

Backend response quyết định phần persisted state được render.

## 10. Kiến trúc bảo mật

### Xác thực

- Password được hash bằng Argon2.
- Session token là giá trị random opaque.
- Database chỉ lưu session token hash.
- CSRF token là giá trị random opaque.
- Database chỉ lưu CSRF token hash.
- Email verification là điều kiện trước khi login.
- Sessions của user bị disabled sẽ bị revoke khi admin khóa account.

### RBAC

Backend dependencies enforce quyền truy cập:

- `require_user`
- `require_admin`
- `get_auth_context`
- `verify_csrf`

Dữ liệu thuộc user được query theo current `user_id`. Mutation của admin tạo audit log row.

### Quản lý secret

Các giá trị chỉ dùng ở backend được cấu hình bằng environment variables:

- `DATABASE_URL`
- `PUBLIC_APP_URL`
- `OPENAI_API_KEY`
- `VIETMAP_API_KEY`
- SMTP credentials
- `ADMIN_USERS_JSON`

## 11. Provider và nhà cung cấp ngoài

### STT

Cấu hình bằng `STT_PROVIDER`:

| Provider | Ghi chú env |
| --- | --- |
| `zipformer` | Dùng `STT_ZIPFORMER_MODEL_DIR`, `STT_ZIPFORMER_PROVIDER`, `STT_FFMPEG_PATH`, `STT_MAX_AUDIO_BYTES`, `STT_TIMEOUT_SECONDS`. |
| `openai` | Dùng `OPENAI_API_KEY` và `OPENAI_STT_MODEL`. |
| `mock` | Fallback cho test/demo không cần STT bên ngoài. |

### TTS

Cấu hình bằng `TTS_PROVIDER`:

| Provider | Ghi chú env |
| --- | --- |
| `openai` | Dùng `OPENAI_API_KEY`, `OPENAI_TTS_MODEL`, `OPENAI_TTS_VOICE`. |
| `piper` | Dùng `TTS_PIPER_MODEL_PATH`, `TTS_PIPER_CONFIG_PATH`, `TTS_PIPER_USE_CUDA` và các env tuning. |
| `fpt_ai` | Đã được register trong factory nhưng hiện raise `NotImplementedError`. |
| `mock` | Fallback cho test/demo không cần TTS bên ngoài. |

### LLM

Cấu hình bằng:

- `LLM_PROVIDER=openai`
- `OPENAI_DIALOGUE_MODEL`
- `OPENAI_API_KEY`

### Geocoding

Cấu hình bằng:

- `MAP_PROVIDER=vietmap`
- `VIETMAP_API_KEY`
- `VIETMAP_SEARCH_URL`
- `VIETMAP_DISPLAY_TYPE`
- `VIETMAP_FOCUS`
- `VIETMAP_CITY_ID`
- `VIETMAP_ADMIN_NEW`
- `VIETMAP_TIMEOUT_SECONDS`

`LocationWorkflow` dùng resolver để chuyển pickup/destination text mơ hồ thành các object `LocationCandidate` cho user lựa chọn. Workflow lấy tối đa 5 candidates từ resolver response.

## 12. Logging và quan sát hệ thống

Logging dùng JSON formatter.

Các event name chính:

- `conversation_turn_received`
- `stt_completed`
- `stt_failed`
- `tts_completed`
- `conversation_turn_completed`
- `conversation_turn_failed`
- `tts_failed`
- `dialogue_action_decision`
- `dialogue_turn_completed`
- `db_context_load_completed`
- `db_persistence_completed`

Các field hội thoại nhạy cảm được redact mặc định. `EVAL_LOGGING=true` bật log chi tiết hơn cho evaluation runs.

In-process metric collection mặc định bị tắt và được bật bằng `EVAL_COLLECT_TELEMETRY=true`.

Audit logs lưu thay đổi admin thực hiện trên users và bookings.

## 13. Triển khai

### Local

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
Copy-Item .env.example .env
docker compose up -d postgres mailpit
python -m alembic upgrade head
python -m uvicorn app:app --app-dir src --reload --host 127.0.0.1 --port 8000
```

### Docker

Docker image hiện tại:

- dùng `python:3.11-slim`
- cài `espeak-ng` và `ffmpeg`
- copy `src`
- copy local STT/TTS model folders từ `tmp/stt/zipformer-30m` và `tmp/tts`
- cài package với `.[local-tts]`
- chạy Uvicorn trên port `7860`

Dockerfile hiện default `STT_PROVIDER=zipformer` và `TTS_PROVIDER=piper`, nên image build cần các local model folders tồn tại trừ khi Dockerfile/config được đổi sang mock hoặc OpenAI speech providers.

### Migration database

Thay đổi schema được quản lý bằng Alembic:

```powershell
python -m alembic upgrade head
```

Migration hiện tạo các bảng auth, conversation, booking, audit và rate-limit mà app sử dụng.

## 14. Chiến lược kiểm thử

Test suite hiện tại cover:

- auth bootstrap
- auth/RBAC
- admin API
- conversation API
- conversation persistence
- dialogue agent
- dialogue action policy
- dialogue action selector
- location resolver
- logging
- LLM provider
- prompts
- speech services
- speech API
- health
- config

Kiểm tra chất lượng:

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check src tests
.\.venv\Scripts\python.exe -m compileall src tests migrations
```

## 15. Tóm tắt kiến trúc

V-VoiceRide được tổ chức quanh một vòng lặp booking conversation do backend làm chủ:

```mermaid
flowchart LR
    Input["Voice hoặc text input"] --> Context["Load context từ server"]
    Context --> Action["Chọn dialogue action"]
    Action --> Rules["Áp dụng policy và workflow"]
    Rules --> Reply["Tạo assistant reply"]
    Reply --> Persist["Lưu context, turns, booking"]
    Persist --> UI["Render UI mới"]
```

Ranh giới kiến trúc quan trọng nhất là tách AI interpretation khỏi deterministic state mutation. Nhờ đó luồng confirmation booking vẫn testable trong khi user vẫn có thể nói/nhập tiếng Việt tự nhiên.
