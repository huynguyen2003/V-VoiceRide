# Tóm tắt sản phẩm: V-VoiceRide

## Tóm tắt

V-VoiceRide là một ứng dụng web FastAPI mô phỏng đặt xe bằng giọng nói tiếng Việt. Sản phẩm giúp user đã đăng nhập tạo booking giả lập bằng voice hoặc text, trong đó backend kiểm soát toàn bộ conversation state và chỉ lưu booking sau bước readback + confirmation hợp lệ.

Phần triển khai hiện tại gồm:

- FastAPI phục vụ các web pages và JSON APIs cùng origin.
- Frontend HTML/CSS/JavaScript thuần cho auth, user app và admin dashboard.
- PostgreSQL lưu user, auth session, verification token, conversation state, conversation turns, booking, audit log và rate limit events.
- Auth email/password với email verification, session cookie `HttpOnly`, CSRF và RBAC hai role: `user`, `admin`.
- User dùng `/app` để đặt booking qua voice/text.
- Admin dùng `/admin` để xem user, khóa/mở khóa user thường, xem booking, đổi booking status và xem audit log.
- STT/TTS chạy qua backend providers cấu hình bằng biến môi trường.
- LLM chọn dialogue action có cấu trúc; deterministic workflows cập nhật state và tạo reply.
- Vietmap resolver xử lý location candidate cho điểm đón/điểm đến mơ hồ.

Giá trị cốt lõi của V-VoiceRide là "voice-safe booking": người dùng có thể nói tự nhiên, nhưng hệ thống vẫn giữ được ranh giới an toàn giữa AI interpretation và booking persistence.

## Vấn đề

Người dùng gặp nhiều rủi ro khi đặt xe bằng giao diện truyền thống hoặc voice assistant thiếu guardrail:

- Dễ nhập sai điểm đón hoặc điểm đến.
- Khó biết hệ thống đã hiểu chính xác thông tin nào.
- Khó sửa một phần thông tin sau khi hệ thống hiểu sai.
- Dễ tạo booking quá sớm nếu hệ thống coi các câu đồng ý mơ hồ là consent.

V-VoiceRide giải quyết vấn đề này bằng conversation state phía backend, required slots, readback, revision guard và explicit confirmation boundary.

## Giải pháp hiện tại

Luồng sản phẩm chính:

1. User đăng ký, xác minh email và đăng nhập.
2. User mở `/app`, bắt đầu conversation mới hoặc tiếp tục conversation cũ.
3. User ghi âm hoặc nhập text.
4. Voice input được browser thu bằng `MediaRecorder` và gửi về `/conversation/voice`.
5. Backend STT chuyển audio thành transcript.
6. Dialogue agent dùng LLM để chọn action có cấu trúc.
7. Policy kiểm tra action theo state hiện tại.
8. Workflow deterministic cập nhật `ConversationContext`.
9. Assistant hỏi lại nếu thiếu pickup, destination hoặc vehicle type.
10. Vietmap resolver trả location candidates khi địa điểm mơ hồ.
11. Assistant đọc/hiển thị summary khi đủ required slots.
12. Confirmation hợp lệ tạo `MockBooking` và persist vào bảng `bookings`.
13. Admin theo dõi booking trên dashboard và cập nhật status khi vận hành demo.

## Mô hình an toàn

Các guardrail chính:

- Client chỉ gửi `session_id` và input.
- Backend load `ConversationContext` từ PostgreSQL theo `(user_id, client_session_id)`.
- `draft_revision` tăng khi draft thay đổi.
- `confirmation_revision` ghi lại revision tại thời điểm readback.
- Confirmation chỉ hợp lệ khi revision của readback khớp draft hiện tại.
- Booking được persist trong cùng transaction với conversation reply.
- Conversation history và booking ownership luôn gắn với current user.

## Người dùng

### User

User có thể:

- Đăng ký tài khoản.
- Xác minh email.
- Đăng nhập và đăng xuất.
- Tạo booking giả lập bằng voice hoặc text.
- Xem summary hiện tại gồm pickup, destination, vehicle type và confirmation state.
- Mở lại conversation history của chính mình.
- Nghe lại TTS audio từ assistant reply khi backend trả audio.

### Admin

Admin có thể:

- Đăng nhập bằng tài khoản bootstrap từ `ADMIN_USERS_JSON`.
- Xem danh sách user.
- Khóa hoặc mở khóa user thường.
- Xem danh sách booking.
- Đổi booking status từ `confirmed` sang `cancelled` hoặc `completed`.
- Xem audit log gần nhất.

## Năng lực hiện tại

- Ứng dụng web FastAPI responsive.
- HTML/CSS/JavaScript frontend.
- Auth email/password.
- Email verification.
- Session cookie `HttpOnly`.
- CSRF protection cho mutation.
- RBAC `user` và `admin`.
- Voice input qua `MediaRecorder`.
- Text fallback.
- Conversation history theo user.
- Server-side STT provider: `zipformer`, `openai`, `mock`.
- Server-side TTS provider đang dùng được: `openai`, `piper`, `mock`; `fpt_ai` hiện là stub chưa triển khai.
- LLM dialogue action selection qua OpenAI JSON provider.
- Dialogue policy và deterministic workflows.
- Vietmap location search.
- Candidate selection cho location mơ hồ.
- Booking persistence sau confirmation.
- Booking status: `confirmed`, `cancelled`, `completed`.
- Admin dashboard cho user, booking và audit log.
- Rate limiting cho auth flows.
- Dockerfile, Docker Compose local, Alembic migration và Terraform mẫu cho Cloud Run.

## Ngoài scope hiện tại

Các phần sau chưa có trong implementation hiện tại:

- Driver role hoặc driver dashboard.
- Guest trip tracking không cần đăng nhập.
- Map panel realtime trong user app.
- Admin reset/seed demo data.
- Supabase Auth/REST/frontend SDK.

## Điểm khác biệt

V-VoiceRide tách rõ hai trách nhiệm:

- AI layer hiểu câu nói và đề xuất action.
- Workflow layer quyết định state mutation và booking creation.

Cách tách này giúp sản phẩm vừa hỗ trợ hội thoại tự nhiên, vừa giữ được các invariant quan trọng:

- Required slots phải đủ trước readback.
- Readback phải đúng revision hiện tại.
- Confirmation phải đi qua backend policy.
- Booking persistence phải do backend thực hiện.

## Tiêu chí thành công

Một demo đạt yêu cầu khi:

- User đăng ký, verify email và đăng nhập được.
- User tạo conversation và gửi voice/text được.
- Voice path tạo transcript và đi vào cùng dialogue flow với text.
- Text fallback hoàn thành flow đặt booking.
- Assistant hỏi lại khi thiếu required slots.
- Assistant trình bày location candidates khi Vietmap trả nhiều kết quả.
- User chọn được location candidate.
- Assistant readback summary trước confirmation.
- Booking được persist sau confirmation hợp lệ.
- Booking bị chặn khi confirmation stale.
- Admin xem được user, booking và audit log.
- Admin đổi được booking status từ `confirmed` sang `cancelled` hoặc `completed`.

## Rủi ro chính

- STT tiếng Việt giảm chất lượng trong môi trường ồn.
- LLM action selection phụ thuộc prompt/schema và cần test regression.
- Vietmap latency hoặc kết quả nhiều candidate có thể làm flow chậm.
- TTS backend phụ thuộc provider/model được cấu hình.
- UI JavaScript thuần cần giữ kỷ luật để tránh logic client-side phình ra ngoài vai trò hiển thị.

## Định vị

> V-VoiceRide là một ứng dụng web FastAPI mô phỏng đặt xe bằng voice/text tiếng Việt, tập trung vào confirmation safety, backend-owned conversation state, Vietmap geocoding, server-side STT/TTS và admin dashboard vận hành demo.
