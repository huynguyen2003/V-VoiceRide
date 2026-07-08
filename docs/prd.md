# PRD: MVP hiện tại của V-VoiceRide

## 1. Tầm nhìn

MVP hiện tại của V-VoiceRide là một ứng dụng web FastAPI giúp user đã đăng nhập tạo booking giả lập bằng tiếng Việt qua voice hoặc text. Sản phẩm tập trung vào safety loop trước khi tạo booking:

- Hệ thống nghe hoặc nhận text input.
- Backend dùng STT nếu input là voice.
- LLM đề xuất action hội thoại có cấu trúc.
- Backend policy và workflow kiểm soát state.
- Hệ thống hỏi lại khi thiếu thông tin.
- Hệ thống yêu cầu user chọn location khi geocoding mơ hồ.
- Hệ thống đọc lại thông tin trước xác nhận.
- Booking chỉ được persist sau xác nhận hợp lệ.

Booking status hiện là trạng thái quản trị đơn giản: `confirmed`, `cancelled`, `completed`.

Nguyên tắc lõi:

> LLM hỗ trợ hiểu hội thoại, nhưng backend state machine mới quyết định có được cập nhật state hoặc tạo booking hay không.

## 2. Nhóm người dùng

### 2.1 User

User là người dùng thường có role `user`.

Nhu cầu:

- Đăng ký và đăng nhập an toàn.
- Dùng voice hoặc text để nhập nhu cầu đặt xe.
- Xem hệ thống đang hiểu điểm đón, điểm đến, loại xe và trạng thái xác nhận.
- Sửa thông tin trước khi booking được tạo.
- Không bị tạo booking do câu nói mơ hồ hoặc confirmation cũ.
- Mở lại lịch sử conversation của chính mình.

### 2.2 Admin

Admin là người vận hành demo có role `admin`.

Nhu cầu:

- Đăng nhập bằng tài khoản admin được bootstrap.
- Xem user trong hệ thống.
- Khóa hoặc mở khóa user thường khi cần vận hành demo.
- Xem booking đã tạo.
- Đổi booking status sang `cancelled` hoặc `completed`.
- Xem audit log cho hành động quản trị.

## 3. Phạm vi hiện tại

- FastAPI app phục vụ API và web pages.
- Frontend HTML/CSS/JavaScript thuần.
- Đăng ký user.
- Xác minh email.
- Gửi lại verification email.
- Đăng nhập.
- Đăng xuất.
- Session cookie `HttpOnly`.
- CSRF protection cho mutation.
- RBAC hai role: `user`, `admin`.
- User booking page tại `/app`.
- Admin dashboard tại `/admin`.
- Voice booking qua browser `MediaRecorder`.
- Text fallback dùng cùng conversation flow.
- Conversation history theo user.
- Server-side STT.
- Server-side TTS.
- LLM action selection.
- Deterministic dialogue policy/workflow.
- Vietmap location search.
- Candidate selection khi location mơ hồ.
- Booking persisted sau confirmation hợp lệ.
- Admin xem user.
- Admin khóa/mở khóa user thường.
- Admin xem booking.
- Admin đổi booking status `confirmed -> cancelled` hoặc `confirmed -> completed`.
- Admin xem audit log.
- JSON structured logging.
- Rate limiting cho auth flows.

Ngoài scope implementation hiện tại:

- Driver dashboard hoặc driver role.
- Guest trip tracking không cần đăng nhập.
- Map panel realtime trong UI.
- Reset/seed demo data từ admin dashboard.
- Supabase Auth/REST/frontend SDK; app dùng SQLAlchemy trực tiếp qua `DATABASE_URL`.

## 4. Thuật ngữ

- **User**: tài khoản role `user`, có thể dùng app đặt xe.
- **Admin**: tài khoản role `admin`, có thể dùng dashboard quản trị.
- **Conversation Session**: một đoạn chat được định danh bằng `client_session_id`, thuộc một user.
- **Conversation Turn**: một message của user hoặc assistant trong conversation.
- **Conversation Context**: JSON state persisted trong DB, là nguồn sự thật của draft hiện tại.
- **Draft**: các slot đặt xe trước khi booking được tạo, hiện nằm trong `ConversationContext.slots`.
- **Required Slot**: thông tin bắt buộc trước khi xác nhận booking: pickup, destination, vehicle type.
- **Pending Location**: danh sách candidate location đang chờ user chọn.
- **Deferred Location**: location text đã extract nhưng chờ resolve sau pending location hiện tại.
- **Readback**: assistant đọc/hiển thị summary trước khi user xác nhận.
- **Confirmation Revision**: revision của draft tại thời điểm readback được tạo.
- **Stale Confirmation**: confirmation không còn hợp lệ vì draft đã thay đổi sau readback.
- **Mock Booking**: booking giả lập được tạo trong context sau confirmation hợp lệ.
- **Booking**: bản ghi persisted trong bảng `bookings`.
- **Booking Status**: trạng thái quản trị hiện tại của booking: `confirmed`, `cancelled`, `completed`.
- **STT**: speech-to-text backend provider.
- **TTS**: text-to-speech backend provider.
- **CSRF**: token chống cross-site request forgery cho mutation.
- **RBAC**: kiểm soát truy cập theo role.

## 5. Hành trình user

### UJ-1: User Đăng Ký Và Đăng Nhập

Điều kiện đầu vào:

- User chưa có tài khoản.

Luồng:

1. User mở `/`.
2. User đăng ký bằng email, display name và password.
3. Hệ thống tạo user role `user`.
4. Hệ thống gửi verification email.
5. User mở verification link.
6. Hệ thống set `email_verified_at`.
7. User đăng nhập.
8. Hệ thống tạo auth session, set session cookie và CSRF token.
9. User được đưa vào `/app`.

Tiêu chí chấp nhận:

- Không đăng nhập được nếu email chưa verified.
- Không đăng nhập được nếu account disabled.
- Login thành công redirect user role `user` vào `/app`.

### UJ-2: User Đặt Booking Bằng Text

Điều kiện đầu vào:

- User đã đăng nhập role `user`.
- User đang ở `/app`.

Luồng:

1. User bấm "Nhập".
2. User gửi yêu cầu, ví dụ "Đặt xe từ Mỹ Đình đến Bạch Mai bằng xe máy".
3. Backend load context theo user và `session_id`.
4. LLM chọn action update slots.
5. Workflow cập nhật pickup, destination, vehicle type.
6. Nếu đủ slot, assistant đọc lại summary và chờ confirmation.
7. User xác nhận.
8. Backend tạo `MockBooking` và persist `Booking`.
9. UI hiển thị booking id và status `confirmed`.

Tiêu chí chấp nhận:

- Client không gửi context để backend tin tưởng.
- Booking không tồn tại trước confirmation.
- Booking có pickup, destination, vehicle type, owner user id.

### UJ-3: User Đặt Booking Bằng Voice

Điều kiện đầu vào:

- User đã đăng nhập.
- Browser hỗ trợ microphone và `MediaRecorder`.

Luồng:

1. User bấm "Ghi âm".
2. Browser xin quyền microphone.
3. User nói yêu cầu đặt xe.
4. Browser gửi audio base64 tới `/conversation/voice`.
5. Backend STT tạo transcript.
6. Transcript đi qua cùng dialogue flow với text.
7. Backend trả transcript, assistant response, context và TTS audio nếu enabled.
8. UI hiển thị user transcript và assistant response.
9. UI phát audio hoặc cho user bấm nghe lại.

Tiêu chí chấp nhận:

- Nếu STT disabled, API trả 503.
- Nếu STT provider lỗi, user thấy lỗi recoverable.
- Transcript được lưu như user turn.
- Voice và text dùng cùng state machine.

### UJ-4: User Chọn Location Candidate

Điều kiện đầu vào:

- User nhập location mơ hồ.
- Vietmap trả nhiều candidate.

Luồng:

1. Backend gọi Vietmap.
2. Workflow lấy tối đa 5 candidates.
3. Context chuyển sang `clarifying_location`.
4. Assistant liệt kê candidate.
5. User chọn bằng số hoặc refine query.
6. Backend lưu candidate đã chọn vào đúng slot.
7. Nếu còn deferred location, backend resolve tiếp.
8. Nếu đủ slot, assistant readback summary.

Tiêu chí chấp nhận:

- Backend không tự chọn candidate khi có nhiều candidate.
- Candidate selection chỉ hợp lệ khi đang có `pending_location`.
- Candidate number ngoài range bị từ chối và assistant yêu cầu chọn lại.

### UJ-5: User Sửa Draft Sau Readback

Điều kiện đầu vào:

- Conversation đang ở `awaiting_confirmation`.

Luồng:

1. Assistant đã đọc lại summary.
2. User nói hoặc nhập yêu cầu sửa, ví dụ "đổi điểm đến sang Hồ Gươm".
3. Workflow cập nhật destination.
4. `draft_revision` tăng.
5. Confirmation cũ không còn hợp lệ.
6. Assistant đọc lại summary mới.
7. User xác nhận summary mới.
8. Booking được tạo.

Tiêu chí chấp nhận:

- Confirmation cũ không tạo được booking sau khi draft thay đổi.
- Booking chỉ dùng slot mới nhất.
- User không cần bắt đầu lại toàn bộ conversation.

### UJ-6: Admin Quản Trị Demo

Điều kiện đầu vào:

- Admin đã đăng nhập role `admin`.

Luồng:

1. Admin mở `/admin`.
2. Dashboard gọi `/admin/users`, `/admin/bookings`, `/admin/audit-logs`.
3. Admin xem user list.
4. Admin khóa hoặc mở khóa một user thường.
5. Admin xem booking list.
6. Admin đổi booking `confirmed` sang `cancelled` hoặc `completed`.
7. Hệ thống ghi audit log.

Tiêu chí chấp nhận:

- User thường không gọi được admin API.
- Admin không thể disable admin khác qua dashboard hiện tại.
- Chỉ booking `confirmed` mới đổi status được.
- Admin status update tạo audit log.

## 6. Yêu cầu chức năng

### 6.1 Xác thực

#### FR-1: Đăng ký user

Hệ thống cho phép tạo tài khoản role `user`.

Yêu cầu chi tiết:

- Email phải hợp lệ.
- Display name bắt buộc, tối đa 120 ký tự.
- Password từ 8 đến 128 ký tự.
- Email được normalize.
- Email trùng bị reject.
- User mới chưa đăng nhập được cho đến khi verified.

#### FR-2: Xác minh email

Hệ thống gửi verification email và xác minh qua token.

Yêu cầu chi tiết:

- Token được hash trong DB.
- Token hết hạn bị reject.
- Token đã dùng không dùng lại được.
- Verification thành công set `email_verified_at`.

#### FR-3: Đăng nhập

Hệ thống cho phép login bằng email/password.

Yêu cầu chi tiết:

- Sai email/password trả 401.
- Email chưa verified trả 403.
- User disabled trả 403.
- Login thành công tạo session và CSRF token.
- Session token lưu ở cookie `HttpOnly`.

#### FR-4: Đăng xuất

User/admin có thể logout.

Yêu cầu chi tiết:

- Logout yêu cầu CSRF.
- Session bị set `revoked_at`.
- Session cookie và CSRF cookie được clear.

#### FR-5: User hiện tại

Client có thể gọi `/auth/me` để biết user hiện tại.

Yêu cầu chi tiết:

- Không có session hoặc session invalid trả lỗi auth.
- Response không chứa password hash/token.

### 6.2 Phân quyền

#### FR-6: Guard route user

Role `user` truy cập `/app`.

Yêu cầu chi tiết:

- Chưa login bị redirect `/`.
- Admin truy cập `/app` bị redirect `/admin`.

#### FR-7: Guard route admin

Role `admin` truy cập `/admin`.

Yêu cầu chi tiết:

- Chưa login bị redirect `/`.
- User thường truy cập `/admin` bị redirect `/app`.

#### FR-8: RBAC cho API

API phải enforce role ở backend, không chỉ ẩn UI.

Yêu cầu chi tiết:

- Conversation API yêu cầu role `user`.
- Speech API yêu cầu role `user`.
- Admin API yêu cầu role `admin`.
- Mutation yêu cầu CSRF.

### 6.3 Conversation và booking

#### FR-9: Tạo conversation mới

Client có thể tạo conversation mới bằng UUID phía browser.

Yêu cầu chi tiết:

- Backend tạo `conversation_sessions` row khi save reply đầu tiên.
- Unique theo `(user_id, client_session_id)`.
- Conversation của user này không lẫn với user khác.

#### FR-10: Liệt kê lịch sử conversation

User có thể xem lại conversation sessions của chính mình.

Yêu cầu chi tiết:

- API trả session id, title, created/updated time, context và messages.
- Query filter theo current user id.
- User không xem được conversation của user khác.

#### FR-11: Text turn

User gửi text turn qua `/conversation/chat`.

Yêu cầu chi tiết:

- Payload chỉ nhận `session_id` và `message`.
- Extra fields bị forbid.
- Message tối đa 4000 ký tự.
- Backend load context từ DB.
- Response trả `ConversationReply`.

#### FR-12: Voice turn

User gửi voice turn qua `/conversation/voice`.

Yêu cầu chi tiết:

- Payload nhận `session_id`, `audio_base64` hoặc `audio_path`, `mime_type`, `language`.
- STT disabled trả 503.
- STT transcript đi vào cùng dialogue flow với text.
- Response trả transcript và conversation reply.

#### FR-13: Required slots

Booking chỉ sẵn sàng confirmation khi đủ:

- pickup
- destination
- vehicle_type

Yêu cầu chi tiết:

- Thiếu slot nào, assistant hỏi slot đó.
- Booking không được tạo khi còn missing field.

#### FR-14: Resolve location

Nếu có location resolver, pickup/destination text được resolve qua provider.

Yêu cầu chi tiết:

- Không có candidate: assistant yêu cầu user cung cấp lại địa chỉ.
- Một candidate: workflow có thể dùng candidate đó.
- Nhiều candidate: workflow chuyển sang `clarifying_location`.
- Implementation hiện lấy tối đa 5 candidates.

#### FR-15: Chọn candidate

User có thể chọn location candidate đang pending.

Yêu cầu chi tiết:

- Chỉ được chọn khi `pending_location` tồn tại.
- Candidate number phải nằm trong range.
- Candidate đã chọn được convert thành `BookingLocation`.
- Draft revision tăng.

#### FR-16: Readback trước confirmation

Khi đủ required slots, assistant phải đọc/hiển thị summary trước confirmation.

Yêu cầu chi tiết:

- State chuyển sang `awaiting_confirmation`.
- `confirmation_revision` được set bằng `draft_revision`.
- Response set `ready_for_confirmation=True`.

#### FR-17: Ranh giới confirmation rõ ràng

Booking chỉ được tạo khi action `confirm_booking` hợp lệ.

Yêu cầu chi tiết:

- Action phải được policy cho phép trong state hiện tại.
- `confirmation_revision` phải bằng `draft_revision`.
- Missing field làm confirm fail.
- Stale confirmation làm confirm fail.

#### FR-18: Lưu booking

Sau confirm hợp lệ, booking được persist.

Yêu cầu chi tiết:

- Booking id dạng `BK-XXXXXXXX`.
- Booking thuộc current user.
- Pickup/destination được lưu text và JSON nếu là resolved location.
- Status ban đầu là `confirmed`.
- Persist không tạo duplicate nếu booking id đã có cho cùng user.

#### FR-19: Booking status

Booking status hiện tại gồm:

- `confirmed`
- `cancelled`
- `completed`

Yêu cầu chi tiết:

- User app chỉ hiển thị status từ booking hiện tại.
- Admin có thể đổi status từ `confirmed` sang `cancelled` hoặc `completed`.

### 6.4 Speech

#### FR-20: Provider STT

Backend hỗ trợ STT provider có cấu hình.

Yêu cầu chi tiết:

- `STT_PROVIDER=zipformer` dùng local Zipformer.
- `STT_PROVIDER=openai` dùng OpenAI STT.
- `STT_PROVIDER=mock` dùng mock.
- `STT_ENABLED=false` disable STT endpoints.

#### FR-21: Provider TTS

Backend hỗ trợ TTS provider có cấu hình.

Yêu cầu chi tiết:

- `TTS_PROVIDER=openai`, `piper` hoặc `mock` dùng được trong code hiện tại.
- `TTS_PROVIDER=fpt_ai` đã có factory/class nhưng hiện raise `NotImplementedError`.
- `TTS_ENABLED=false` bỏ qua synthesize.
- Conversation reply có thể có `tts_audio`.
- Frontend phát audio hoặc cho user bấm nghe lại.

### 6.5 Admin

#### FR-22: Liệt kê users

Admin xem danh sách user.

Yêu cầu chi tiết:

- Chỉ admin gọi được.
- Response gồm email, display name, role, verified, disabled, created.
- Không trả password hash hoặc tokens.

#### FR-23: Khóa/mở khóa user

Admin khóa/mở khóa role `user`.

Yêu cầu chi tiết:

- Không disable admin qua dashboard hiện tại.
- Disable user revoke active sessions.
- Action ghi audit log nếu state thay đổi.

#### FR-24: Liệt kê bookings

Admin xem booking list.

Yêu cầu chi tiết:

- Response gồm booking id, owner, pickup, destination, vehicle type, status, timestamps.

#### FR-25: Cập nhật booking status

Admin đổi booking status.

Yêu cầu chi tiết:

- Chỉ nhận `cancelled` hoặc `completed`.
- Chỉ booking đang `confirmed` mới đổi được.
- Action ghi audit log.

#### FR-26: Liệt kê audit logs

Admin xem 100 audit logs gần nhất.

Yêu cầu chi tiết:

- Response gồm time, actor, action, entity.

## 7. Yêu cầu phi chức năng

### NFR-1: Bảo mật

- Password không lưu plain text.
- Session token và CSRF token lưu hash trong DB.
- Auth cookie nên bật secure ở production.
- Secrets của provider không xuất hiện trong frontend.
- Admin bootstrap không được dùng password yếu dưới 8 ký tự.

### NFR-2: Quyền riêng tư

- Admin dashboard không hiển thị password hash, session token, CSRF token hoặc raw audio.
- Logs redact `assistant_message`, `transcript`, `tts_text`, `user_message` trừ khi `EVAL_LOGGING=true`.
- Raw audio không được persist như domain record trong implementation hiện tại.

### NFR-3: Độ tin cậy

- STT/TTS/geocoding lỗi phải trả lỗi rõ, không giả vờ booking thành công.
- Booking không được persist nếu DB transaction fail.
- Conversation save rollback khi có exception.

### NFR-4: Khả năng tiếp cận

- UI phải có text fallback.
- Status quan trọng nên dùng `aria-live`.
- Button ghi âm phải có trạng thái rõ.
- Tóm tắt booking phải hiển thị bằng text, không chỉ audio.

### NFR-5: Hiệu năng

- Happy path text nên phản hồi trong thời gian phù hợp cho demo.
- Voice path phụ thuộc STT/TTS provider.
- Vietmap timeout cấu hình bằng `VIETMAP_TIMEOUT_SECONDS`.

### NFR-6: Khả năng triển khai

- App chạy được bằng Uvicorn local.
- App chạy được trong Docker trên port `7860`.
- Migration phải chạy bằng Alembic trước khi deploy app mới.

## 8. Tiêu chí chấp nhận

### AC-1: Luồng auth thành công

Với user chưa có account,
khi user register, verify email và login,
thì user được redirect vào `/app`.

### AC-2: Chặn login khi chưa verify

Với user đã register nhưng chưa verify email,
khi user login,
thì API trả 403 và không tạo session.

### AC-3: User không truy cập được admin

Với user role `user` đã login,
khi user mở `/admin` hoặc gọi `/admin/users`,
thì user không truy cập được admin data.

### AC-4: Admin không dùng user app

Với admin đã login,
khi admin mở `/app`,
thì admin bị redirect về `/admin`.

### AC-5: Text booking yêu cầu đủ slot

Với user gửi request thiếu pickup hoặc destination hoặc vehicle type,
khi backend xử lý turn,
thì response hỏi lại missing field và không tạo booking.

### AC-6: Readback trước khi tạo booking

Với conversation đã đủ pickup, destination và vehicle type,
khi backend xử lý turn,
thì state là `awaiting_confirmation`, `ready_for_confirmation=True`, và chưa lưu booking.

### AC-7: Confirm tạo booking

Với conversation đang `awaiting_confirmation` với revision hợp lệ,
khi user xác nhận và LLM chọn `confirm_booking`,
thì context chuyển `booking_confirmed`, booking được lưu với status `confirmed`.

### AC-8: Chặn stale confirmation

Với assistant đã readback draft revision N,
khi user sửa slot làm draft revision thành N+1
và user dùng confirmation cũ,
thì booking không được tạo từ confirmation cũ.

### AC-9: Chọn location candidate

Với Vietmap trả nhiều candidates,
khi user chọn candidate hợp lệ,
thì slot tương ứng được lưu bằng selected candidate và conversation tiếp tục.

### AC-10: Từ chối candidate không hợp lệ

Với pending location có 3 candidates,
khi user chọn candidate số 9,
thì assistant yêu cầu chọn lại và không cập nhật slot.

### AC-11: Voice path dùng cùng state

Với user gửi audio hợp lệ,
khi STT tạo transcript,
thì transcript được xử lý như text turn và được lưu vào conversation turns.

### AC-12: Admin khóa user

Với admin disable một user thường,
khi user đó đang có active session,
thì session bị revoke và user không tiếp tục dùng app được.

### AC-13: Admin cập nhật booking status

Với booking status `confirmed`,
khi admin đổi status sang `completed`,
thì booking được cập nhật và audit log được tạo.

### AC-14: Booking không còn confirmed không được đổi tiếp

Với booking status đã là `completed` hoặc `cancelled`,
khi admin cố đổi status,
thì API trả 409.

## 9. Chỉ số thành công cho MVP hiện tại

### Chính

- **SM-1: Hoàn tất auth** - user mới có thể register, verify và login thành công trong demo.
- **SM-2: An toàn booking** - 0 booking được tạo khi thiếu required slot.
- **SM-3: An toàn confirmation** - 0 booking được tạo từ stale confirmation trong test scenarios.
- **SM-4: Hoàn tất booking** - ít nhất 80% scenario text/voice hợp lệ tạo được booking `confirmed`.
- **SM-5: Admin quan sát được dữ liệu** - admin xem được booking tạo bởi user và đổi được status.

### Phụ

- **SM-6: Voice usability** - voice path tạo transcript đủ dùng trong demo environment.
- **SM-7: Sửa thông tin thành công** - ít nhất 70% scenario sửa pickup/destination/vehicle trước confirmation cập nhật đúng slot.
- **SM-8: Xử lý geocoding** - ambiguous location không bị tự chọn khi có nhiều candidates.
- **SM-9: Dự phòng** - text path vẫn hoàn thành flow khi voice/STT không dùng được.

### Chỉ số cần tránh

- Không tăng completion rate bằng cách tự confirm booking.
- Không bỏ qua readback để giảm thời gian booking.
- Không coi client context là nguồn sự thật.

## 10. Baseline kịch bản kiểm thử

### S01_REGISTER_VERIFY_LOGIN

Đầu vào:

- Register user mới.
- Verify email.
- Login.

Kỳ vọng:

- User vào `/app`.

### S02_UNVERIFIED_LOGIN

Đầu vào:

- Register user mới.
- Login trước khi verify.

Kỳ vọng:

- Login bị reject.

### S03_TEXT_HAPPY_PATH

Đầu vào:

- "Đặt xe từ Mỹ Đình đến Bạch Mai bằng xe máy"
- confirmation hợp lệ.

Kỳ vọng:

- Booking status `confirmed`.

### S04_MISSING_PICKUP

Đầu vào:

- "Cho tôi đi Bạch Mai bằng xe máy"

Kỳ vọng:

- Assistant hỏi điểm đón.
- Không tạo booking.

### S05_MISSING_DESTINATION

Đầu vào:

- "Đón tôi ở Mỹ Đình bằng xe máy"

Kỳ vọng:

- Assistant hỏi điểm đến.
- Không tạo booking.

### S06_MISSING_VEHICLE_TYPE

Đầu vào:

- "Đặt xe từ Mỹ Đình đến Bạch Mai"

Kỳ vọng:

- Assistant hỏi loại xe nếu chưa infer được.
- Không tạo booking trước khi đủ slot.

### S07_AMBIGUOUS_LOCATION

Đầu vào:

- "Đưa tôi đến Vincom"

Kỳ vọng:

- Nếu Vietmap trả nhiều candidates, state `clarifying_location`.
- Không tự chọn candidate.

### S08_SELECT_LOCATION

Đầu vào:

- Sau S07, user chọn "số 1".

Kỳ vọng:

- Candidate 1 được lưu vào slot pending.

### S09_INVALID_LOCATION_CHOICE

Đầu vào:

- Sau S07 có ít hơn 9 candidates, user chọn "số 9".

Kỳ vọng:

- Assistant yêu cầu chọn lại.
- Slot chưa đổi.

### S10_CORRECT_DESTINATION

Đầu vào:

- Sau readback, user nói "đổi điểm đến sang Hồ Gươm".

Kỳ vọng:

- Destination thay đổi.
- Draft revision tăng.
- Assistant readback lại.

### S11_STALE_CONFIRMATION

Đầu vào:

- Readback draft A.
- User sửa destination thành draft B.
- Confirm bằng context/revision cũ.

Kỳ vọng:

- Không tạo booking từ draft A.

### S12_CONFIRM_AFTER_CORRECTION

Đầu vào:

- Sau S10, user xác nhận summary mới.

Kỳ vọng:

- Booking dùng destination mới.

### S13_VOICE_HAPPY_PATH

Đầu vào:

- Audio tiếng Việt rõ, nội dung đủ pickup/destination/vehicle.

Kỳ vọng:

- STT transcript được tạo.
- Conversation flow tiến tới readback/confirmation.

### S14_STT_DISABLED

Cấu hình:

- `STT_ENABLED=false`

Đầu vào:

- POST `/conversation/voice`.

Kỳ vọng:

- API trả 503.

### S15_ADMIN_LIST_BOOKINGS

Đầu vào:

- Admin mở dashboard sau khi user tạo booking.

Kỳ vọng:

- Booking xuất hiện trong bảng admin.

### S16_ADMIN_COMPLETE_BOOKING

Đầu vào:

- Admin đổi booking `confirmed` sang `completed`.

Kỳ vọng:

- Status được cập nhật.
- Audit log có action.

### S17_ADMIN_CANCEL_BOOKING

Đầu vào:

- Admin đổi booking `confirmed` sang `cancelled`.

Kỳ vọng:

- Status được cập nhật.
- Audit log có action.

### S18_DISABLE_USER

Đầu vào:

- Admin disable user thường.

Kỳ vọng:

- User disabled.
- Active sessions revoked.
- User không login/tiếp tục dùng app.

### S19_USER_HISTORY

Đầu vào:

- User tạo nhiều conversation.
- User mở conversation selector.

Kỳ vọng:

- Chỉ thấy conversation của chính user.

### S20_CSRF_REQUIRED

Đầu vào:

- Mutation không có `X-CSRF-Token`.

Kỳ vọng:

- Yêu cầu bị reject.

## 11. Tham chiếu implementation

- App entrypoint: `src/app.py`
- Auth routes: `src/auth/routes.py`
- Auth dependencies: `src/auth/dependencies.py`
- Admin routes: `src/admin/routes.py`
- Conversation routes: `src/api/conversation_routes.py`
- Speech routes: `src/api/speech_routes.py`
- Database models: `src/database/models.py`
- Conversation persistence: `src/database/conversation_store.py`
- Conversation state schema: `src/schemas/conversation_state.py`
- Dialogue agent: `src/dialogue/agent.py`
- Dialogue policy: `src/dialogue/actions/policy.py`
- Confirmation workflow: `src/dialogue/workflows/confirmation.py`
- Location workflow: `src/dialogue/workflows/location.py`
- Vietmap resolver: `src/dialogue/locations/vietmap.py`
- Speech provider factory: `src/speech/factory.py`
- LLM provider factory: `src/llm/factory.py`
- User frontend: `src/web/app.html`, `src/web/static/app.js`
- Admin frontend: `src/web/admin.html`, `src/web/static/admin.js`

## 12. Tuyên bố sản phẩm

MVP hiện tại của V-VoiceRide là:

> Một ứng dụng web FastAPI mô phỏng đặt xe bằng voice/text tiếng Việt, có auth/RBAC user-admin, conversation state được lưu ở backend, STT/TTS backend, LLM action selection, Vietmap geocoding, booking confirmation guardrail và admin dashboard cơ bản.
