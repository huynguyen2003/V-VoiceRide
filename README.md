# V-VoiceRide
V-VoiceRide là ứng dụng web mô phỏng quy trình đặt xe bằng giọng nói tiếng Việt. Sản phẩm hướng đến người lớn tuổi, người có thị lực kém và người gặp khó khăn khi thao tác trên các ứng dụng gọi xe truyền thống.

## Thành viên dự án: 
- Bùi Ngọc Khánh
- Trần Đức Đăng Khôi
- Nguyễn Quang Huy

## Tính năng chính

- Đăng ký, xác minh email, đăng nhập, đăng xuất bằng session cookie `HttpOnly`.
- RBAC 2 role: `user` dùng app đặt xe, `admin` dùng dashboard quản trị.
- Admin bootstrap từ `ADMIN_USERS_JSON`, hỗ trợ nhiều admin, idempotent.
- Admin dashboard quản lý user, booking status và audit log.
- Conversation/booking state lưu phía backend theo `(user_id, session_id)`.
- Client chỉ gửi `session_id` và input; không gửi `context` làm nguồn sự thật.
- Booking chỉ persist sau bước xác nhận rõ ràng trong state machine.
- STT/TTS hỗ trợ Zipformer local, OpenAI, Piper local hoặc mock provider.
- Location search qua Vietmap.
- Có Dockerfile và Terraform mẫu để deploy Cloud Run.

## Stack

| Thành phần | Công nghệ |
| --- | --- |
| Backend/API | Python 3.11, FastAPI, Uvicorn |
| Database | PostgreSQL qua SQLAlchemy + Alembic |
| Production DB nhẹ | Supabase Postgres qua `DATABASE_URL` |
| Local DB | Docker Compose Postgres |
| Auth | Backend-managed email/password, Argon2, opaque sessions, CSRF |
| Frontend | HTML/CSS/JavaScript thuần |
| Tests/Lint | Pytest, Ruff |

## Setup nhanh local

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

- App/login: <http://127.0.0.1:8000>
- Swagger: <http://127.0.0.1:8000/docs>
- Mailpit dev inbox: <http://127.0.0.1:8025>

## Biến môi trường tối thiểu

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

DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/vvoiceride
PUBLIC_APP_URL=http://127.0.0.1:8000
AUTH_SESSION_TTL_HOURS=24
AUTH_COOKIE_SECURE=false
AUTH_CSRF_COOKIE_NAME=vvr_csrf
EMAIL_VERIFICATION_TTL_HOURS=24
RATE_LIMIT_WINDOW_SECONDS=900
RATE_LIMIT_MAX_ATTEMPTS=20
ADMIN_USERS_JSON=[{"email":"admin@example.com","display_name":"V-VoiceRide Admin","password":"change-this-admin-password"}]

SMTP_HOST=localhost
SMTP_PORT=1025
SMTP_USERNAME=
SMTP_PASSWORD=
SMTP_FROM_EMAIL=no-reply@v-voiceride.local
SMTP_USE_TLS=false
```

Để chạy UI/API mà không cần model speech local hoặc tránh chi phí speech:

```env
STT_PROVIDER=mock
TTS_PROVIDER=mock
```

## Migration và database production

- App không tự chạy migration khi startup.
- Trước khi chạy version mới, bắt buộc chạy:

```powershell
python -m alembic upgrade head
```

Production có thể dùng Supabase Postgres:

- Dùng `DATABASE_URL` dạng SQLAlchemy, ví dụ `postgresql+psycopg://...`.
- Nếu môi trường deploy chỉ IPv4 và Supabase project không có IPv4 add-on, dùng Supabase session pooler.
- Không dùng Supabase Auth/REST/frontend SDK trong v1; FastAPI truy cập DB trực tiếp.
- Set `PUBLIC_APP_URL` thành domain thật để email verification link không trỏ về `127.0.0.1`.
- Set `AUTH_COOKIE_SECURE=true` khi chạy HTTPS production.

Hướng dẫn chi tiết để teammate setup `.env` và dùng chung Supabase nằm ở [docs/env-and-supabase-setup.md](docs/env-and-supabase-setup.md).

## Route chính

| Method | Endpoint | Quyền | Mục đích |
| --- | --- | --- | --- |
| `POST` | `/auth/register` | Public | Tạo user, gửi email verification |
| `GET` | `/auth/verify?token=...` | Public | Xác minh email rồi redirect về `/` |
| `POST` | `/auth/resend-verification` | Public | Gửi lại verification |
| `POST` | `/auth/login` | Public | Tạo session |
| `POST` | `/auth/logout` | Auth + CSRF | Revoke session |
| `GET` | `/auth/me` | Auth | User hiện tại |
| `GET` | `/auth/csrf` | Auth | Cấp CSRF token |
| `POST` | `/conversation/chat` | User + CSRF | Chat đặt xe |
| `POST` | `/conversation/voice` | User + CSRF | Voice đặt xe |
| `POST` | `/speech/transcribe` | User + CSRF | STT |
| `POST` | `/speech/synthesize` | User + CSRF | TTS |
| `GET` | `/admin/users` | Admin | List users |
| `PATCH` | `/admin/users/{id}/disabled` | Admin + CSRF | Khóa/mở user |
| `GET` | `/admin/bookings` | Admin | List bookings |
| `PATCH` | `/admin/bookings/{booking_id}/status` | Admin + CSRF | Đổi status booking |
| `GET` | `/admin/audit-logs` | Admin | Audit log |

## Deploy

Repo có Dockerfile và Terraform mẫu cho Cloud Run:

- Dockerfile chạy app trên port `7860`.
- Tài liệu Cloud Run: [docs/deploy-gcp-cloud-run.md](docs/deploy-gcp-cloud-run.md).
- Trước khi deploy app mới, chạy Alembic migration bằng cùng `DATABASE_URL` production.
- Không commit `.env`, DB dump, model local, raw audio hoặc secret.

## Quality gates

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check src tests
.\.venv\Scripts\python.exe -m compileall src tests migrations
```
