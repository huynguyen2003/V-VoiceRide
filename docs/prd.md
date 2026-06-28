# PRD: V-VoiceRide Current MVP

## 1. Vision

V-VoiceRide Current MVP là một web app FastAPI giúp user đã đăng nhập tạo booking giả lập bằng tiếng Việt qua voice hoặc text. Sản phẩm tập trung vào safety loop trước khi tạo booking:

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

## 2. Personas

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

## 3. Current Scope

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

## 4. Glossary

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
- **Booking Status**: status quản trị hiện tại của booking: `confirmed`, `cancelled`, `completed`.
- **STT**: speech-to-text backend provider.
- **TTS**: text-to-speech backend provider.
- **CSRF**: token chống cross-site request forgery cho mutation.
- **RBAC**: kiểm soát truy cập theo role.

## 5. User Journeys

### UJ-1: User Đăng Ký Và Đăng Nhập

Entry:

- User chưa có tài khoản.

Flow:

1. User mở `/`.
2. User đăng ký bằng email, display name và password.
3. Hệ thống tạo user role `user`.
4. Hệ thống gửi verification email.
5. User mở verification link.
6. Hệ thống set `email_verified_at`.
7. User đăng nhập.
8. Hệ thống tạo auth session, set session cookie và CSRF token.
9. User được đưa vào `/app`.

Acceptance:

- Không đăng nhập được nếu email chưa verified.
- Không đăng nhập được nếu account disabled.
- Login thành công redirect user role `user` vào `/app`.

### UJ-2: User Đặt Booking Bằng Text

Entry:

- User đã đăng nhập role `user`.
- User đang ở `/app`.

Flow:

1. User bấm "Nhập".
2. User gửi yêu cầu, ví dụ "Đặt xe từ Mỹ Đình đến Bạch Mai bằng xe máy".
3. Backend load context theo user và `session_id`.
4. LLM chọn action update slots.
5. Workflow cập nhật pickup, destination, vehicle type.
6. Nếu đủ slot, assistant đọc lại summary và chờ confirmation.
7. User xác nhận.
8. Backend tạo `MockBooking` và persist `Booking`.
9. UI hiển thị booking id và status `confirmed`.

Acceptance:

- Client không gửi context để backend tin tưởng.
- Booking không tồn tại trước confirmation.
- Booking có pickup, destination, vehicle type, owner user id.

### UJ-3: User Đặt Booking Bằng Voice

Entry:

- User đã đăng nhập.
- Browser hỗ trợ microphone và `MediaRecorder`.

Flow:

1. User bấm "Ghi âm".
2. Browser xin quyền microphone.
3. User nói yêu cầu đặt xe.
4. Browser gửi audio base64 tới `/conversation/voice`.
5. Backend STT tạo transcript.
6. Transcript đi qua cùng dialogue flow với text.
7. Backend trả transcript, assistant response, context và TTS audio nếu enabled.
8. UI hiển thị user transcript và assistant response.
9. UI phát audio hoặc cho user bấm nghe lại.

Acceptance:

- Nếu STT disabled, API trả 503.
- Nếu STT provider lỗi, user thấy lỗi recoverable.
- Transcript được lưu như user turn.
- Voice và text dùng cùng state machine.

### UJ-4: User Chọn Location Candidate

Entry:

- User nhập location mơ hồ.
- Vietmap trả nhiều candidate.

Flow:

1. Backend gọi Vietmap.
2. Workflow lấy tối đa 5 candidates.
3. Context chuyển sang `clarifying_location`.
4. Assistant liệt kê candidate.
5. User chọn bằng số hoặc refine query.
6. Backend lưu candidate đã chọn vào đúng slot.
7. Nếu còn deferred location, backend resolve tiếp.
8. Nếu đủ slot, assistant readback summary.

Acceptance:

- Backend không tự chọn candidate khi có nhiều candidate.
- Candidate selection chỉ hợp lệ khi đang có `pending_location`.
- Candidate number ngoài range bị từ chối và assistant yêu cầu chọn lại.

### UJ-5: User Sửa Draft Sau Readback

Entry:

- Conversation đang ở `awaiting_confirmation`.

Flow:

1. Assistant đã đọc lại summary.
2. User nói hoặc nhập yêu cầu sửa, ví dụ "đổi điểm đến sang Hồ Gươm".
3. Workflow cập nhật destination.
4. `draft_revision` tăng.
5. Confirmation cũ không còn hợp lệ.
6. Assistant đọc lại summary mới.
7. User xác nhận summary mới.
8. Booking được tạo.

Acceptance:

- Confirmation cũ không tạo được booking sau khi draft thay đổi.
- Booking chỉ dùng slot mới nhất.
- User không cần bắt đầu lại toàn bộ conversation.

### UJ-6: Admin Quản Trị Demo

Entry:

- Admin đã đăng nhập role `admin`.

Flow:

1. Admin mở `/admin`.
2. Dashboard gọi `/admin/users`, `/admin/bookings`, `/admin/audit-logs`.
3. Admin xem user list.
4. Admin khóa hoặc mở khóa một user thường.
5. Admin xem booking list.
6. Admin đổi booking `confirmed` sang `cancelled` hoặc `completed`.
7. Hệ thống ghi audit log.

Acceptance:

- User thường không gọi được admin API.
- Admin không thể disable admin khác qua dashboard hiện tại.
- Chỉ booking `confirmed` mới đổi status được.
- Admin status update tạo audit log.

## 6. Functional Requirements

### 6.1 Authentication

#### FR-1: Register User

Hệ thống cho phép tạo tài khoản role `user`.

Consequences:

- Email phải hợp lệ.
- Display name bắt buộc, tối đa 120 ký tự.
- Password từ 8 đến 128 ký tự.
- Email được normalize.
- Email trùng bị reject.
- User mới chưa đăng nhập được cho đến khi verified.

#### FR-2: Email Verification

Hệ thống gửi verification email và xác minh qua token.

Consequences:

- Token được hash trong DB.
- Token hết hạn bị reject.
- Token đã dùng không dùng lại được.
- Verification thành công set `email_verified_at`.

#### FR-3: Login

Hệ thống cho phép login bằng email/password.

Consequences:

- Sai email/password trả 401.
- Email chưa verified trả 403.
- User disabled trả 403.
- Login thành công tạo session và CSRF token.
- Session token lưu ở cookie `HttpOnly`.

#### FR-4: Logout

User/admin có thể logout.

Consequences:

- Logout yêu cầu CSRF.
- Session bị set `revoked_at`.
- Session cookie và CSRF cookie được clear.

#### FR-5: Current User

Client có thể gọi `/auth/me` để biết user hiện tại.

Consequences:

- Không có session hoặc session invalid trả lỗi auth.
- Response không chứa password hash/token.

### 6.2 Authorization

#### FR-6: User Route Guard

Role `user` truy cập `/app`.

Consequences:

- Chưa login bị redirect `/`.
- Admin truy cập `/app` bị redirect `/admin`.

#### FR-7: Admin Route Guard

Role `admin` truy cập `/admin`.

Consequences:

- Chưa login bị redirect `/`.
- User thường truy cập `/admin` bị redirect `/app`.

#### FR-8: API RBAC

API phải enforce role ở backend, không chỉ ẩn UI.

Consequences:

- Conversation API yêu cầu role `user`.
- Speech API yêu cầu role `user`.
- Admin API yêu cầu role `admin`.
- Mutation yêu cầu CSRF.

### 6.3 Conversation And Booking

#### FR-9: Create New Conversation

Client có thể tạo conversation mới bằng UUID phía browser.

Consequences:

- Backend tạo `conversation_sessions` row khi save reply đầu tiên.
- Unique theo `(user_id, client_session_id)`.
- Conversation của user này không lẫn với user khác.

#### FR-10: List Conversation History

User có thể xem lại conversation sessions của chính mình.

Consequences:

- API trả session id, title, created/updated time, context và messages.
- Query filter theo current user id.
- User không xem được conversation của user khác.

#### FR-11: Text Turn

User gửi text turn qua `/conversation/chat`.

Consequences:

- Request chỉ nhận `session_id` và `message`.
- Extra fields bị forbid.
- Message tối đa 4000 ký tự.
- Backend load context từ DB.
- Response trả `ConversationReply`.

#### FR-12: Voice Turn

User gửi voice turn qua `/conversation/voice`.

Consequences:

- Request nhận `session_id`, `audio_base64` hoặc `audio_path`, `mime_type`, `language`.
- STT disabled trả 503.
- STT transcript đi vào cùng dialogue flow với text.
- Response trả transcript và conversation reply.

#### FR-13: Required Slots

Booking chỉ sẵn sàng confirmation khi đủ:

- pickup
- destination
- vehicle_type

Consequences:

- Thiếu slot nào, assistant hỏi slot đó.
- Booking không được tạo khi còn missing field.

#### FR-14: Location Resolution

Nếu có location resolver, pickup/destination text được resolve qua provider.

Consequences:

- Không có candidate: assistant yêu cầu user cung cấp lại địa chỉ.
- Một candidate: workflow có thể dùng candidate đó.
- Nhiều candidate: workflow chuyển sang `clarifying_location`.
- Implementation hiện lấy tối đa 5 candidates.

#### FR-15: Candidate Selection

User có thể chọn location candidate đang pending.

Consequences:

- Chỉ được chọn khi `pending_location` tồn tại.
- Candidate number phải nằm trong range.
- Candidate đã chọn được convert thành `BookingLocation`.
- Draft revision tăng.

#### FR-16: Readback Before Confirmation

Khi đủ required slots, assistant phải đọc/hiển thị summary trước confirmation.

Consequences:

- State chuyển sang `awaiting_confirmation`.
- `confirmation_revision` được set bằng `draft_revision`.
- Response set `ready_for_confirmation=True`.

#### FR-17: Explicit Confirmation Boundary

Booking chỉ được tạo khi action `confirm_booking` hợp lệ.

Consequences:

- Action phải được policy cho phép trong state hiện tại.
- `confirmation_revision` phải bằng `draft_revision`.
- Missing field làm confirm fail.
- Stale confirmation làm confirm fail.

#### FR-18: Persist Booking

Sau confirm hợp lệ, booking được persist.

Consequences:

- Booking id dạng `BK-XXXXXXXX`.
- Booking thuộc current user.
- Pickup/destination được lưu text và JSON nếu là resolved location.
- Status ban đầu là `confirmed`.
- Persist không tạo duplicate nếu booking id đã có cho cùng user.

#### FR-19: Booking Status

Booking status hiện tại gồm:

- `confirmed`
- `cancelled`
- `completed`

Consequences:

- User app chỉ hiển thị status từ booking hiện tại.
- Admin có thể đổi status từ `confirmed` sang `cancelled` hoặc `completed`.

### 6.4 Speech

#### FR-20: STT Provider

Backend hỗ trợ STT provider có cấu hình.

Consequences:

- `STT_PROVIDER=zipformer` dùng local Zipformer.
- `STT_PROVIDER=openai` dùng OpenAI STT.
- `STT_PROVIDER=mock` dùng mock.
- `STT_ENABLED=false` disable STT endpoints.

#### FR-21: TTS Provider

Backend hỗ trợ TTS provider có cấu hình.

Consequences:

- `TTS_PROVIDER=openai`, `piper`, `fpt_ai` hoặc `mock`.
- `TTS_ENABLED=false` bỏ qua synthesize.
- Conversation reply có thể có `tts_audio`.
- Frontend phát audio hoặc cho user bấm nghe lại.

### 6.5 Admin

#### FR-22: List Users

Admin xem danh sách user.

Consequences:

- Chỉ admin gọi được.
- Response gồm email, display name, role, verified, disabled, created.
- Không trả password hash hoặc tokens.

#### FR-23: Disable/Enable User

Admin khóa/mở khóa role `user`.

Consequences:

- Không disable admin qua dashboard hiện tại.
- Disable user revoke active sessions.
- Action ghi audit log nếu state thay đổi.

#### FR-24: List Bookings

Admin xem booking list.

Consequences:

- Response gồm booking id, owner, pickup, destination, vehicle type, status, timestamps.

#### FR-25: Update Booking Status

Admin đổi booking status.

Consequences:

- Chỉ nhận `cancelled` hoặc `completed`.
- Chỉ booking đang `confirmed` mới đổi được.
- Action ghi audit log.

#### FR-26: List Audit Logs

Admin xem 100 audit logs gần nhất.

Consequences:

- Response gồm time, actor, action, entity.

## 7. Non-functional Requirements

### NFR-1: Security

- Password không lưu plain text.
- Session token và CSRF token lưu hash trong DB.
- Auth cookie nên bật secure ở production.
- Provider secrets không xuất hiện trong frontend.
- Admin bootstrap không được dùng password yếu dưới 8 ký tự.

### NFR-2: Privacy

- Admin dashboard không hiển thị password hash, session token, CSRF token hoặc raw audio.
- Logs redact `assistant_message`, `transcript`, `tts_text`, `user_message` trừ khi `EVAL_LOGGING=true`.
- Raw audio không được persist như domain record trong implementation hiện tại.

### NFR-3: Reliability

- STT/TTS/geocoding lỗi phải trả lỗi rõ, không giả vờ booking thành công.
- Booking không được persist nếu DB transaction fail.
- Conversation save rollback khi có exception.

### NFR-4: Accessibility

- UI phải có text fallback.
- Status quan trọng nên dùng `aria-live`.
- Button ghi âm phải có trạng thái rõ.
- Summary booking phải hiển thị bằng text, không chỉ audio.

### NFR-5: Performance

- Happy path text nên phản hồi trong thời gian phù hợp cho demo.
- Voice path phụ thuộc STT/TTS provider.
- Vietmap timeout cấu hình bằng `VIETMAP_TIMEOUT_SECONDS`.

### NFR-6: Deployability

- App chạy được bằng Uvicorn local.
- App chạy được trong Docker trên port `7860`.
- Migration phải chạy bằng Alembic trước khi deploy app mới.

## 8. Acceptance Criteria

### AC-1: Auth Happy Path

Given user chưa có account
When user register, verify email, login
Then user được redirect vào `/app`.

### AC-2: Unverified Login Blocked

Given user đã register nhưng chưa verify email
When user login
Then API trả 403 và không tạo session.

### AC-3: User Cannot Access Admin

Given user role `user` đã login
When user mở `/admin` hoặc gọi `/admin/users`
Then user không truy cập được admin data.

### AC-4: Admin Cannot Use User App

Given admin đã login
When admin mở `/app`
Then admin bị redirect về `/admin`.

### AC-5: Text Booking Requires Slots

Given user gửi request thiếu pickup hoặc destination hoặc vehicle type
When backend xử lý turn
Then response hỏi lại missing field và không tạo booking.

### AC-6: Readback Before Booking

Given conversation đã đủ pickup, destination, vehicle type
When backend xử lý turn
Then state là `awaiting_confirmation`, `ready_for_confirmation=True`, và chưa persist booking.

### AC-7: Confirm Creates Booking

Given conversation đang `awaiting_confirmation` với revision hợp lệ
When user xác nhận và LLM chọn `confirm_booking`
Then context chuyển `booking_confirmed`, booking persisted với status `confirmed`.

### AC-8: Stale Confirmation Blocked

Given assistant đã readback draft revision N
When user sửa slot làm draft revision thành N+1
And user dùng confirmation cũ
Then booking không được tạo từ confirmation cũ.

### AC-9: Location Candidate Selection

Given Vietmap trả nhiều candidates
When user chọn candidate hợp lệ
Then slot tương ứng được lưu bằng selected candidate và conversation tiếp tục.

### AC-10: Invalid Candidate Rejected

Given pending location có 3 candidates
When user chọn candidate số 9
Then assistant yêu cầu chọn lại và không cập nhật slot.

### AC-11: Voice Path Uses Same State

Given user gửi audio hợp lệ
When STT tạo transcript
Then transcript được xử lý như text turn và saved vào conversation turns.

### AC-12: Admin User Disable

Given admin disable một user thường
When user đó đang có active session
Then session bị revoke và user không tiếp tục dùng app được.

### AC-13: Admin Booking Status Update

Given booking status `confirmed`
When admin đổi status sang `completed`
Then booking updated và audit log được tạo.

### AC-14: Non-confirmed Booking Cannot Change Again

Given booking status đã là `completed` hoặc `cancelled`
When admin cố đổi status
Then API trả 409.

## 9. Success Metrics Cho Current MVP

### Primary

- **SM-1: Auth Completion** - user mới có thể register, verify và login thành công trong demo.
- **SM-2: Booking Safety** - 0 booking được tạo khi thiếu required slot.
- **SM-3: Confirmation Safety** - 0 booking được tạo từ stale confirmation trong test scenarios.
- **SM-4: Booking Completion** - ít nhất 80% scenario text/voice hợp lệ tạo được booking `confirmed`.
- **SM-5: Admin Visibility** - admin xem được booking tạo bởi user và đổi được status.

### Secondary

- **SM-6: Voice Usability** - voice path tạo transcript đủ dùng trong demo environment.
- **SM-7: Correction Success** - ít nhất 70% scenario sửa pickup/destination/vehicle trước confirmation cập nhật đúng slot.
- **SM-8: Geocoding Handling** - ambiguous location không bị tự chọn khi có nhiều candidates.
- **SM-9: Fallback** - text path vẫn hoàn thành flow khi voice/STT không dùng được.

### Counter-metrics

- Không tăng completion rate bằng cách tự confirm booking.
- Không bỏ qua readback để giảm thời gian booking.
- Không coi client context là nguồn sự thật.

## 10. Test Scenario Baseline

### S01_REGISTER_VERIFY_LOGIN

Input:

- Register user mới.
- Verify email.
- Login.

Expected:

- User vào `/app`.

### S02_UNVERIFIED_LOGIN

Input:

- Register user mới.
- Login trước khi verify.

Expected:

- Login bị reject.

### S03_TEXT_HAPPY_PATH

Input:

- "Đặt xe từ Mỹ Đình đến Bạch Mai bằng xe máy"
- confirmation hợp lệ.

Expected:

- Booking status `confirmed`.

### S04_MISSING_PICKUP

Input:

- "Cho tôi đi Bạch Mai bằng xe máy"

Expected:

- Assistant hỏi điểm đón.
- Không tạo booking.

### S05_MISSING_DESTINATION

Input:

- "Đón tôi ở Mỹ Đình bằng xe máy"

Expected:

- Assistant hỏi điểm đến.
- Không tạo booking.

### S06_MISSING_VEHICLE_TYPE

Input:

- "Đặt xe từ Mỹ Đình đến Bạch Mai"

Expected:

- Assistant hỏi loại xe nếu chưa infer được.
- Không tạo booking trước khi đủ slot.

### S07_AMBIGUOUS_LOCATION

Input:

- "Đưa tôi đến Vincom"

Expected:

- Nếu Vietmap trả nhiều candidates, state `clarifying_location`.
- Không tự chọn candidate.

### S08_SELECT_LOCATION

Input:

- Sau S07, user chọn "số 1".

Expected:

- Candidate 1 được lưu vào slot pending.

### S09_INVALID_LOCATION_CHOICE

Input:

- Sau S07 có ít hơn 9 candidates, user chọn "số 9".

Expected:

- Assistant yêu cầu chọn lại.
- Slot chưa đổi.

### S10_CORRECT_DESTINATION

Input:

- Sau readback, user nói "đổi điểm đến sang Hồ Gươm".

Expected:

- Destination thay đổi.
- Draft revision tăng.
- Assistant readback lại.

### S11_STALE_CONFIRMATION

Input:

- Readback draft A.
- User sửa destination thành draft B.
- Confirm bằng context/revision cũ.

Expected:

- Không tạo booking từ draft A.

### S12_CONFIRM_AFTER_CORRECTION

Input:

- Sau S10, user xác nhận summary mới.

Expected:

- Booking dùng destination mới.

### S13_VOICE_HAPPY_PATH

Input:

- Audio tiếng Việt rõ, nội dung đủ pickup/destination/vehicle.

Expected:

- STT transcript được tạo.
- Conversation flow tiến tới readback/confirmation.

### S14_STT_DISABLED

Config:

- `STT_ENABLED=false`

Input:

- POST `/conversation/voice`.

Expected:

- API trả 503.

### S15_ADMIN_LIST_BOOKINGS

Input:

- Admin mở dashboard sau khi user tạo booking.

Expected:

- Booking xuất hiện trong bảng admin.

### S16_ADMIN_COMPLETE_BOOKING

Input:

- Admin đổi booking `confirmed` sang `completed`.

Expected:

- Status updated.
- Audit log có action.

### S17_ADMIN_CANCEL_BOOKING

Input:

- Admin đổi booking `confirmed` sang `cancelled`.

Expected:

- Status updated.
- Audit log có action.

### S18_DISABLE_USER

Input:

- Admin disable user thường.

Expected:

- User disabled.
- Active sessions revoked.
- User không login/tiếp tục dùng app.

### S19_USER_HISTORY

Input:

- User tạo nhiều conversation.
- User mở conversation selector.

Expected:

- Chỉ thấy conversation của chính user.

### S20_CSRF_REQUIRED

Input:

- Mutation không có `X-CSRF-Token`.

Expected:

- Request bị reject.

## 11. Implementation References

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

## 12. Final Product Statement

V-VoiceRide Current MVP là:

> Một FastAPI web app mô phỏng đặt xe bằng voice/text tiếng Việt, có auth/RBAC user-admin, conversation state persisted server-side, STT/TTS backend, LLM action selection, Vietmap geocoding, booking confirmation guardrail và admin dashboard cơ bản.
