# Developer Guide V-VoiceRide

Guide này mô tả cách setup, chạy, test và deploy nhánh có DB production, auth/RBAC, Admin dashboard và conversation persistence.

## 1. Setup local

Yêu cầu:

- Python 3.11.x
- PowerShell
- Docker Desktop hoặc Postgres local tương đương
- OpenAI key nếu chạy dialogue/STT/TTS thật
- Vietmap key nếu chạy location search thật

Lệnh setup:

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

Mở:

- App/login: `http://127.0.0.1:8000`
- Swagger: `http://127.0.0.1:8000/docs`
- Mailpit inbox: `http://127.0.0.1:8025`

Nếu thay `.env`, restart server.

## 2. Database và migration

Runtime DB dùng SQLAlchemy qua `DATABASE_URL`.

Local default:

```env
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/vvoiceride
PUBLIC_APP_URL=http://127.0.0.1:8000
```

Production nhẹ:

- Supabase Postgres phù hợp cho MVP production.
- Với long-running container/VM, ưu tiên direct Postgres connection nếu môi trường deploy hỗ trợ network cần thiết.
- Nếu host chỉ hỗ trợ IPv4 và Supabase project không có IPv4 add-on, dùng Supabase pooler/session pooler.
- Không dùng Supabase Auth, REST API hoặc frontend SDK trong v1.
- Backend FastAPI là client duy nhất nói chuyện với DB.
- `PUBLIC_APP_URL` phải là domain public thật khi deploy hoặc URL tunnel khi test qua Internet.

Migration policy:

- Không auto-migrate khi app startup.
- Trước khi deploy version mới, chạy:

```powershell
python -m alembic upgrade head
```

Rollback smoke local:

```powershell
python -m alembic downgrade base
python -m alembic upgrade head
```

Schema chính:

- `users`
- `auth_sessions`
- `email_verification_tokens`
- `conversation_sessions`
- `conversation_turns`
- `bookings`
- `audit_logs`
- `rate_limit_events`

Không commit database local, dump dữ liệu thật hoặc secret.

Nếu cần hướng dẫn riêng cho teammate setup `.env` và dùng chung Supabase, xem [env-and-supabase-setup.md](env-and-supabase-setup.md).

## 3. Auth, email verification và admin seed

Auth v1 tự quản lý trong backend:

- Email/password.
- Password hash bằng Argon2.
- Public registration luôn tạo role `user`.
- User phải verify email trước khi login.
- Verification link dùng `PUBLIC_APP_URL` nếu biến này được set; nếu không, app dùng host của request.
- Click verification link thành công redirect về `/?verified=1`, không trả JSON thô.
- Login tạo opaque session token; DB chỉ lưu token hash.
- Cookie session `HttpOnly`, `SameSite=Strict`.
- Production HTTPS phải set `AUTH_COOKIE_SECURE=true`.

Biến auth/email:

```env
AUTH_SESSION_TTL_HOURS=24
AUTH_COOKIE_SECURE=false
AUTH_CSRF_COOKIE_NAME=vvr_csrf
EMAIL_VERIFICATION_TTL_HOURS=24
RATE_LIMIT_WINDOW_SECONDS=900
RATE_LIMIT_MAX_ATTEMPTS=20

SMTP_HOST=localhost
SMTP_PORT=1025
SMTP_USERNAME=
SMTP_PASSWORD=
SMTP_FROM_EMAIL=no-reply@v-voiceride.local
SMTP_USE_TLS=false
```

Local dùng Mailpit qua Docker Compose. Sau khi register, mở `http://127.0.0.1:8025` để lấy verification link.

Nếu test với người khác khi chưa deploy, dùng tunnel như ngrok/Cloudflare Tunnel và set:

```env
PUBLIC_APP_URL=https://<public-tunnel-domain>
```

Nếu deploy thật, set:

```env
PUBLIC_APP_URL=https://<production-domain>
```

Nếu `SMTP_HOST` rỗng, backend chỉ log verification link; phù hợp test/dev tối giản, không phù hợp production.

Admin seed:

```env
ADMIN_USERS_JSON=[{"email":"admin@example.com","display_name":"V-VoiceRide Admin","password":"change-this-admin-password"}]
```

Quy tắc:

- Có thể seed nhiều admin bằng JSON array.
- Nếu email admin chưa tồn tại: tạo role `admin`, đánh dấu email verified.
- Nếu email đã là admin: bỏ qua, không tạo trùng, không tự đổi password.
- Nếu email đã là user thường: startup fail để tránh âm thầm nâng quyền.
- Không có public admin signup.
- Đổi password admin bằng cách đổi `ADMIN_USERS_JSON` không update admin đã tồn tại; cần reset thủ công trong DB.

## 4. Phân quyền route

HTML:

- `/`: login/register/resend verification.
- `/app`: chỉ role `user`.
- `/admin`: chỉ role `admin`.

Auth API:

- `POST /auth/register`
- `GET /auth/verify?token=...` — verify token rồi redirect về `/`
- `POST /auth/resend-verification`
- `POST /auth/login`
- `POST /auth/logout`
- `GET /auth/me`
- `GET /auth/csrf`

User API:

- `POST /conversation/chat`
- `POST /conversation/voice`
- `POST /speech/transcribe`
- `POST /speech/synthesize`

Admin API:

- `GET /admin/users`
- `PATCH /admin/users/{user_id}/disabled`
- `GET /admin/bookings`
- `PATCH /admin/bookings/{booking_id}/status`
- `GET /admin/audit-logs`

HTTP behavior:

- Chưa login: `401`.
- Sai role: `403`.
- Email trùng: `409`.
- User chưa verify email login: `403`.
- User bị khóa: `403`; session cũ bị revoke khi request tới.
- Thiếu/sai CSRF trên mutating protected request: `403`.

CSRF:

- Login trả `csrf_token` và set readable CSRF cookie.
- Frontend lưu token trong `sessionStorage`.
- Protected POST/PATCH gửi header `X-CSRF-Token`.

## 5. Conversation và booking persistence

Client chỉ gửi:

```json
{
  "session_id": "client-session-id",
  "message": "Tôi muốn đặt xe..."
}
```

Client không được gửi `context`. Nếu gửi field extra như `context`, API trả validation error.

Backend flow:

```text
session cookie -> user_id
session_id -> load ConversationContext theo (user_id, session_id)
Dialogue agent xử lý turn
save context_json + text turns
persist booking nếu context.confirmed và context.booking tồn tại
return reply + context cho UI/debug
```

Isolation:

- Hai user dùng cùng `session_id` vẫn có context riêng.
- Conversation turns chỉ lưu text user/assistant, không lưu raw audio/base64.
- Admin booking API không expose raw context/audio/token/password hash.

Booking:

- Chỉ tạo sau explicit confirmation trong state machine.
- Status DB v1: `confirmed`, `cancelled`, `completed`.
- Retry cùng booking ID của cùng user không tạo duplicate.
- Booking ID trùng của user khác bị chặn.
- Admin chỉ đổi booking `confirmed` sang `cancelled` hoặc `completed`.

## 6. Làm việc theo nhóm

Mỗi developer có DB local riêng nếu dùng Docker Compose local. Vì vậy:

- User thường phải đăng ký lại trên DB của từng máy.
- Admin được seed lại từ `ADMIN_USERS_JSON` của từng môi trường.
- Việc seed cùng email admin trên cùng DB không tạo duplicate.
- Nếu teammate dùng Supabase project khác, dữ liệu user/session/conversation/booking không tự đồng bộ.
- Nếu muốn cùng nhìn một dataset, cả team phải trỏ cùng một `DATABASE_URL` hoặc dùng cùng Supabase project.

Không share SQLite file hay DB dump chứa dữ liệu thật qua Git. Với production/demo chung, dùng Postgres managed.

Một browser profile chỉ có một session cookie. Muốn xem User/Admin cùng lúc:

- dùng browser khác,
- hoặc incognito/private window,
- hoặc browser profile khác.

## 7. Speech, LLM và map providers

Biến chính:

```env
STT_ENABLED=true
TTS_ENABLED=true
STT_PROVIDER=zipformer
TTS_PROVIDER=openai

STT_ZIPFORMER_MODEL_DIR=tmp/stt/zipformer-30m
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
```

Để test không tốn chi phí speech và không cần model local:

```env
STT_PROVIDER=mock
TTS_PROVIDER=mock
```

Dialogue thật vẫn cần `OPENAI_API_KEY`. Location search thật cần `VIETMAP_API_KEY`.

Zipformer local cần các file model trong:

```text
tmp/stt/zipformer-30m/
  config.json
  encoder-epoch-20-avg-10.int8.onnx
  decoder-epoch-20-avg-10.int8.onnx
  joiner-epoch-20-avg-10.int8.onnx
```

Không commit model/audio/dataset vào Git.

## 8. Deploy Cloud Run

Repo có:

- `Dockerfile`
- `.dockerignore`
- `infra/*.tf`
- [deploy-gcp-cloud-run.md](deploy-gcp-cloud-run.md)

Checklist production:

- Build image từ root repo.
- Chạy `alembic upgrade head` với `DATABASE_URL` production trước khi traffic chạy vào revision mới.
- Set `PUBLIC_APP_URL` bằng URL Cloud Run/custom domain.
- Set `AUTH_COOKIE_SECURE=true` nếu dùng HTTPS.
- Set SMTP thật nếu muốn gửi verification email production.
- Lưu secret trong Secret Manager hoặc secret store của nền tảng deploy; không commit secret.

## 9. Test và quality gates

Chạy:

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check src tests
.\.venv\Scripts\python.exe -m compileall src tests migrations
```

Smoke test migration với Postgres local:

```powershell
$env:DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/vvoiceride"
.\.venv\Scripts\python.exe -m alembic upgrade head
```

Kỳ vọng:

```text
pytest: all tests pass
ruff: All checks passed
compileall: OK
alembic upgrade head: OK
```

## 10. Troubleshooting

`relation "users" does not exist`

- Chưa chạy migration. Chạy `python -m alembic upgrade head`.

Login admin fail sau khi đổi `ADMIN_USERS_JSON`

- Bootstrap không tự đổi password admin đã tồn tại. Dùng password được tạo lần đầu hoặc reset thủ công trong DB.

Không nhận email verify local

- Kiểm tra `docker compose ps`.
- Mở Mailpit `http://127.0.0.1:8025`.
- Kiểm tra `SMTP_HOST=localhost`, `SMTP_PORT=1025`, `SMTP_USE_TLS=false`.

Email verify trỏ về `127.0.0.1`

- Set `PUBLIC_APP_URL` thành domain deploy thật hoặc URL tunnel.
- Restart server sau khi đổi `.env`.

CSRF 403

- Gọi `/auth/csrf` sau login.
- Đảm bảo frontend gửi header `X-CSRF-Token`.
