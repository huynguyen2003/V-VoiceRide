# Tài Liệu Quyết Định Kiến Trúc

## Phân Tích Bối Cảnh Dự Án

### Tổng Quan Yêu Cầu

**Yêu cầu chức năng:**

V-VoiceRide có 20 yêu cầu chức năng, gom thành 6 nhóm kiến trúc:

1. Truy cập, đăng nhập và phân quyền: Chế độ khách, đăng nhập, vai trò Người dùng/Tài xế giả lập/Quản trị viên.
2. Đặt xe bằng giọng nói: nút nói lớn, trạng thái giọng nói, nhận điểm đón/đến, sửa sai, dự phòng bằng UI/văn bản.
3. Geocoding và xác nhận an toàn: vị trí hiện tại, geocoding thật, xử lý 2-3 địa điểm mơ hồ, đọc lại toàn bộ chuyến đi trước khi đặt.
4. Đặt chuyến giả lập và Theo dõi chuyến đi: tạo chuyến sau xác nhận, mô hình trạng thái chuyến đi, hỏi trạng thái bằng giọng nói/UI, lịch sử chuyến.
5. Bảng điều khiển tài xế: nhận chuyến, cập nhật trạng thái, xem và xác nhận yêu cầu hỗ trợ lên xe.
6. Bảng điều khiển quản trị: quản lý user/role cơ bản và dữ liệu demo tối thiểu.

Về mặt kiến trúc, sản phẩm cần một ứng dụng full-stack có xác thực/RBAC, luồng giọng nói có trạng thái rõ, tích hợp geocoding, lưu trữ cho dữ liệu demo/chuyến đi, và mô hình trạng thái để bảo vệ tính đúng đắn của trạng thái chuyến.

Điểm quan trọng: V-VoiceRide không phải "app gọi xe giả lập có thêm voice". Đây là **luồng đặt xe mô phỏng cần ưu tiên khả năng tiếp cận, có tích hợp giọng nói/geocoding thật**. Độ phức tạp không nằm ở điều phối chuyến xe vì phần đó là mô phỏng; độ phức tạp nằm ở tương tác giọng nói, khả năng tiếp cận, an toàn xác nhận, nhập liệu mơ hồ ngoài đời thật và tính đúng đắn của trạng thái.

**Yêu cầu phi chức năng:**

Các NFR chi phối kiến trúc gồm:

- Khả năng tiếp cận: `aria-live`, hỗ trợ bàn phím, focus rõ, tương phản cao, text lớn, không phụ thuộc màu, bản đồ không là nguồn sự thật duy nhất.
- An toàn/xác nhận: không tạo Đặt chuyến giả lập khi địa điểm còn mơ hồ hoặc chưa xác nhận.
- Độ tin cậy: giọng nói/geocoding/quyền vị trí đều cần đường dự phòng xác định.
- Quyền riêng tư: Chế độ khách giảm thiểu lưu dữ liệu cá nhân; không để lộ lịch sử chuyến giữa các người dùng.
- Khả năng quan sát: cần log sự kiện cấp cao cho ý định giọng nói, geocoding, xác nhận/sửa sai, tạo đặt chuyến, cập nhật trạng thái.
- Tính trung thực của demo: phải phân biệt rõ đặt chuyến/tài xế/trạng thái là mô phỏng.
- Khả năng kiểm thử: ranh giới giữa giọng nói, bản nháp đặt chuyến, geocoding, xác nhận và trạng thái chuyến phải kiểm thử độc lập được.

**Quy mô và độ phức tạp:**

- Miền kỹ thuật chính: web/app responsive full-stack với tích hợp giọng nói + geocoding.
- Mức độ phức tạp: trung bình.
- Thành phần kiến trúc dự kiến: ứng dụng frontend, xác thực/RBAC, lớp tương tác giọng nói, lớp geocoding/vị trí, luồng bản nháp đặt chuyến, mô hình trạng thái chuyến đi, lưu trữ/database, module tài xế/quản trị, logging/khả năng quan sát, lớp triển khai.

### Ràng Buộc Kỹ Thuật Và Phụ Thuộc

- Sản phẩm phải deploy online, không chỉ localhost/CLI/notebook.
- v1 là responsive web/app; native mobile không bắt buộc.
- Geocoding/map là thật, trong khu vực demo được chọn.
- Booking, tài xế, xe và trạng thái chuyến đi là giả lập.
- Không tích hợp API gọi xe thật, payment, chat/call thật hoặc điều phối tài xế thật trong v1.
- Stack giọng nói, nhà cung cấp geocoding, nhà cung cấp xác thực, database và mục tiêu deploy chưa được quyết định.
- UX giả định thư viện component kiểu Tailwind/shadcn hoặc tương đương, nhưng kiến trúc có thể map sang stack khác nếu giữ nguyên hành vi.
- Giọng nói là lớp tương tác, không phải business logic chính.
- Kết quả thô từ nhà cung cấp geocoding cần được chuẩn hóa thành 2-3 lựa chọn đọc được bằng tiếng Việt, có thứ tự ổn định.
- ETA/giá nếu xuất hiện nên là quy tắc demo xác định trước hoặc công thức/config tĩnh, không phải bộ tối ưu thật.

### Mối Quan Tâm Xuyên Suốt Đã Xác Định

- UI và tương tác ưu tiên khả năng tiếp cận.
- Xác nhận và sửa sai an toàn bằng giọng nói.
- Kiểm soát truy cập theo vai trò.
- Tính toàn vẹn dữ liệu demo và hành vi reset.
- Tính đúng đắn của mô hình trạng thái trong vòng đời chuyến đi.
- Đường dự phòng khi nhà cung cấp giọng nói, geocoding hoặc quyền vị trí thất bại.
- Ranh giới quyền riêng tư giữa Chế độ khách và người dùng đã đăng nhập.
- Tách biệt rõ geocoding thật và vận hành mô phỏng.
- Đồng bộ trạng thái giọng nói/UI: kết quả giọng nói, focus UI, `aria-live`, và trạng thái hiển thị phải đi cùng nhau.
- Tính nhất quán trạng thái dashboard: Bảng điều khiển tài xế/quản trị phải đọc cùng nguồn sự thật/mô hình trạng thái, không dùng state mock riêng.

### Ranh Giới Kiến Trúc Cần Giữ

- `VoiceInteractionLayer` chỉ tạo/đọc intent có cấu trúc và `BookingDraft`; nó không được tạo `Trip` trực tiếp.
- `BookingDraft` là trạng thái trước xác nhận, có thể sửa điểm đón/điểm đến/geocode choice.
- `Trip` chỉ được tạo sau khi readback đã được trình bày và `ReadbackConfirmed=true`.
- Geocoding là tích hợp thật; booking/driver/vehicle/trip progression là miền mô phỏng.
- `GuestSession` không được merge ngầm vào `UserAccount` đã xác thực; merge/discard/keep-separate phải là quyết định rõ.
- Bảng điều khiển tài xế/quản trị chỉ gửi event hoặc command; domain/backend quyết định transition hợp lệ.

### Ca Kiểm Thử Quan Trọng Cho Acceptance

- `AC-Voice-Confirm`: người dùng nói điểm đón/trả, hệ thống đọc lại, người dùng chưa xác nhận thì không có bản ghi trip.
- `AC-Correction`: người dùng sửa điểm đón/trả trước xác nhận, draft được cập nhật, lựa chọn geocode cũ không được dùng.
- `AC-Geocode-Choices`: địa điểm mơ hồ trả về 2-3 lựa chọn đã chuẩn hóa và đọc được bằng tiếng Việt.
- `AC-Guest-Privacy`: trip của guest không lộ sang tài khoản đã đăng nhập khác sau logout/login.
- `AC-State-Machine`: transition không hợp lệ bị reject, ví dụ `REQUESTED -> COMPLETED` không qua các bước trung gian nếu spec yêu cầu.
- `AC-Fallback`: khi nhà cung cấp giọng nói không khả dụng, UI/luồng thủ công vẫn hoàn tất booking draft + confirmation.
- `AC-A11y`: mỗi state thay đổi quan trọng có `aria-live`, focus target xác định được, keyboard path hoàn chỉnh.

### Domain Events / Contracts Cần Cân Nhắc

- `BookingDraftCreated`
- `GeocodeChoicesPresented`
- `BookingReadbackPresented`
- `TripConfirmed`
- `TripStateChanged`
- `AssistanceRequested`

Các event này không phải quyết định công nghệ ở Bước 2, nhưng là tín hiệu cho Bước 4/5 rằng kiến trúc cần contract rõ để tránh UI tự phát sinh business logic.

## Quyết Định Stack Python-First

### Miền Công Nghệ Chính

V-VoiceRide là web/app responsive có lõi backend Python. Sản phẩm cần frontend dễ tiếp cận để thu âm, hiển thị trạng thái, chạy TTS trình duyệt và hỗ trợ screen reader; đồng thời cần backend Python sở hữu toàn bộ logic AI/STT/TTS, `BookingDraft`, geocoding, guardrail, auth/RBAC, trạng thái chuyến và lưu trữ dữ liệu.

Quyết định này thay thế hướng Next.js/Supabase full-stack trước đó. Next.js/React nếu dùng thì chỉ là lớp UI web; Python backend mới là nguồn sự thật cho domain và AI pipeline.

### Các Lựa Chọn Đã Xem Xét

**Option 1: FastAPI Python backend + React/Next.js frontend mỏng**

Điểm mạnh:

- Python phù hợp hơn cho AI/STT/TTS, provider adapters, Pydantic validation và service/domain layer.
- FastAPI cho API typed, OpenAPI nội bộ, async request handling và integration test tốt.
- Frontend vẫn xử lý microphone, TTS trình duyệt, focus, `aria-live`, keyboard và UI responsive.
- Ranh giới rõ: frontend không chứa business logic quan trọng; backend Python validate proposal và quyết định command.

Trade-off:

- Cần quản lý hai app: `apps/api` và `apps/web`.
- Cần tự quyết định auth/session và deploy backend.
- Frontend và backend cần contract API rõ để không lệch.

**Option 2: Next.js full-stack**

Điểm mạnh:

- Một framework chính, deploy web nhanh.
- Phù hợp nếu sản phẩm là web CRUD/dashboard thông thường.

Trade-off:

- Lõi AI/STT/TTS và domain guardrail sẽ nằm trong TypeScript/Node thay vì Python.
- Dễ kéo dự án về app dashboard/booking thông thường rồi gắn voice sau.
- Không khớp với mong muốn code chủ yếu bằng Python.

**Option 3: Supabase-centric app**

Điểm mạnh:

- Auth/database nhanh cho demo.
- PostgreSQL hosted tiện.

Trade-off:

- RLS/service role có thể làm phức tạp boundary khi backend Python đã là lõi.
- Dễ trộn database/auth concern vào frontend nếu không kiểm soát kỹ.
- Có thể vẫn dùng hosted PostgreSQL/Supabase Postgres, nhưng không dùng Supabase Next.js starter làm trung tâm kiến trúc.

### Stack Được Chọn: FastAPI Python Backend + Web Frontend Mỏng

**Lý do chọn:**

V-VoiceRide cần chứng minh năng lực AI voice-safe: STT tiếng Việt, AI tool proposal có cấu trúc, server guardrail, geocoding, readback/TTS và xác nhận trước khi tạo Trip. Các phần này hợp với Python vì Pydantic, pytest, provider SDK và service/domain testing mạnh. Frontend web vẫn cần thiết, nhưng chỉ đóng vai trò tai/mắt/miệng của người dùng: thu âm, hiển thị, đọc bằng TTS trình duyệt và cung cấp fallback UI.

**Cấu trúc repo đề xuất:**

```txt
v-voiceride/
  apps/
    api/
      pyproject.toml
      app/
        main.py
        config.py
        api/
          routes/
            voice.py
            booking.py
            trips.py
            geocoding.py
            auth.py
            driver.py
            admin.py
        domain/
          voice/
          booking/
          trips/
          geocoding/
          auth/
        providers/
          stt/
          llm/
          tts/
          geocoding/
        db/
          models.py
          session.py
          repositories/
          migrations/
        schemas/
        tests/
    web/
      package.json
      src/
        app/
        features/
          voice/
          booking/
          tracking/
        components/
        lib/
```

### Điều Kiện/Caveat Khi Chọn Stack Này

- Python backend là nguồn sự thật cho AI proposal validation, draft/trip state, geocoding và permission.
- Frontend không gọi trực tiếp database hoặc provider AI/geocoding.
- Frontend không tự tạo `Trip`, không tự chọn địa chỉ mơ hồ và không tự xác nhận thay user.
- Pydantic schemas là contract chính cho `VoiceToolProposal`, command input/output và error shape.
- PostgreSQL là database chính; migration dùng Alembic.
- SQLAlchemy 2 hoặc SQLModel được dùng cho persistence; chọn một và giữ nhất quán.
- TTS MVP vẫn chạy bằng browser `SpeechSynthesis`; backend Python trả nội dung readback.
- Auth có thể triển khai bằng session/JWT trong backend Python hoặc tích hợp Supabase Auth/Auth.js sau, nhưng quyền cuối cùng vẫn được backend Python validate.
- Nếu vẫn dùng Supabase hosted Postgres, chỉ coi nó là PostgreSQL managed service; không để Supabase client phía frontend thành đường ghi dữ liệu nhạy cảm.

### Quyết Định Kiến Trúc Stack Cung Cấp

**Language & Runtime:**

- Python 3.12+ cho backend.
- FastAPI + Uvicorn cho API server.
- TypeScript/React hoặc Next.js cho web frontend mỏng.

**Backend/Data Foundation:**

- FastAPI routes cho voice, booking, geocoding, trips, driver, admin.
- Pydantic v2 cho request/response schemas và `VoiceToolProposal`.
- PostgreSQL cho users/sessions, booking drafts, geocode choices, trips, trip events, assistance requests và audit logs.
- SQLAlchemy 2 hoặc SQLModel cho repository/persistence.
- Alembic cho migration.

**Frontend Foundation:**

- React/Next.js hoặc Vite React đều được; nếu dùng Next.js thì chỉ dùng như frontend web.
- Tailwind/shadcn hoặc component system tương đương cho accessibility-friendly UI.
- Browser APIs cho microphone capture và `SpeechSynthesis`.
- API client typed dựa trên backend contract.

**Testing Framework:**

- `pytest` cho domain/service/provider tests.
- FastAPI TestClient hoặc httpx async client cho API contract tests.
- Frontend component/accessibility tests cho voice state, focus và fallback UI.
- E2E tests cho luồng đặt xe voice/fallback, readback và confirmation.

**Development Experience:**

- Local dev chạy hai process: `apps/api` và `apps/web`.
- API contract rõ bằng OpenAPI/Pydantic.
- Backend tests có thể chạy nhanh và độc lập với UI.
- Docker Compose có thể dùng cho PostgreSQL local nếu cần.

## Quyết Định Kiến Trúc Cốt Lõi

### Data Architecture

**Database:** PostgreSQL.

**Lý do:** PostgreSQL đủ tốt cho user/session, booking draft, trip state, driver simulation, assistance request, audit log và demo data. Có thể dùng managed Postgres như Supabase Postgres, Neon, Railway, Render hoặc database tự quản lý nhẹ cho demo; nhưng database chỉ là persistence layer. Backend Python mới là nơi sở hữu rule domain, permission và guardrail.

**Nguồn sự thật:**

- `booking_drafts` là nguồn sự thật trước xác nhận.
- `trips` là nguồn sự thật sau xác nhận.
- `trip_state_events` là nguồn audit/troubleshooting cho thay đổi trạng thái.
- User/Driver/Admin views đều đọc từ cùng `trips` + `trip_state_events`, không giữ trạng thái riêng trong UI.

**Core Data Model:**

- `profiles`
  - Có `role` enum: `user | driver | admin`.
  - v1 dùng một role chính/user để đơn giản; chưa dùng multi-role table nếu chưa cần.
- `guest_sessions`
  - Có `expires_at`.
  - Không merge ngầm vào authenticated user.
- `booking_drafts`
  - Dữ liệu trước xác nhận.
  - Có thể lưu `pickup_text`, `pickup_place_id`, `pickup_display`, `dropoff_text`, `dropoff_place_id`, `dropoff_display`, `selected_geocode_choice_id`, `readback_confirmed_at`.
- `geocode_choices`
  - Gắn với `booking_draft_id`.
  - Lựa chọn cũ bị invalidated khi user sửa điểm đón/đến.
- `trips`
  - Chỉ tạo sau readback + xác nhận rõ ràng.
- `trip_state_events`
  - Lưu `actor_type`, `actor_id`, `from_state`, `to_state`, `reason`, `created_at`.
- `drivers`
- `vehicles`
- `assistance_requests`
- `demo_reset_logs`
  - Lưu ai reset, reset lúc nào, scope reset gì.

**Key Boundary:**

`booking_drafts` là dữ liệu trước xác nhận. `trips` chỉ được tạo sau khi readback đã được trình bày và người dùng xác nhận rõ ràng.

**Chiến Lược Kiểm Tra Hợp Lệ:**

- Dùng app-layer schema validation cho payload từ voice, geocoding, booking draft, trip commands và admin reset.
- Dùng database constraints cho rule cứng: required fields, FK, enum/status, ownership.
- DB cần enum/check constraints cho role, draft status, trip status.

**Chiến Lược Migration:**

- Dùng Alembic migrations lưu trong repo.
- Schema changes phải đi qua migration.
- Demo seed/reset scripts được version cùng code Python.
- Không chỉnh schema thủ công trên database dashboard rồi quên tạo migration tương ứng.

**Chiến Lược Cache:**

- Tối giản trong v1.
- Không cache dữ liệu role/trip nhạy cảm nếu chưa có policy rõ.
- Geocoding có thể cache theo input/khu vực demo, nhưng correction flow luôn phải invalidate lựa chọn cũ.

**Chiến Lược Dữ Liệu Demo:**

- Có chức năng reset demo data.
- Reset chỉ áp dụng dữ liệu demo/simulated operations.
- Reset phải ghi vào `demo_reset_logs`.
- Privileged database credential chỉ dùng trong backend Python cho tác vụ admin/demo reset có guard; không bao giờ lộ client.

### Authentication & Security

**Authentication Method:**

Dùng auth do backend Python kiểm soát cho v1, ưu tiên đơn giản và kiểm thử được.

- User, Driver giả lập và Admin đăng nhập qua endpoint auth của backend Python.
- Guest mode không dùng authenticated account; dùng `guest_sessions` riêng.
- Session có thể là signed cookie hoặc JWT ngắn hạn; chọn một cơ chế và giữ nhất quán.
- Nếu sau này tích hợp Supabase Auth/Auth.js/OAuth, backend Python vẫn phải validate role/ownership trước khi chạy command.
- Không merge ngầm GuestSession vào UserAccount sau login.

**Authorization Pattern:**

Dùng RBAC đơn giản trong v1:

- `profiles.role` enum: `user | driver | admin`.
- Một user có một role chính trong v1; chưa hỗ trợ multi-role nếu chưa cần.
- RBAC có hai lớp:
  - Backend Python role checks trước khi chạy API command nhạy cảm.
  - Database constraints/transaction và repository guard làm lớp bảo vệ dữ liệu. RLS có thể thêm sau nếu dùng Postgres managed hỗ trợ tốt, nhưng không phải giả định bắt buộc của v1.

**Data Access Policy Direction:**

- Người dùng chỉ đọc/ghi dữ liệu của mình qua backend API.
- Tài xế giả lập chỉ đọc/cập nhật trip được gán hoặc trip demo phù hợp.
- Admin có quyền quản lý user/role và dữ liệu demo, nhưng chỉ qua API admin của backend Python.
- Privileged database credential chỉ nằm trong backend Python và tác vụ maintenance; frontend không bao giờ nhận credential database.

**Route Protection:**

- Public routes: landing/demo entry, Guest mode start, auth pages.
- User routes: booking, trip tracking, trip history.
- Driver routes: driver dashboard.
- Admin routes: admin dashboard.
- Protected route checks phải thực hiện ở backend API và middleware frontend nếu có, không chỉ ẩn UI.

**Security Helper Pattern:**

Các FastAPI route/service nên dùng helper tập trung:

- `requireUser()`
- `requireRole(role)`
- `assertCanAccessTrip(user, trip)`
- `assertValidTransition(from, to, actorRole)`

Không rải role check thủ công trong từng component/page.

**API Security:**

- Mọi command quan trọng phải validate input bằng schema.
- Các command tạo trip, update trip state, request assistance, reset demo data phải kiểm tra role.
- Không cho client gửi trực tiếp transition tùy ý; client gửi command/event, server/domain quyết định hợp lệ hay không.

**Guest Mode Security:**

- GuestSession có expiry.
- Guest trip/draft không lộ sang authenticated user khác.
- Nếu GuestSession hết hạn, UI thông báo dễ hiểu và cho bắt đầu lại.
- Nếu user đăng nhập sau khi dùng Guest mode, behavior merge/discard/keep separate phải là quyết định rõ; mặc định v1: keep separate hoặc discard, không merge tự động.

**Security Boundaries:**

- `BookingDraft -> Trip` là boundary bảo mật và an toàn sản phẩm.
- `TripStateChanged` chỉ được tạo qua transition hợp lệ.
- Admin reset chỉ reset dữ liệu demo/simulated domain, không phải destructive production admin.

**Audit / Logging:**

Log các sự kiện nhạy cảm:

- role change
- trip confirmed
- trip state changed
- assistance requested
- admin demo reset
- failed unauthorized access attempt nếu dễ triển khai

**Ca Kiểm Thử Bảo Mật Trọng Yếu:**

- User không đọc được trip của user khác.
- Driver không update trip không được gán.
- User không gọi được admin reset.
- GuestSession hết hạn thì không tiếp tục update draft.
- Client gửi transition sai thì server reject.
- Database credential hoặc provider secret không được xuất hiện trong frontend bundle.

**UX Security States:**

- Session hết hạn: thông báo dễ hiểu, không redirect lạnh nếu có thể.
- Không đủ quyền: màn hình/alert rõ ràng, không dùng lỗi kỹ thuật.
- Guest hết hạn: "Phiên dùng thử đã hết, bạn có thể bắt đầu lại."

**Hoãn / Không Làm Trong v1:**

- Bảo mật thanh toán.
- Xác minh danh tính tài xế thật.
- Bảo mật API điều phối gọi xe thật.
- Mô hình người chăm sóc truy cập ở mức production.
- OAuth/đăng nhập mạng xã hội nếu chưa cần.
- Nhiều vai trò trên cùng một user.
- Truy cập được ủy quyền cho người chăm sóc.

### API & Communication Patterns

**API Pattern:** FastAPI backend là API chính. Frontend web gọi HTTP API typed; không dùng Next.js Server Actions làm nơi chứa domain logic.

**Lý do:** Stack đã chốt Python-first. FastAPI giữ AI/STT/TTS, geocoding, auth, booking draft, trip state machine và audit logging trong một backend dễ test. Frontend web chỉ gửi command/input và hiển thị trạng thái.

**Phân Vai API Routes:**

- FastAPI routes dùng cho command xuất phát từ UI:
  - tạo/sửa `BookingDraft`
  - chọn geocode choice
  - xác nhận chuyến từ draft
  - đổi trạng thái chuyến
  - gửi yêu cầu hỗ trợ
  - reset dữ liệu demo
- Voice processing endpoint nhận audio/transcript context và trả trạng thái UI tiếp theo.
- Geocoding endpoint/service chỉ được gọi sau validation.
- Provider callback/webhook sau này nếu có phải đi qua FastAPI.

**Client Communication Rule:**

- Client không gọi database trực tiếp cho logic nhạy cảm.
- Client gửi command có kiểm soát; server validate schema, kiểm tra session/role/ownership, rồi gọi domain service.
- Client không gửi transition tùy ý để server ghi thẳng; client gửi ý định/command, domain quyết định transition hợp lệ.
- Client không nhận database credential, provider secret hoặc raw provider response nhạy cảm.

**Domain Service Boundary:**

Các FastAPI routes gọi vào Python service layer:

- `bookingService`
- `tripService`
- `driverService`
- `adminDemoService`
- `voiceService`
- `geocodingService`

Service giữ rule nghiệp vụ; frontend component chỉ điều phối UI.

**Internal Command Contracts:**

Các command tối thiểu cần có contract typed và test:

- `createBookingDraft(input)`
- `updateBookingDraft(input)`
- `selectGeocodeChoice(input)`
- `confirmTripFromDraft(input)`
- `changeTripState(input)`
- `requestAssistance(input)`
- `resetDemoData(input)`

Mỗi command phải có:

- schema validation
- session/role check
- ownership/access check
- domain invariant check
- typed result
- test cho happy path và failure path quan trọng

**Typed Result / Error Standard:**

API nội bộ trả về kết quả có kiểu rõ, không trả raw database row trực tiếp cho UI nếu không cần.

Ví dụ shape:

```py
class ActionResult[T](BaseModel):
    ok: bool
    data: T | None = None
    error_code: str | None = None
    user_message: str | None = None
```

Error code chuẩn:

- `VALIDATION_ERROR`
- `UNAUTHORIZED`
- `FORBIDDEN`
- `NOT_FOUND`
- `INVALID_STATE_TRANSITION`
- `GEOCODING_AMBIGUOUS`
- `PROVIDER_UNAVAILABLE`
- `RATE_LIMITED`

Thông báo hiển thị cho user phải thân thiện, bằng tiếng Việt, không lộ chi tiết kỹ thuật hoặc provider secret.

**Voice / Geocoding Communication:**

- `VoiceInteractionLayer` chỉ tạo intent, correction hoặc cập nhật `BookingDraft`.
- Voice/geocoding không được tạo `Trip` trực tiếp.
- Chỉ `confirmTripFromDraft` mới được tạo `Trip`.
- Khi user sửa điểm đón/điểm đến, geocode choices cũ phải bị invalidate.
- Provider keys cho voice/geocoding chỉ tồn tại server-side.
- Raw provider response cần được chuẩn hóa thành dữ liệu app đọc được, ví dụ 2-3 lựa chọn địa điểm bằng tiếng Việt.

**Chiến Lược Nhà Cung Cấp Voice/AI:**

Chiến lược nhà cung cấp cho MVP:

- STT: dùng OpenAI speech-to-text ở phía server thông qua adapter nhà cung cấp.
- Trích xuất ý định bằng LLM: dùng OpenAI Responses API với structured outputs. Có thể dùng function calling nếu cần biểu đạt proposal như một tool/action rõ ràng.
- Tool của trợ lý AI: LLM chỉ được trả về intent/tool proposal có kiểu. Ứng dụng validate schema proposal và chỉ thực thi server command được phép. LLM không được ghi database trực tiếp hoặc tạo `Trip`.
- TTS/readback: MVP dùng `SpeechSynthesis` của trình duyệt. Nội dung xác nhận hiển thị/đọc được vẫn là nguồn sự thật. OpenAI TTS hoặc ElevenLabs chỉ đánh giá sau MVP nếu chất lượng đọc tiếng Việt chưa đủ.
- Realtime API, Agents SDK và multi-agent runtime hoãn sau MVP.

Luồng trợ lý AI chuẩn:

1. Client thu âm giọng nói.
2. Nhà cung cấp STT phía server chuyển giọng nói tiếng Việt thành transcript.
3. LLM trả về `VoiceToolProposal` có cấu trúc.
4. Server validate schema, whitelist, quyền truy cập và trạng thái domain hiện tại.
5. Server thực thi một command được phép như `updateBookingDraft`, `requestMissingInfo`, `correctPickup`, `correctDestination`, `selectGeocodeChoice`, `prepareReadback`, `askTripStatus`, `requestAssistance` hoặc `unsupportedIntent`.
6. Server trả về trạng thái UI/voice tiếp theo: draft đã cập nhật, cần hỏi lại, có lựa chọn geocode, cần đọc lại, cần dự phòng hoặc ý định chưa hỗ trợ.

LLM không bao giờ trực tiếp ghi database, gọi API nhà cung cấp geocoding hoặc gọi `confirmTripFromDraft`. LLM chỉ đề xuất ý định; ứng dụng sở hữu việc thực thi.

Cấu hình bắt buộc chỉ nằm phía server:

- `VOICE_STT_PROVIDER=openai`
- `VOICE_INTENT_PROVIDER=openai`
- `VOICE_TTS_PROVIDER=browser`
- `OPENAI_API_KEY`
- `VOICE_PROVIDER_TIMEOUT_MS`
- `VOICE_RATE_LIMIT_PER_MINUTE`
- `VOICE_PROVIDER_KILL_SWITCH`

Contract adapter nhà cung cấp:

```ts
interface SpeechToTextProvider {
  transcribe(input: { file: File; language?: "vi" }): Promise<TranscriptResult>;
}

interface IntentProvider {
  extract(input: { transcript: string; context: VoiceContext }): Promise<VoiceToolProposal>;
}

interface GeocodingProvider {
  search(input: {
    query: string;
    demoRegion: DemoRegion;
    limit?: 3;
  }): Promise<NormalizedGeocodeChoice[]>;
}

type VoiceToolProposal =
  | { type: "updateBookingDraft"; pickupText?: string; dropoffText?: string }
  | { type: "requestMissingInfo"; field: "pickup" | "dropoff"; prompt: string }
  | { type: "correctPickup"; pickupText: string }
  | { type: "correctDestination"; dropoffText: string }
  | { type: "selectGeocodeChoice"; choiceOrdinal: 1 | 2 | 3 }
  | { type: "prepareReadback" }
  | { type: "interpretConfirmation"; value: "confirm" | "reject" | "unclear" }
  | { type: "askTripStatus" }
  | { type: "requestAssistance" }
  | { type: "unsupportedIntent"; reason: string };
```

Lan can cho tool proposal:

- Được phép: `updateBookingDraft`, `requestMissingInfo`, `correctPickup`, `correctDestination`, `selectGeocodeChoice`, `prepareReadback`, `interpretConfirmation`, `askTripStatus`, `requestAssistance`, `unsupportedIntent`.
- Bị chặn hoặc yêu cầu cổng kiểm soát riêng, không cho LLM thực thi trực tiếp: `confirmTripFromDraft`, `changeTripState`, `resetDemoData`.
- Mọi output từ LLM đều là input chưa tin cậy và phải qua schema validation trước bất kỳ domain command nào.

**Ranh Giới Nhà Cung Cấp:**

- Client chỉ thu âm, hiển thị trạng thái, chạy browser `SpeechSynthesis` khi có nội dung readback và cung cấp fallback UI/text.
- Server sở hữu STT call, LLM structured output call, schema validation, whitelist validation, quyền truy cập, draft state checks, rate limit và audit logging.
- LLM không gọi trực tiếp geocoding provider, database, `confirmTripFromDraft`, `changeTripState` hoặc bất kỳ write command nhạy cảm nào.
- Geocoding provider chỉ nhận query đã qua server validation và trả về `NormalizedGeocodeChoice[]`; application quyết định chọn 1 kết quả, trình bày 2-3 lựa chọn hoặc hỏi lại.
- Browser TTS/readback là kênh đọc, không phải nguồn sự thật. Text readback/confirmation persisted trong UI/server response mới là contract kiểm thử được.

### Sơ Đồ Kiến Trúc

#### Workflow Tổng Thể Voice Booking

```mermaid
flowchart TD
  A["Người dùng mở V-VoiceRide"] --> B{"Chọn cách nhập"}
  B -->|"Nói tiếng Việt"| C["Thu âm yêu cầu"]
  B -->|"Nhập text / thao tác tay"| D["Nhập điểm đón, điểm đến hoặc sửa thông tin"]

  C --> E["STT phía server chuyển audio thành transcript"]
  E --> F["AI phân tích transcript và trả VoiceToolProposal"]
  D --> G["Server nhận input fallback như một yêu cầu cập nhật draft"]
  F --> H{"Server validate proposal"}
  G --> H

  H -->|"Schema/quyền/trạng thái không hợp lệ"| I["Hỏi lại hoặc chuyển fallback\nkhông cập nhật Trip"]
  I --> B

  H -->|"Cần thêm thông tin"| J["Hỏi lại điểm đón/đến còn thiếu"]
  J --> B

  H -->|"Địa chỉ cần geocode"| K["Server gọi geocoding trong khu vực demo"]
  K --> L{"Kết quả địa chỉ"}
  L -->|"Không rõ / ngoài vùng demo"| M["Hỏi lại địa chỉ hoặc cho nhập tay"]
  M --> B
  L -->|"Có 2-3 lựa chọn mơ hồ"| N["Đọc/hiển thị 2-3 lựa chọn"]
  N --> O["Người dùng chọn bằng giọng nói, bàn phím hoặc UI"]
  O --> H
  L -->|"Đủ rõ"| P["Cập nhật BookingDraft"]

  H -->|"Sửa điểm đón/đến"| Q["Cập nhật BookingDraft\nvà vô hiệu hóa geocode choice cũ"]
  Q --> K

  P --> R{"Draft đủ thông tin?"}
  R -->|"Chưa đủ"| J
  R -->|"Đủ"| S["Chuẩn bị readback"]

  S --> T["Hiển thị text readback\nvà đọc bằng TTS nếu khả dụng"]
  T --> U{"Người dùng xác nhận rõ ràng?"}
  U -->|"Không / không rõ / muốn sửa"| V["Quay lại sửa draft hoặc hỏi lại"]
  V --> B
  U -->|"Có"| W["Server kiểm tra draft mới nhất,\nreadback, quyền và chống tạo trùng"]
  W --> X{"Guardrail đạt?"}
  X -->|"Không"| I
  X -->|"Có"| Y["Tạo Trip giả lập"]
  Y --> Z["Theo dõi trạng thái chuyến,\nđọc thông tin tài xế/xe,\nyêu cầu hỗ trợ nếu cần"]
```

#### Tổng Quan Hệ Thống

```mermaid
flowchart LR
  User["Người dùng yếu thế\nweb/app ưu tiên giọng nói"] --> RiderUI["Giao diện người dùng\nnút nói, draft, đọc lại, theo dõi"]
  RiderUI --> Server["FastAPI Python backend"]
  DriverUI["Bảng tài xế demo"] --> Server
  AdminUI["Bảng quản trị demo"] --> Server

  Server --> Auth["Xác thực/RBAC\nbackend session/JWT + policy"]
  Server --> VoiceSvc["Dịch vụ tương tác giọng nói\nSTT + validate proposal AI"]
  Server --> BookingSvc["Dịch vụ BookingDraft\nnguồn sự thật trước xác nhận"]
  Server --> TripSvc["Dịch vụ Trip / State Machine\nvòng đời chuyến giả lập"]
  Server --> GeoSvc["Dịch vụ geocoding\nchuẩn hóa 2-3 lựa chọn"]
  Server --> Audit["Audit/Event Log"]

  VoiceSvc --> STT["OpenAI STT\nadapter phía server"]
  VoiceSvc --> LLM["OpenAI Responses\ntool proposal có cấu trúc"]
  GeoSvc --> GeoProvider["Nhà cung cấp geocoding\ntra cứu thật trong vùng demo"]
  BookingSvc --> DB["PostgreSQL"]
  TripSvc --> DB
  Auth --> DB
  Audit --> DB

  RiderUI -. "SpeechSynthesis của trình duyệt\nđọc lại dự phòng" .-> TTS["TTS trình duyệt"]
```

#### Pipeline Đặt Xe Bằng Giọng Nói

```mermaid
sequenceDiagram
  participant U as Người dùng
  participant UI as Giao diện người dùng
  participant VS as Dịch vụ giọng nói
  participant AI as Nhà cung cấp STT/LLM
  participant BS as Dịch vụ BookingDraft
  participant GS as Dịch vụ geocoding
  participant TS as Dịch vụ Trip

  U->>UI: Nói yêu cầu đặt xe tiếng Việt
  UI->>VS: Gửi audio + draft/session context
  VS->>AI: STT phía server
  AI-->>VS: Transcript
  VS->>AI: Yêu cầu tool proposal có cấu trúc
  AI-->>VS: VoiceToolProposal
  VS->>VS: Validate schema, whitelist, quyền, trạng thái draft
  alt Thiếu hoặc mơ hồ địa chỉ
    VS->>GS: Lookup/normalize geocode choices
    GS-->>VS: 2-3 choices hoặc cần hỏi lại
    VS-->>UI: Câu hỏi lại/lựa chọn + nội dung đọc lại
    UI-->>U: Đọc/hiển thị lựa chọn
  else Draft đủ thông tin
    VS->>BS: Cập nhật BookingDraft / chuẩn bị đọc lại
    BS-->>VS: Draft mới nhất
    VS-->>UI: Nội dung đọc lại + chờ xác nhận
    UI-->>U: Đọc lại điểm đón, điểm đến, xe/tài xế giả lập
  end
  U->>UI: Xác nhận rõ ràng
  UI->>VS: Input/proposal xác nhận
  VS->>VS: Validate xác nhận + draft mới nhất + readback
  VS->>TS: confirmTripFromDraft
  TS-->>UI: Trip giả lập đã tạo
```

#### Luồng Validate AI Tool Proposal

```mermaid
flowchart TD
  A["Transcript + ngữ cảnh"] --> B["LLM trả về VoiceToolProposal"]
  B --> C{"Schema hợp lệ?"}
  C -- "Không" --> R1["Từ chối: hỏi lại/dự phòng\nkhông cập nhật draft"]
  C -- "Có" --> D{"Proposal thuộc whitelist safe?"}
  D -- "Không" --> R2["Từ chối: không hỗ trợ/bị chặn\nghi log guardrail"]
  D -- "Có" --> E{"User/session có quyền?"}
  E -- "Không" --> R3["Từ chối: UNAUTHORIZED/FORBIDDEN"]
  E -- "Có" --> F{"Draft/trip state cho phép?"}
  F -- "Không" --> R4["Từ chối: draft cũ hoặc state không hợp lệ"]
  F -- "Có" --> G{"Cần geocode?"}
  G -- "Có" --> H["Server gọi GeocodingService\nnormalize choices"]
  H --> I{"Rõ hay mơ hồ?"}
  I -- "Mơ hồ/thiếu" --> R5["Trả về yêu cầu làm rõ\n2-3 lựa chọn hoặc hỏi lại"]
  I -- "Rõ" --> J["Thực thi command được phép\ncập nhật draft/chọn địa chỉ/chuẩn bị đọc lại"]
  G -- "Không" --> J
  J --> K["Lưu thay đổi hợp lệ/audit\ntrả trạng thái UI/voice tiếp theo"]

  B -. "Không bao giờ trực tiếp" .-> X["confirmTripFromDraft/changeTripState/resetDemoData"]
  X -. "bị chặn/có cổng kiểm soát riêng" .-> R2
```

#### Luồng Dự Phòng STT/TTS

```mermaid
flowchart TD
  A["Người dùng bắt đầu voice"] --> B{"Mic permission / capture OK?"}
  B -- "Không" --> M["Fallback nhập text/nút lớn\nfocus vào trường cần nhập"]
  B -- "Có" --> C["Gửi audio phía server"]
  C --> D{"STT thành công trong timeout?"}
  D -- "Không" --> M
  D -- "Có" --> E["Transcript tiếng Việt"]
  E --> F{"AI proposal OK?"}
  F -- "Không" --> P["Hỏi lại ngắn + nhập text dự phòng\nkhông tạo Trip"]
  F -- "Có" --> G["Server validate và cập nhật draft/choices/readback"]
  G --> H{"Cần readback?"}
  H -- "Chưa" --> N["Hiển thị bước tiếp theo\nhỏi lại/lựa chọn"]
  H -- "Có" --> I["Render nội dung đọc lại\nnguồn sự thật"]
  I --> J{"Browser TTS khả dụng?"}
  J -- "Có" --> K["Đọc readback bằng SpeechSynthesis"]
  J -- "Không" --> L["Đường screen reader/text\nkhông bỏ qua xác nhận"]
  K --> Q["Chờ xác nhận rõ ràng"]
  L --> Q
  Q --> R{"Xác nhận rõ?"}
  R -- "Không/không rõ" --> P
  R -- "Có" --> S["Server gọi confirmTripFromDraft\nsau guardrail"]
```

**Chính Sách Cập Nhật / Làm Mới Dữ Liệu:**

- v1 mặc định dùng refetch/revalidate ngay sau command.
- Tracking và driver dashboard có thể dùng polling nhẹ, khoảng 5-10 giây trong demo.
- Không dùng custom WebSocket trong v1.
- WebSocket/SSE hoặc cơ chế realtime tương đương được xem là lựa chọn sau nếu demo cần cảm giác cập nhật tức thời hơn; nếu bật, chỉ giới hạn cho `trips` và/hoặc `trip_state_events`.

**Giới Hạn Tần Suất / Chống Lạm Dụng:**

- Giới hạn tần suất các command tốn chi phí hoặc nhạy cảm:
  - voice processing
  - geocoding lookup
  - admin demo reset
  - repeated failed state transitions
- v1 có thể bắt đầu bằng rate limit server-side đơn giản theo user/session/IP tùy khả năng deploy.
- Khi bị giới hạn, trả `RATE_LIMITED` với thông báo dễ hiểu.

**Cách Ghi Tài Liệu API:**

- Không tạo public API ở v1.
- Contract nội bộ được ghi trong architecture/stories và được bảo vệ bằng test.
- Chỉ tạo OpenAPI/public developer API nếu sau này có yêu cầu tích hợp bên ngoài.

**Ca Kiểm Thử API Trọng Yếu:**

- `confirmTripFromDraft` không tạo trip nếu draft chưa có readback confirmation.
- Voice correction chỉ cập nhật draft và invalidate geocode choices cũ.
- Client gửi transition sai thì `changeTripState` trả `INVALID_STATE_TRANSITION`.
- User không thể gọi command trên trip của user khác.
- Driver không thể cập nhật trip không được gán.
- User thường không thể gọi `resetDemoData`.
- Provider geocoding lỗi thì UI nhận `PROVIDER_UNAVAILABLE` và có fallback nhập tay.
- Polling/refetch không tạo duplicate event hoặc duplicate trip.

### Kiến Trúc Frontend

**Chiến Lược Routing:** Frontend web có thể dùng Next.js App Router hoặc Vite React Router. Dù chọn framework nào, frontend chỉ quản lý route/UI, không chứa business logic chính.

Định hướng route groups:

```txt
apps/web/src/
  app/ hoặc routes/
    public/
    rider/
      booking/
      trips/
      history/
    driver/
      dashboard/
    admin/
      dashboard/
      users/
```

**Lý do:** User/Guest, Driver và Admin có authorization, layout, data access pattern và nhịp UX khác nhau. Route group phải phản ánh boundary đó. Guest và User có thể tái sử dụng UI booking, nhưng ownership khác nhau: Guest dùng `GuestSession`, User dùng authenticated identity.

**Frontend / Backend Boundary Rules:**

- Frontend page/layout đọc dữ liệu qua API backend Python, không đọc database trực tiếp.
- Browser components chỉ dùng cho interaction cần browser state:
  - voice capture
  - form input
  - modal/readback confirmation
  - map interaction
  - dashboard command buttons
  - polling/subscription nhẹ
- Không đưa domain rule vào component UI.
- Authorization phải chặn ở backend Python; frontend guard chỉ giúp UX.

**Module Organization:**

Dùng feature modules thay vì chỉ chia `components/*`.

```txt
features/
  booking/
    components/
    actions/
    queries/
    schemas/
    types/
  trip/
    components/
    actions/
    queries/
    schemas/
    types/
  voice/
    components/
    hooks/
    schemas/
    types/
    api-client.ts
  driver/
    components/
    actions/
    queries/
  admin/
    components/
    actions/
    queries/

components/
  ui/
  layout/

lib/
  api-client/
  auth-client/
  accessibility/
```

**Import Boundaries:**

- `apps/web` chỉ routing, layouts, UI composition, browser APIs và API client.
- `components/ui` chỉ chứa primitives/wrappers trình bày; không import backend/domain logic.
- `features/*` trong frontend có thể chứa UI, hooks, API calls và frontend types theo feature.
- `apps/api/app/domain/*` chứa invariant, transition rules và domain types.
- `apps/api/app/providers/*` chứa adapter STT, LLM, TTS/readback và geocoding.
- `apps/api/app/api/routes/*` là nơi expose FastAPI endpoints.
- Tránh để frontend `lib/utils.ts` hoặc backend `utils.py` phình thành nơi chứa business logic.

**Cách Quản Lý State:**

Không thêm Redux/Zustand trong v1 nếu chưa có vấn đề thật.

Nguồn sự thật:

- `BookingDraft`, `Trip`, `TripStateEvent`, role và ownership thuộc server/database.
- Frontend chỉ giữ interaction/projection state.

Client state hợp lệ:

- mic đang nghe hay không
- transcript tạm thời
- text input trước khi submit
- modal/readback đang mở
- loading/error UI
- selected tab/filter
- map viewport

Client không tự giữ domain state như nguồn sự thật:

- `trip.status`
- `bookingDraft.confirmed`
- `driverAvailability`
- quyền user/role

Nếu có optimistic UI, chỉ optimistic loading/disabled/pending state. Không optimistic transition domain quan trọng như `accepted`, `arrived`, `in_progress`, `completed` nếu server chưa trả kết quả persisted.

**Voice / Booking UX State Contract:**

Voice booking UI phải thể hiện rõ khác biệt giữa draft và trip thật.

Trạng thái hiển thị tối thiểu:

- `idle`
- `listening`
- `processing`
- `clarification_needed`
- `readback`
- `awaiting_confirmation`
- `failed`
- `cancelled`

Nhãn người dùng nên rõ nghĩa:

- "Đang soạn chuyến"
- "Đang đọc lại thông tin"
- "Chờ bạn xác nhận"
- "Đã đặt chuyến"

UI không dùng copy như "Đã xong" hoặc "Đã đặt" trước khi `Trip` thật sự được tạo. Voice UI không được là đường duy nhất; mỗi bước phải có cách thao tác bằng nút, form hoặc bàn phím.

**Stale Draft Protection:**

- `booking_drafts` nên có `updated_at` hoặc revision/version.
- Các mutation cập nhật draft cần kiểm tra version nếu cần để tránh ghi đè dữ liệu mới hơn.
- Trước `confirmTripFromDraft`, server phải xác nhận draft mới nhất vẫn hợp lệ, đã readback và chưa bị invalidated bởi correction/geocode change.
- UI không confirm Trip từ snapshot cũ trong client.

**Tracking / Dashboard Refresh Pattern:**

- Initial snapshot: frontend gọi API backend Python.
- Live updates: polling nhẹ 5-10 giây trong v1; WebSocket/SSE chỉ thêm sau nếu demo cần.
- Mutation: HTTP command tới FastAPI.
- State chính thức: đọc lại từ backend/database sau command.
- Driver/Admin dashboard gửi command/event; domain/server quyết định transition.

**Contract Khả Năng Tiếp Cận:**

- Mọi thông tin bản đồ phải có text equivalent: điểm đón/trả, lựa chọn geocode, ETA, trạng thái tài xế/chuyến.
- `aria-live` dùng cho thay đổi quan trọng nhưng không spam transcript streaming.
- Focus sau voice result đi tới readback/confirmation.
- Focus sau lỗi geocoding đi tới trường hoặc danh sách lựa chọn cần sửa.
- Focus sau khi tạo Trip đi tới trạng thái chuyến.
- Keyboard-only path phải hoàn tất được booking, chọn geocode, xác nhận, theo dõi chuyến.
- Driver commands phải có trạng thái hiện tại rõ và chống bấm nhầm ở transition quan trọng.

**Ca Kiểm Thử Frontend Trọng Yếu:**

- Keyboard-only hoàn tất booking từ nhập pickup/dropoff đến readback confirmation.
- Voice unavailable hoặc permission denied vẫn có full manual path.
- UI không hiển thị "Đã đặt chuyến" trước khi `Trip` được tạo.
- `aria-live` thông báo draft updated, confirmation required và trip status changed.
- Focus chuyển đúng sau readback, lỗi geocoding, confirmation và trip creation.
- Geocoding ambiguity có danh sách chọn được bằng keyboard.
- Screen reader không bị spam khi transcript thay đổi liên tục.
- Map không là nguồn sự thật duy nhất.
- Driver/Admin không thấy optimistic domain state nếu server reject transition.

### Hạ Tầng Và Triển Khai

**Chiến Lược Hosting:** Deploy backend Python/FastAPI và frontend web như hai artifact riêng. Database là PostgreSQL managed.

**Lý do:** Python backend là lõi sản phẩm nên cần môi trường chạy ASGI ổn định. Frontend có thể deploy lên Vercel/Netlify/Cloudflare Pages; backend có thể deploy lên Render/Railway/Fly.io/Azure App Service hoặc dịch vụ tương đương; database dùng managed PostgreSQL. Không tự host hạ tầng phức tạp trong v1.

**Làm Rõ Phạm Vi:**

- Đây là production cho MVP/demo, không phải hạ tầng production cho vận hành gọi xe thật.
- Không thiết kế real dispatch, payment, fleet matching, multi-region hoặc incident response phức tạp trong v1.
- Rủi ro chính của v1 là dữ liệu, quyền truy cập, chi phí provider, reset demo và khả năng debug khi demo lỗi; không phải scale lớn.

**Chiến Lược Môi Trường:**

Bắt buộc tách môi trường:

- `local`
- `demo` hoặc `staging`
- `production`

Quy tắc:

- PostgreSQL database riêng cho `demo/staging` và `production` nếu có thể.
- Frontend và backend environment variables tách theo environment.
- Preview deployments không trỏ vào production database hoặc production backend.
- Provider keys tách theo environment.
- Seed data riêng cho demo/staging.
- Production admin reset phải có guard cực rõ; mặc định demo reset chỉ chạy trên demo/staging hoặc dataset được đánh dấu demo.

Nếu chưa có database riêng cho staging/demo, architecture phải ghi nhận đó là rủi ro.

**Phân Loại Biến Môi Trường:**

Frontend-public env:

- `NEXT_PUBLIC_API_BASE_URL` hoặc biến tương đương cho API backend.

Backend-only env:

- `DATABASE_URL`
- auth/session signing secret
- geocoding provider API key nếu gọi server-side
- voice provider secrets
- admin reset secret/token nếu có
- provider quota/kill-switch config nếu có

Quy tắc bảo mật:

- Database URL, auth secret và provider secret không bao giờ vào frontend bundle.
- Module chứa privileged database/provider client phải nằm trong `apps/api`.
- Không import privileged backend module vào React components, client hooks hoặc shared utilities có thể chạy client-side.
- CI/build nên có kiểm tra để tránh secret bị đặt nhầm `NEXT_PUBLIC_*`.

**Ranh Giới Credential Đặc Quyền:**

- Mặc định mọi command chạy theo user/session hiện tại và qua service/domain checks.
- Credential đặc quyền chỉ dùng cho tác vụ thật sự cần quyền admin:
  - admin demo reset có guard
  - internal maintenance scripts
  - audit/event logging đặc biệt nếu cần
- Mỗi route/service dùng credential đặc quyền phải document lý do.
- Không dùng credential đặc quyền cho booking/trip command thông thường.

**Chiến Lược CI/CD:**

- Dùng GitHub repo + CI deploy frontend/backend theo môi trường.
- Production deploy chỉ từ protected branch.
- Preview deploy cho branch/PR, nhưng dùng preview/demo env an toàn.

Gate tối thiểu trước merge/deploy:

- backend lint/format/typecheck, ví dụ Ruff + mypy/pyright nếu dùng
- `pytest` cho domain/service/provider guardrails
- frontend lint/typecheck/build
- migration validation bằng Alembic
- auth/permission smoke tests cho API backend

Nếu test suite chưa đầy đủ, ưu tiên trước:

- Auth/permission boundaries
- `BookingDraft -> Trip` confirmation boundary
- invalid trip transition rejection
- admin reset chỉ ảnh hưởng demo records
- provider failure fallback

**Kỷ Luật Migration PostgreSQL/Alembic:**

- Alembic migrations đi cùng repo.
- Không chỉnh schema/auth policy thủ công trên dashboard rồi quên tạo migration.
- Mỗi thay đổi schema hoặc database function nhạy cảm về bảo mật phải có migration.
- Migration phải chạy được từ fresh database.
- Thay đổi permission/security-relevant database logic phải review như code bảo mật.
- Seed/reset script tách khỏi schema migration.
- Demo seed nên idempotent hoặc có reset sạch cho local/demo.
- Migration production không tự động chạy bừa nếu chưa có rollback/verification discipline.

**Chiến Lược Seed / Reset Demo:**

- Có demo seed script để khôi phục trạng thái đẹp trước buổi demo.
- Dữ liệu demo/simulated cần được đánh dấu rõ, ví dụ `is_demo`, `scenario_id`, `tenant_id` hoặc namespace tương đương.
- Admin reset không được xóa toàn bộ production data.
- Reset nên chạy qua server action/stored procedure có guard:
  - environment check
  - admin role check
  - allowlist demo dataset
  - transaction
  - audit log trước/sau
  - dry-run/count nếu khả thi
- Reset phải preserve auth/users thật trừ khi dataset demo nói rõ cần reset user demo.

**Chiến Lược Monitoring / Logging:**

v1 dùng structured audit/event logging vừa đủ, không chỉ `console.log`.

Event ưu tiên:

- `booking_draft_created`
- `booking_draft_updated`
- `readback_presented`
- `confirmation_accepted`
- `confirmation_rejected`
- `trip_confirmed`
- `trip_state_changed`
- `assistance_requested`
- `provider_failure`
- `unauthorized_attempt`
- `admin_reset_requested`
- `admin_reset_completed`
- `admin_reset_failed`

Event shape tối thiểu:

- `actor_user_id` hoặc guest/session id nếu phù hợp
- `actor_role`
- `entity_type`
- `entity_id`
- `action`
- `result`
- `reason` hoặc `error_code`
- `request_id`
- `environment`
- `created_at`
- `metadata` JSON giới hạn

Không lưu transcript/audio nhạy cảm nếu chưa có chính sách dữ liệu rõ.

**Giới Hạn Tần Suất / Kiểm Soát Chi Phí Provider:**

- Rate limit voice/geocoding là mặc định, không phải tùy chọn.
- Throttle theo user/session/IP tùy khả năng deploy.
- Geocoding có thể cache theo input/khu vực demo, nhưng correction flow vẫn phải invalidate lựa chọn cũ.
- Có fallback thủ công khi provider fail.
- Có kill switch/config để tắt voice/geocoding provider trong demo mode nếu provider lỗi hoặc quota gần hết.
- Khi rate limit hit, trả lỗi thân thiện và không spam retry.

**Hành Vi Khi Lỗi:**

- Geocoding timeout: cho user nhập/chọn lại địa chỉ; không confirm Trip với tọa độ/dữ liệu bắt buộc còn thiếu.
- Voice provider failure: fallback sang text/manual accessibility flow.
- Backend API hoặc PostgreSQL unavailable: hiển thị lỗi recoverable, không giả vờ booking thành công.
- Server Action double submit: confirmation phải idempotent hoặc chống tạo duplicate Trip.
- Preview deployment dùng sai env: có config guard hoặc banner môi trường nếu khả thi.
- Migration partial failure: deploy không được coi là thành công nếu migration/verification fail.

**Hoãn / Không Làm Trong v1:**

- Hàng đợi/worker cho đội xe.
- Hạ tầng điều phối chuyến thật.
- Hạ tầng thanh toán.
- Tự host database/server.
- Triển khai đa vùng.
- APM/tracing phân tán nâng cao.
- Event bus phức tạp.
- Quy trình phản ứng sự cố cấp production.

### Phân Tích Tác Động Quyết Định

**Thứ Tự Triển Khai:**

1. Scaffold `apps/api` bằng FastAPI/Python và `apps/web` bằng frontend web mỏng, nhưng app shell phải đặt entry point đặt xe bằng giọng nói làm đường sản phẩm chính.
2. Thiết lập ranh giới module tối thiểu cho `apps/api/app/domain`, `apps/api/app/providers`, `apps/api/app/api/routes`, `features/voice`, `features/booking`, `domain/booking`, `domain/trip-state-machine` và API client.
3. Tạo contract `VoiceToolProposal` bằng Pydantic, provider adapters cho STT/LLM/TTS/geocoding và validation/whitelist guardrails.
4. Tạo contract `BookingDraft`, cơ chế lưu draft, mô hình lựa chọn geocode, bảo vệ chống draft cũ và ranh giới `BookingDraft -> Trip` trước khi mở rộng dashboard.
5. Xây luồng nhập text/thao tác tay dự phòng dùng cùng đường draft/geocode/readback với voice để có baseline kiểm thử được.
6. Thêm geocoding trong khu vực demo, lựa chọn mơ hồ 2-3 địa điểm, luồng sửa sai và invalidation của geocode choices cũ.
7. Thêm readback/TTS bằng `SpeechSynthesis` của trình duyệt, guardrail xác nhận và `confirmTripFromDraft` chống tạo trùng.
8. Tạo auth/session/RBAC helpers trong backend Python và frontend route guards đủ bảo vệ rider/driver/admin, không để UI-only guard.
9. Tạo tracking/status/assistance phía rider dùng cùng boundary validate proposal cho truy vấn trạng thái bằng voice.
10. Chỉ sau khi voice-safe booking loop ổn, hoàn thiện driver/admin demo tối thiểu, demo seed/reset, audit events, CI/CD gates và deploy backend/frontend/database theo môi trường.

**Phụ Thuộc Giữa Các Thành Phần:**

- Luồng voice phía frontend phụ thuộc contract `BookingDraft`, adapter geocoding và boundary xác nhận.
- Dashboard Driver/Admin phụ thuộc cùng `trips` + `trip_state_events`, không có state mock riêng.
- Auth/RBAC phụ thuộc backend auth/session, `profiles.role` và Python permission helpers.
- Admin reset phụ thuộc demo data markers, migration/seed discipline và audit logging.
- Tích hợp provider phụ thuộc biến môi trường chỉ phía server, rate limit và UI dự phòng.
- Dự phòng STT/TTS/AI phụ thuộc text hiển thị, `aria-live`, quản lý focus và đường text/thao tác tay; không được coi provider voice thành công là điều kiện duy nhất để hoàn thành booking.
