# Architecture: V-VoiceRide

## 1. Mục Đích

Tài liệu này mô tả kiến trúc implementation hiện tại của V-VoiceRide. Trọng tâm là cách hệ thống đang được tổ chức, cách dữ liệu đi qua backend, cách state hội thoại được bảo vệ, và cách các API/web pages phối hợp để tạo booking giả lập an toàn.

V-VoiceRide là một FastAPI web app phục vụ cả API và web UI. Backend là nguồn sự thật cho auth, RBAC, conversation state, booking, speech processing, LLM action selection, geocoding và admin operations.

## 2. System Overview

```mermaid
flowchart TD
    User["User Browser"] --> Web["FastAPI Web Pages<br/>index.html / app.html / admin.html"]
    Web --> Static["Static Assets<br/>auth.js / app.js / admin.js / styles.css"]
    Static --> API["FastAPI API Routers"]

    API --> Auth["Auth Module"]
    API --> Conversation["Conversation Module"]
    API --> Speech["Speech Module"]
    API --> Admin["Admin Module"]

    Conversation --> Dialogue["Dialogue Agent<br/>LLM action + deterministic workflows"]
    Conversation --> TTS["TTS Provider"]
    Speech --> STT["STT Provider"]
    Dialogue --> LLM["OpenAI JSON LLM Provider"]
    Dialogue --> Geo["Vietmap Location Resolver"]

    Auth --> DB[(PostgreSQL)]
    Conversation --> DB
    Admin --> DB
    Speech --> DB
```

### Runtime Stack

- Python `>=3.11,<3.12`
- FastAPI
- Uvicorn
- PostgreSQL
- SQLAlchemy 2
- Alembic
- HTML/CSS/JavaScript thuần
- Docker Compose cho local Postgres/Mailpit
- Dockerfile cho một service FastAPI trên port `7860`

### Entry Points

| Path | Mục đích |
| --- | --- |
| `/` | Trang auth: đăng ký, verify, đăng nhập, gửi lại verification. |
| `/app` | Trang user đặt booking bằng voice/text. |
| `/admin` | Trang admin quản trị user, booking và audit log. |
| `/static/*` | Static assets cho các trang web. |
| `/auth/*` | Auth API. |
| `/conversation/*` | Conversation/booking API. |
| `/speech/*` | Speech utility API. |
| `/admin/*` | Admin API. |

## 3. Source Layout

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

## 4. Request Architecture

### 4.1 Authenticated Routing

```mermaid
flowchart TD
    Start["GET /, /app, or /admin"] --> ReadCookie["Read session cookie"]
    ReadCookie --> SessionLookup["Lookup AuthSession by token hash"]
    SessionLookup --> UserLookup["Load User"]
    UserLookup --> Role{"Role"}
    Role -->|"user"| UserApp["Serve or redirect to /app"]
    Role -->|"admin"| AdminApp["Serve or redirect to /admin"]
    SessionLookup -->|"missing / expired / revoked"| LoginPage["Serve / redirect to auth page"]
```

FastAPI page routes provide same-origin navigation and role-aware redirects. API endpoints still enforce auth and role through dependencies.

### 4.2 Text Conversation Flow

```mermaid
sequenceDiagram
    participant B as Browser app.js
    participant API as /conversation/chat
    participant Store as ConversationStore
    participant Agent as BookingDialogueAgent
    participant DB as PostgreSQL
    participant TTS as TTS Provider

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

### 4.3 Voice Conversation Flow

```mermaid
sequenceDiagram
    participant B as Browser MediaRecorder
    participant API as /conversation/voice
    participant STT as STT Provider
    participant Store as ConversationStore
    participant Agent as BookingDialogueAgent
    participant TTS as TTS Provider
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

### 4.4 Admin Dashboard Flow

```mermaid
sequenceDiagram
    participant A as Browser admin.js
    participant API as Admin API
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

## 5. Core Design Decisions

### 5.1 FastAPI Owns The Application Boundary

FastAPI serves the web pages, static files and JSON APIs from the same origin. This keeps session cookie handling, CSRF protection and local deployment straightforward.

### 5.2 Backend Owns Conversation State

The browser sends `session_id` and the latest user input. The backend loads `ConversationContext` from `conversation_sessions.context_json`, applies dialogue workflow rules, and persists the updated context.

This keeps booking-critical state under backend control:

- required slots
- pending location choices
- draft revision
- confirmation revision
- confirmed flag
- mock booking payload

### 5.3 LLM Selects Actions, Workflows Apply Rules

The dialogue layer splits AI interpretation from state mutation:

```mermaid
flowchart LR
    Input["User message / STT transcript"] --> Selector["LLMDialogueActionSelector"]
    Selector --> Action["Structured DialogueAction"]
    Action --> Policy["DialogueActionPolicy"]
    Policy --> Executor["DialogueActionExecutor"]
    Executor --> Workflow["Slot / Location / Confirmation Workflow"]
    Workflow --> Reply["DialogueReplyBuilder"]
    Reply --> Store["ConversationStore"]
```

The LLM proposes a structured action. Policy and deterministic workflows decide how state changes.

### 5.4 Conversation Context Is The Draft

The booking draft lives inside `ConversationContext.slots`:

- `pickup`
- `destination`
- `vehicle_type`

Location fields can be raw strings or resolved `BookingLocation` objects. When the assistant prepares readback, it records `confirmation_revision = draft_revision`. When the draft changes, `draft_revision` increments.

### 5.5 Booking Persistence Happens After Confirmation

`ConfirmationWorkflow.confirm()` validates required slots and revision freshness, then creates a `MockBooking`. `ConversationStore.save_reply()` persists the booking row when the reply context is confirmed.

## 6. Data Model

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
```

### Tables

| Table | Purpose |
| --- | --- |
| `users` | Account identity, role, verification and disabled state. |
| `auth_sessions` | Opaque login sessions and CSRF token hashes. |
| `email_verification_tokens` | Email verification lifecycle. |
| `conversation_sessions` | Per-user conversation state and current draft context. |
| `conversation_turns` | User/assistant transcript history. |
| `bookings` | Persisted mock bookings after confirmation. |
| `audit_logs` | Admin action audit trail. |
| `rate_limit_events` | Auth flow rate limit records. |

## 7. Conversation State Machine

### 7.1 State Codes

| State | Meaning |
| --- | --- |
| `collecting_details` | Collecting pickup, destination and vehicle type. |
| `clarifying_location` | Waiting for user to select or refine a location candidate. |
| `awaiting_confirmation` | Required slots are complete and readback is ready. |
| `selecting_field_to_change` | User declined confirmation and is choosing what to edit. |
| `booking_confirmed` | Booking is confirmed in the conversation context. |

### 7.2 State Flow

```mermaid
stateDiagram-v2
    [*] --> collecting_details
    collecting_details --> collecting_details: update missing slots
    collecting_details --> clarifying_location: multiple location candidates
    clarifying_location --> clarifying_location: invalid choice or refine
    clarifying_location --> collecting_details: location selected
    collecting_details --> awaiting_confirmation: required slots complete
    awaiting_confirmation --> collecting_details: update slot
    awaiting_confirmation --> selecting_field_to_change: reject confirmation
    selecting_field_to_change --> collecting_details: choose/update field
    awaiting_confirmation --> booking_confirmed: confirm with current revision
    booking_confirmed --> booking_confirmed: repeat confirmation
    booking_confirmed --> collecting_details: update booking slots
```

### 7.3 Required Slots

The confirmation workflow requires:

- pickup
- destination
- vehicle type

### 7.4 Revision Guard

```mermaid
flowchart TD
    Draft["Draft slots"] --> Readback["Readback generated"]
    Readback --> Revision["confirmation_revision = draft_revision"]
    Revision --> UserEdit{"User edits slot?"}
    UserEdit -->|"yes"| Increment["draft_revision increments"]
    Increment --> NewReadback["New readback required"]
    UserEdit -->|"no"| Confirm["Confirm booking"]
    Confirm --> Check{"confirmation_revision == draft_revision"}
    Check -->|"yes"| Persist["Persist booking"]
    Check -->|"no"| NewReadback
```

The revision guard protects the app from confirming an older readback after the user changes pickup, destination or vehicle type.

## 8. API Surface

### Auth API

| Method | Endpoint | Access | Purpose |
| --- | --- | --- | --- |
| `POST` | `/auth/register` | Public | Create user and send verification email. |
| `GET` | `/auth/verify?token=...` | Public | Consume verification token. |
| `POST` | `/auth/resend-verification` | Public | Send a new verification email. |
| `POST` | `/auth/login` | Public | Create auth session and CSRF token. |
| `POST` | `/auth/logout` | Auth + CSRF | Revoke current session. |
| `GET` | `/auth/me` | Auth | Return current user. |
| `GET` | `/auth/csrf` | Auth | Rotate CSRF token. |

### Conversation API

| Method | Endpoint | Access | Purpose |
| --- | --- | --- | --- |
| `GET` | `/conversation/sessions` | User | List current user's conversations. |
| `POST` | `/conversation/chat` | User + CSRF | Handle one text turn. |
| `POST` | `/conversation/voice` | User + CSRF | Transcribe audio and handle one dialogue turn. |

### Speech API

| Method | Endpoint | Access | Purpose |
| --- | --- | --- | --- |
| `POST` | `/speech/transcribe` | User + CSRF | Direct STT utility endpoint. |
| `POST` | `/speech/synthesize` | User + CSRF | Direct TTS utility endpoint. |

### Admin API

| Method | Endpoint | Access | Purpose |
| --- | --- | --- | --- |
| `GET` | `/admin/users` | Admin | List users. |
| `PATCH` | `/admin/users/{user_id}/disabled` | Admin + CSRF | Toggle user disabled state. |
| `GET` | `/admin/bookings` | Admin | List bookings. |
| `PATCH` | `/admin/bookings/{booking_id}/status` | Admin + CSRF | Set booking status to `cancelled` or `completed`. |
| `GET` | `/admin/audit-logs` | Admin | List recent audit logs. |

## 9. Frontend Architecture

### Pages And Scripts

| Page | Script | Responsibilities |
| --- | --- | --- |
| `src/web/index.html` | `auth.js` | Register, verify status, resend verification, login. |
| `src/web/app.html` | `app.js` | Voice/text booking UI, conversation history, TTS playback, booking summary. |
| `src/web/admin.html` | `admin.js` | Admin tables for users, bookings and audit logs. |

### Browser APIs

- `MediaRecorder` records voice input.
- `navigator.mediaDevices.getUserMedia` requests microphone access.
- `crypto.randomUUID()` creates client conversation ids.
- `fetch()` calls same-origin JSON APIs.
- `Audio` plays TTS audio returned by backend.
- `sessionStorage` caches the CSRF token for JS requests.

### User App UI State

The browser keeps short-lived interaction state:

- active conversation id
- selected conversation option
- latest backend conversation context
- recording state
- latest TTS audio URL
- chat log DOM
- CSRF token cache

Backend responses drive persisted state rendering.

## 10. Security Architecture

### Authentication

- Passwords are hashed with Argon2.
- Session tokens are random opaque values.
- Database stores session token hashes.
- CSRF tokens are random opaque values.
- Database stores CSRF token hashes.
- Email verification gates login.
- Disabled user sessions are revoked when admin disables the account.

### RBAC

Backend dependencies enforce access:

- `require_user`
- `require_admin`
- `get_auth_context`
- `verify_csrf`

User-owned data is queried by current `user_id`. Admin mutations create audit log rows.

### Secret Handling

Backend-only values are configured by environment variables:

- `DATABASE_URL`
- `OPENAI_API_KEY`
- `VIETMAP_API_KEY`
- SMTP credentials
- `ADMIN_USERS_JSON`

## 11. Providers

### STT

Configured by `STT_PROVIDER`:

- `zipformer`
- `openai`
- `mock`

### TTS

Configured by `TTS_PROVIDER`:

- `openai`
- `piper`
- `fpt_ai`
- `mock`

### LLM

Configured by:

- `LLM_PROVIDER=openai`
- `OPENAI_DIALOGUE_MODEL`

### Geocoding

Configured by:

- `MAP_PROVIDER=vietmap`
- `VIETMAP_API_KEY`
- `VIETMAP_SEARCH_URL`
- `VIETMAP_DISPLAY_TYPE`
- `VIETMAP_FOCUS`
- `VIETMAP_TIMEOUT_SECONDS`

`LocationWorkflow` uses the resolver to turn ambiguous pickup/destination text into selectable `LocationCandidate` objects.

## 12. Observability

Logging uses a JSON formatter.

Key event names:

- `conversation_turn_received`
- `stt_completed`
- `conversation_turn_completed`
- `conversation_turn_failed`
- `tts_failed`
- `dialogue_action_decision`

Sensitive dialogue fields are redacted by default. `EVAL_LOGGING=true` enables richer logs for evaluation runs.

Audit logs persist admin changes to users and bookings.

## 13. Deployment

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

The Docker image:

- uses `python:3.11-slim`
- installs `espeak-ng` and `ffmpeg`
- copies `src`
- copies local STT/TTS model folders
- installs the package with `.[local-tts]`
- runs Uvicorn on port `7860`

### Database Migration

Schema changes are managed by Alembic:

```powershell
python -m alembic upgrade head
```

The migration set creates the auth, conversation, booking, audit and rate-limit tables used by the app.

## 14. Testing Strategy

The current test suite covers:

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

Quality gates:

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check src tests
.\.venv\Scripts\python.exe -m compileall src tests migrations
```

## 15. Architecture Summary

V-VoiceRide is organized around one backend-owned booking conversation loop:

```mermaid
flowchart LR
    Input["Voice or text input"] --> Context["Load server context"]
    Context --> Action["Select dialogue action"]
    Action --> Rules["Apply policy and workflow"]
    Rules --> Reply["Build assistant reply"]
    Reply --> Persist["Persist context, turns, booking"]
    Persist --> UI["Render updated UI"]
```

The main architectural boundary is the separation between AI interpretation and deterministic state mutation. This keeps the booking confirmation flow testable while still allowing natural Vietnamese voice/text input.
