# V-VoiceRide

V-VoiceRide là ứng dụng web FastAPI mô phỏng quy trình đặt xe bằng giọng nói hoặc văn bản tiếng Việt. Ứng dụng tập trung vào luồng đặt xe an toàn: backend giữ trạng thái hội thoại, đọc lại thông tin trước khi xác nhận, và chỉ lưu booking sau khi user xác nhận rõ ràng.

## Thành viên dự án

- Bùi Ngọc Khánh
- Trần Đức Đăng Khôi
- Nguyễn Quang Huy

## MVP hiện tại

- Auth bằng email/password với email verification, session cookie `HttpOnly`, CSRF token và RBAC 2 role: `user`, `admin`.
- Trang `/app` cho user đặt booking mô phỏng bằng voice/text, xem tóm tắt chuyến đi và mở lại lịch sử conversation của chính mình.
- Trạng thái conversation được lưu ở backend theo `(user_id, client_session_id)`; client chỉ gửi `session_id` và input mới.
- Dialogue layer dùng OpenAI JSON action selection, sau đó backend policy/workflow deterministic mới cập nhật trạng thái hoặc tạo booking.
- Booking chỉ được lưu sau readback và confirmation hợp lệ; stale confirmation bị chặn bằng `draft_revision` / `confirmation_revision`.
- Location search qua Vietmap, hỗ trợ danh sách tối đa 5 candidates khi địa điểm mơ hồ.
- STT provider: `zipformer`, `openai`, `mock`; TTS provider đang dùng được: `openai`, `piper`, `mock` (`fpt_ai` hiện là stub chưa triển khai).
- Trang `/admin` cho admin xem user, khóa/mở khóa user thường, xem booking, đổi booking `confirmed -> cancelled/completed` và xem audit log.
- Có Dockerfile, Docker Compose cho local Postgres/Mailpit, Alembic migrations và Terraform mẫu cho Cloud Run.

## Công nghệ

| Thành phần | Công nghệ |
| --- | --- |
| Backend/API | Python 3.11, FastAPI, Uvicorn |
| Database | PostgreSQL qua SQLAlchemy 2 + Alembic |
| Auth | Email/password, Argon2, opaque sessions, CSRF, RBAC |
| Frontend | HTML/CSS/JavaScript thuần |
| Speech | Zipformer/OpenAI STT, OpenAI/Piper TTS, mock provider |
| LLM | OpenAI structured JSON provider |
| Location | Vietmap search API |
| Local services | Docker Compose Postgres + Mailpit |
| Tests/Lint | Pytest, Ruff |

## Thiết lập nhanh local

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

Sau khi copy `.env.example`, tối thiểu cần cấu hình:

- `DATABASE_URL`, mặc định khớp `docker-compose.yml`.
- `OPENAI_API_KEY` cho dialogue LLM và OpenAI speech nếu dùng.
- `VIETMAP_API_KEY` nếu `MAP_PROVIDER=vietmap`.
- `ADMIN_USERS_JSON` để khởi tạo admin khi app startup.
- SMTP (`SMTP_HOST=localhost`, `SMTP_PORT=1025`, `SMTP_USE_TLS=false`) để nhận email verification qua Mailpit khi chạy local.

Để chạy UI/API mà không cần model speech local hoặc tránh chi phí speech:

```env
STT_PROVIDER=mock
TTS_PROVIDER=mock
```

Lưu ý: mock STT/TTS chỉ thay speech provider; dialogue hiện vẫn dùng `LLM_PROVIDER=openai` nếu giữ cấu hình mặc định.

## Cơ sở dữ liệu và migration

- App không tự chạy migration khi startup.
- Trước khi chạy version mới hoặc deploy, chạy:

```powershell
python -m alembic upgrade head
```

Khởi tạo admin chạy trong FastAPI lifespan từ `ADMIN_USERS_JSON`. Nếu email admin đã tồn tại với role `admin`, bước này được bỏ qua; nếu email đó thuộc user thường, app sẽ báo lỗi để tránh ghi đè role.

Production có thể dùng PostgreSQL bất kỳ tương thích SQLAlchemy, ví dụ Supabase Postgres qua `DATABASE_URL`. Khi chạy HTTPS production, set `PUBLIC_APP_URL` thành domain thật và `AUTH_COOKIE_SECURE=true`.

## Các route chính

| Phương thức | Endpoint | Quyền | Mục đích |
| --- | --- | --- | --- |
| `GET` | `/` | Public/nhận biết auth | Trang auth hoặc redirect theo role |
| `GET` | `/app` | Trang user | Trang user đặt xe |
| `GET` | `/admin` | Trang admin | Trang admin dashboard |
| `POST` | `/auth/register` | Public | Tạo user và gửi email verification |
| `GET` | `/auth/verify?token=...` | Public | Xác minh email rồi redirect về `/` |
| `POST` | `/auth/resend-verification` | Public | Gửi lại verification email |
| `POST` | `/auth/login` | Public | Tạo session và CSRF token |
| `POST` | `/auth/logout` | Auth + CSRF | Revoke session |
| `GET` | `/auth/me` | Auth | User hiện tại |
| `GET` | `/auth/csrf` | Auth | Rotate CSRF token |
| `GET` | `/conversation/sessions` | User | Liệt kê conversation của current user |
| `POST` | `/conversation/chat` | User + CSRF | Xử lý một text turn |
| `POST` | `/conversation/voice` | User + CSRF | STT rồi xử lý cùng dialogue flow |
| `POST` | `/speech/transcribe` | User + CSRF | STT utility endpoint |
| `POST` | `/speech/synthesize` | User + CSRF | TTS utility endpoint |
| `GET` | `/admin/users` | Admin | Liệt kê users |
| `PATCH` | `/admin/users/{user_id}/disabled` | Admin + CSRF | Khóa/mở khóa user thường |
| `GET` | `/admin/bookings` | Admin | Liệt kê bookings |
| `PATCH` | `/admin/bookings/{booking_id}/status` | Admin + CSRF | Đổi status booking |
| `GET` | `/admin/audit-logs` | Admin | Liệt kê 100 audit logs gần nhất |

## Triển khai

Repo có Dockerfile và Terraform mẫu cho Cloud Run:

- Dockerfile chạy Uvicorn trên port `7860`.
- Dockerfile mặc định dùng `STT_PROVIDER=zipformer`, `TTS_PROVIDER=piper` và copy local model folders trong `tmp/stt/zipformer-30m` và `tmp/tts`.
- Terraform trong `infra/` tạo Artifact Registry, Cloud Run service, service account và Secret Manager secrets cho `DATABASE_URL`, `OPENAI_API_KEY`, `VIETMAP_API_KEY`.
- Trước khi deploy app mới, chạy Alembic migration bằng cùng `DATABASE_URL` production.
- Không commit `.env`, DB dump, model local, raw audio hoặc secret.

## Kiểm tra chất lượng

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check src tests
.\.venv\Scripts\python.exe -m compileall src tests migrations
```
