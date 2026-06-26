# V-VoiceRide

V-VoiceRide là web app mô phỏng quy trình đặt xe bằng giọng nói tiếng Việt. Backend giữ state machine an toàn cho booking, lưu hội thoại/booking trong database, và phân quyền rõ giữa User/Admin.

## Tính năng hiện có

- Đăng ký, xác minh email, đăng nhập, đăng xuất bằng session cookie `HttpOnly`.
- RBAC 2 role: `user` dùng app đặt xe, `admin` dùng dashboard quản trị.
- Admin bootstrap từ `ADMIN_USERS_JSON`, hỗ trợ nhiều admin và idempotent.
- Admin dashboard quản lý user, booking status và audit log.
- Conversation/booking state lưu phía backend theo `(user_id, session_id)`.
- Client chỉ gửi `session_id` và input; không được gửi `context` làm nguồn sự thật.
- Booking chỉ persist sau bước xác nhận rõ ràng.
- STT/TTS hỗ trợ Zipformer local, OpenAI, Piper local hoặc mock provider.
- Location search qua Vietmap.

## Stack

| Thành phần | Công nghệ |
| --- | --- |
| Backend/API | Python 3.11, FastAPI, Uvicorn |
| Database | PostgreSQL qua SQLAlchemy + Alembic |
| Production DB nhẹ | Supabase Postgres qua `DATABASE_URL` |
| Local DB | Docker Compose Postgres |
| Auth | Backend-managed email/password, Argon2, opaque sessions, CSRF |
| Frontend | HTML/CSS/JavaScript thuần |
| Tests | Pytest |
| Lint | Ruff |

## Setup nhanh

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
Copy-Item .env.example .env
docker compose up -d postgres mailpit
python -m alembic upgrade head
```

Chạy app:

```powershell
python -m uvicorn app:app --app-dir src --reload --host 127.0.0.1 --port 8000
```

Mở:

- App: <http://127.0.0.1:8000>
- Swagger: <http://127.0.0.1:8000/docs>
- Mailpit dev inbox: <http://127.0.0.1:8025>

## Biến môi trường chính

```env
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

Production trên Supabase:

- Dùng `DATABASE_URL` dạng Postgres cho project Supabase.
- Với long-running container/VM, ưu tiên direct connection nếu môi trường hỗ trợ network tương ứng.
- Nếu host chỉ hỗ trợ IPv4 và Supabase project không có IPv4 add-on, dùng Supabase pooler/session pooler.
- Không dùng Supabase Auth/REST/frontend SDK trong v1; FastAPI truy cập DB trực tiếp bằng SQLAlchemy.
- Luôn chạy `alembic upgrade head` trước khi start version app mới.
- Set `PUBLIC_APP_URL` thành domain public thật để email verification link không trỏ về `127.0.0.1`.

## Route chính

| Method | Endpoint | Quyền | Mục đích |
| --- | --- | --- | --- |
| `POST` | `/auth/register` | Public | Tạo user, gửi email verification |
| `GET` | `/auth/verify?token=...` | Public | Xác minh email rồi redirect về `/` với thông báo |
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

HTML:

- `/`: login/register/resend verification.
- `/app`: app đặt xe, chỉ role `user`.
- `/admin`: dashboard, chỉ role `admin`.

## Test và quality gates

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check src tests
.\.venv\Scripts\python.exe -m compileall src tests migrations
```

Alembic smoke:

```powershell
$env:DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/vvoiceride"
.\.venv\Scripts\python.exe -m alembic upgrade head
```

## Lưu ý bảo mật

- Không commit `.env`, database local, model/audio/log raw hoặc secret thật.
- Public registration luôn tạo role `user`.
- Admin chỉ seed từ `ADMIN_USERS_JSON`; không có public admin signup.
- Password hash bằng Argon2; API/admin không expose hash/token/raw context/audio.
- Cookie session dùng `HttpOnly`, `SameSite=Strict`; production HTTPS cần `AUTH_COOKIE_SECURE=true`.
- Client phải gửi `X-CSRF-Token` cho POST/PATCH protected.

## Tài liệu

- [Developer guide](docs/developer-guide.md)
- [Product requirements](docs/prd.md)
- [Architecture](docs/architecture.md)
- [Wireframe](docs/wireframe.md)

## License

MIT
