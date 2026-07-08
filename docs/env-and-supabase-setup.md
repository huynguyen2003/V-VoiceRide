# Hướng dẫn setup `.env` và Supabase cho V-VoiceRide

Tài liệu này dành cho developer mới clone project hoặc teammate muốn chạy app với cùng database chung.

## 1. Tạo file `.env`

Sau khi clone repo và cài dependencies, copy file mẫu:

```powershell
Copy-Item .env.example .env
```

File `.env` là file cấu hình local của từng máy. Không commit `.env` lên Git.

## 2. Chạy chung một database Supabase

Nếu cả team muốn dùng chung user, admin, booking và conversation, tất cả máy phải dùng cùng một `DATABASE_URL`.

Ví dụ Supabase session pooler:

```env
DATABASE_URL=postgresql+psycopg://postgres.<project-ref>:<url-encoded-password>@aws-1-ap-northeast-1.pooler.supabase.com:5432/postgres
```

Quy tắc:

- Phải dùng prefix `postgresql+psycopg://`.
- Port phải là số, thường là `5432`; không để placeholder như `PORT`.
- Nếu password có ký tự đặc biệt như `@`, `#`, `%`, `/`, `:` thì phải URL-encode password.
- Nếu hai máy dùng cùng `DATABASE_URL`, dữ liệu user/session/conversation/booking là chung.
- Nếu hai máy dùng DB khác nhau, mỗi DB sẽ có user/admin/booking riêng.

## 3. Các biến env tối thiểu cần điền

```env
DATABASE_URL=postgresql+psycopg://...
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

DIALOGUE_PROVIDER=agent
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...
OPENAI_DIALOGUE_MODEL=gpt-4o-mini

STT_ENABLED=true
TTS_ENABLED=true
STT_PROVIDER=openai
TTS_PROVIDER=openai
OPENAI_STT_MODEL=gpt-4o-mini-transcribe
OPENAI_TTS_MODEL=gpt-4o-mini-tts
OPENAI_TTS_VOICE=alloy

MAP_PROVIDER=vietmap
VIETMAP_API_KEY=
VIETMAP_SEARCH_URL=https://maps.vietmap.vn/api/search/v4
VIETMAP_DISPLAY_TYPE=5
VIETMAP_FOCUS=21.028511,105.804817
VIETMAP_TIMEOUT_SECONDS=5
```

Teammate có thể nhận file `.env` riêng qua kênh private rồi dán vào project. Không gửi `.env` qua GitHub.

## 4. Admin account

Admin không đăng ký qua giao diện public. Admin được seed từ biến:

```env
ADMIN_USERS_JSON=[{"email":"admin@example.com","display_name":"V-VoiceRide Admin","password":"change-this-admin-password"}]
```

Hành vi seed:

- Nếu email chưa tồn tại trong DB: tạo admin mới và đánh dấu email đã verify.
- Nếu email đã là admin: bỏ qua, không tạo trùng, không tự đổi password.
- Nếu email đã là user thường: app startup fail để tránh âm thầm nâng quyền.

Vì vậy nếu cả team dùng cùng DB và cùng `ADMIN_USERS_JSON`, app không tạo nhiều admin trùng nhau.

Nếu muốn đổi password admin đã tồn tại, đổi `ADMIN_USERS_JSON` là chưa đủ. Cần reset thủ công trong DB hoặc tạo flow reset password riêng sau này.

## 5. Email verification

Local dev có hai cách:

### Cách A: Mailpit local

Chạy:

```powershell
docker compose up -d mailpit
```

`.env`:

```env
SMTP_HOST=localhost
SMTP_PORT=1025
SMTP_USERNAME=
SMTP_PASSWORD=
SMTP_FROM_EMAIL=no-reply@v-voiceride.local
SMTP_USE_TLS=false
PUBLIC_APP_URL=http://127.0.0.1:8000
```

Mở inbox:

```text
http://127.0.0.1:8025
```

### Cách B: SMTP thật

Dùng SMTP provider thật, ví dụ Gmail app password hoặc dịch vụ email khác:

```env
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USERNAME=your-smtp-username
SMTP_PASSWORD=your-smtp-password
SMTP_FROM_EMAIL=no-reply@your-domain.com
SMTP_USE_TLS=true
```

Nếu app chưa deploy và người nhận email ở máy khác không truy cập được `127.0.0.1`, cần dùng tunnel như ngrok/Cloudflare Tunnel và set:

```env
PUBLIC_APP_URL=https://<public-tunnel-domain>
```

Khi deploy thật, set:

```env
PUBLIC_APP_URL=https://<production-domain>
AUTH_COOKIE_SECURE=true
```

## 6. Chạy migration

Sau khi `.env` đã có `DATABASE_URL`, chạy:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
```

Lệnh này tạo hoặc cập nhật các bảng production:

- `users`
- `auth_sessions`
- `email_verification_tokens`
- `conversation_sessions`
- `conversation_turns`
- `bookings`
- `audit_logs`
- `rate_limit_events`

Nếu gặp lỗi:

```text
invalid literal for int() with base 10: 'PORT'
```

nghĩa là `DATABASE_URL` đang còn placeholder `PORT`. Sửa thành port số thật, ví dụ `5432`.

Nếu `.env` đã đúng nhưng vẫn lỗi, kiểm tra biến môi trường PowerShell đang override `.env`:

```powershell
Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe -m alembic upgrade head
```

## 7. Chạy app

```powershell
.\.venv\Scripts\python.exe -m uvicorn app:app --app-dir src --reload --host 127.0.0.1 --port 8000
```

Mở:

```text
http://127.0.0.1:8000
```

Route chính:

- `/`: login/register/resend verification.
- `/app`: app đặt xe cho role `user`.
- `/admin`: dashboard cho role `admin`.

## 8. Lưu ý khi nhiều người cùng dùng DB

- Mỗi người vẫn login riêng trên máy mình vì cookie/session nằm trong browser local.
- User do một người đăng ký sẽ nằm trong DB chung và admin của người khác có thể thấy.
- Conversation context được tách theo `(user_id, session_id)`, nên hai user không đọc chung context dù trùng `session_id`.
- Booking sau xác nhận sẽ nằm trong DB chung.
- Không chạy test tự động vào DB production chung nếu test có tạo/xóa dữ liệu.
- Không paste secret thật vào README, docs, issue, commit message hoặc pull request.
