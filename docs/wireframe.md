# Wireframe UI hiện tại: V-VoiceRide

Tài liệu này mô tả các màn hình đang được triển khai trong `src/web/`: trang auth, trang đặt xe của user và dashboard admin. Các màn driver app, guest trip tracking và reset demo data chưa có trong code hiện tại nên chỉ được ghi là ngoài scope.

## 1. Nguyên tắc UI

- FastAPI phục vụ các trang cùng origin: `/`, `/app`, `/admin`.
- Ưu tiên voice nhưng không bắt buộc voice: mọi bước đều có text fallback.
- Backend là nguồn sự thật cho trạng thái conversation; UI chỉ render context backend trả về.
- Confirmation là một lượt hội thoại có readback, không phải nút tạo booking ở client.
- Thông tin quan trọng luôn hiển thị bằng text trong chat log, tóm tắt chuyến đi và trạng thái booking.
- Dashboard admin chỉ hiển thị dữ liệu vận hành cần thiết, không hiển thị password hash, token, raw context hoặc raw audio.

## 2. Trang auth `/`

### Bố cục

```txt
+------------------------------------------------------------+
| V-VoiceRide                                  Auth + RBAC    |
| Đăng nhập để đặt xe mô phỏng bằng giọng nói.               |
+------------------------------------------------------------+
| Trạng thái trang: đã verify / lỗi verify / trống            |
+-------------------+-------------------+--------------------+
| Đăng nhập         | Đăng ký user      | Xác minh email     |
| Email             | Tên hiển thị      | Email              |
| Mật khẩu          | Email             | [Gửi lại xác minh] |
| [Đăng nhập]       | Mật khẩu          | Trạng thái         |
| Trạng thái        | [Đăng ký]         |                    |
|                   | Trạng thái        |                    |
+-------------------+-------------------+--------------------+
```

### Hành vi

- `auth.js` kiểm tra `/auth/me`; nếu đã login thì redirect theo role.
- Form đăng ký gọi `POST /auth/register`; tài khoản mới cần verify email trước khi login.
- Link verify gọi `GET /auth/verify?token=...` rồi redirect về `/` với query status.
- Login thành công lưu CSRF token vào `sessionStorage` và redirect `user -> /app`, `admin -> /admin`.
- Gửi lại verification email qua `POST /auth/resend-verification`.

## 3. Trang đặt xe của user `/app`

### Bố cục desktop

```txt
+------------------------------------------------------------+
| V-VoiceRide                              Tài khoản | Logout |
+------------------------------------------------------------+
| Chatbot đặt xe                            Trợ lý sẵn sàng   |
| [Chat mới]  Chọn đoạn chat: [lịch sử conversation]         |
|                                                            |
| Chat log                                                   |
|  Bạn: Đặt xe từ Mỹ Đình đến Bạch Mai bằng xe máy           |
|  Trợ lý: Mình sẽ đặt xe máy từ ... Bạn xác nhận...?        |
|                                                            |
| Trạng thái: Sẵn sàng ghi âm hoặc nhập tin nhắn.            |
|                                                            |
| [Nhập]                [ Ghi âm / Dừng ]          [Nghe lại]|
| Form nhập text chỉ hiện khi bấm "Nhập"                     |
+------------------------------------------------------------+
| Tóm tắt chuyến đi                                          |
| Điểm đón | Điểm đến | Loại xe | Xác nhận                  |
+------------------------------------------------------------+
| Booking                                                    |
| Chưa có booking hoặc mã booking + thông tin chuyến đi      |
+------------------------------------------------------------+
```

### Bố cục mobile

```txt
+--------------------------------------+
| V-VoiceRide                          |
| Tài khoản                            |
| [Đăng xuất]                          |
+--------------------------------------+
| Chatbot đặt xe                       |
| [Chat mới] [Chọn conversation]       |
|                                      |
| Chat log                             |
| Trạng thái                           |
|                                      |
| [Nhập]     [Ghi âm]     [Nghe lại]   |
| Hàng nhập text khi được mở           |
+--------------------------------------+
| Tóm tắt chuyến đi                    |
| Điểm đón / Điểm đến / Loại xe        |
| Xác nhận                             |
+--------------------------------------+
| Trạng thái booking                   |
+--------------------------------------+
```

### Trạng thái UI trong trang user

| Trạng thái | Nguồn dữ liệu | Hành động của user |
| --- | --- | --- |
| Chat mới | `crypto.randomUUID()` tạo client session id | Ghi âm hoặc nhập text |
| Đang ghi âm | `MediaRecorder` đang chạy | Bấm `Dừng` |
| Đang xử lý voice | Audio được chuyển base64 và gửi tới `/conversation/voice` | Chờ kết quả |
| Chế độ nhập text | `chatForm.hidden=false` | Gửi text tới `/conversation/chat` |
| Trợ lý trả lời | `ConversationReply.assistant_message` | Tiếp tục, xác nhận, từ chối hoặc sửa thông tin |
| Có TTS audio | `reply.tts_audio.audio_base64` tồn tại | Auto-play nếu browser cho phép; `Nghe lại` phát audio mới nhất |
| Mở conversation cũ | Load từ `/conversation/sessions` | Chọn conversation cũ và tiếp tục |

## 4. Lịch sử conversation

### UI đang triển khai

```txt
+------------------------------------------------------------+
| [Chat mới]  Chọn đoạn chat:                               |
|            [Chat mới                                      v]|
|             Đặt xe từ Mỹ Đình... · 08/07 18:20             |
|             Tôi muốn đi Bạch Mai... · 08/07 17:45          |
+------------------------------------------------------------+
```

### Hành vi

- `GET /conversation/sessions` chỉ trả conversation của current user.
- Backend dùng user turn đầu tiên làm title, rút gọn còn 48 ký tự.
- Chọn một session sẽ render lại messages và context từ response backend.
- Chọn `Chat mới` sẽ clear state UI local và dùng client UUID mới.

## 5. Xử lý địa điểm mơ hồ

UI hiện tại chưa render card riêng cho từng candidate. Danh sách candidate được trả trong message của trợ lý; user chọn bằng cách gửi số thứ tự hoặc nói rõ lại địa chỉ.

```txt
Trợ lý:
Mình tìm thấy vài điểm đến gần với "Bạch Mai":
1. Bệnh viện Bạch Mai, ...
2. Cổng Bệnh viện Bạch Mai, ...
3. ...
Bạn muốn chọn số mấy ạ?

User:
số 1
```

Hành vi backend:

- Vietmap search được dùng khi `MAP_PROVIDER=vietmap`.
- `LocationWorkflow` lấy tối đa 5 candidates.
- 0 candidate: trợ lý yêu cầu user cung cấp địa chỉ rõ hơn.
- 1 candidate: workflow có thể điền slot trực tiếp.
- Nhiều candidates: context chuyển sang `clarifying_location` với `pending_location`.
- Chỉ được chọn candidate khi `pending_location` tồn tại và số thứ tự nằm trong range.
- Refine query sẽ resolve lại cùng field đang pending.

## 6. Readback và confirmation

### UI hiện tại

```txt
Trợ lý:
Mình sẽ đặt xe máy từ Mỹ Đình đến Bạch Mai.
Bạn xác nhận giúp mình nhé?

Tóm tắt chuyến đi
  Điểm đón: Mỹ Đình
  Điểm đến: Bạch Mai
  Loại xe: xe máy
  Xác nhận: Chưa xác nhận

User:
xác nhận

Booking
  Mã booking: BK-XXXXXXXX
  Điểm đón: Mỹ Đình
  Điểm đến: Bạch Mai
  Loại xe: xe máy
  Trạng thái: confirmed
```

### Ghi chú an toàn

- UI không tạo booking trực tiếp.
- User xác nhận bằng voice/text; LLM chỉ đề xuất `confirm_booking`.
- Backend policy chỉ cho confirm khi state/revision hợp lệ.
- Khi draft thay đổi sau readback, `draft_revision` tăng và `confirmation_revision` bị clear.
- Booking được lưu trong `ConversationStore.save_reply()` sau khi context confirmed.

## 7. Dashboard admin `/admin`

### Bố cục

```txt
+------------------------------------------------------------+
| V-VoiceRide Admin                  Tài khoản | Refresh | Logout |
| Quản lý user, booking mô phỏng và audit log.              |
+------------------------------------------------------------+
| Trạng thái: Dashboard đã cập nhật.                         |
+------------------------------------------------------------+
| Users                                                      |
| Email | Tên | Role | Verified | Disabled | Created | Action |
| user@example.com | Lan | user | yes | no | ... | [Khóa]    |
| admin@example.com | Admin | admin | yes | no | ... | --      |
+------------------------------------------------------------+
| Bookings                                                   |
| Mã | User | Điểm đón | Điểm đến | Xe | Status | Created | Action |
| BK-12345678 | Lan (...) | ... | ... | xe máy | confirmed | [cancelled] [completed] |
+------------------------------------------------------------+
| Audit                                                      |
| Time | Actor | Action | Entity                              |
+------------------------------------------------------------+
```

### Hành vi

- `admin.js` kiểm tra `/auth/me`; role khác `admin` bị redirect.
- Dashboard load song song `/admin/users`, `/admin/bookings`, `/admin/audit-logs`.
- Admin chỉ khóa/mở khóa role `user`; role `admin` không có action trong bảng.
- Khi khóa user, backend revoke active sessions.
- Booking chỉ có action khi status đang là `confirmed`.
- Status update chỉ nhận `cancelled` hoặc `completed`; backend ghi audit log.

## 8. Độ phủ màn hình hiện tại

| Màn hình | Trạng thái trong code | File chính |
| --- | --- | --- |
| Auth/login/register/resend verify | Đã triển khai | `src/web/index.html`, `src/web/static/auth.js` |
| User voice/text booking | Đã triển khai | `src/web/app.html`, `src/web/static/app.js` |
| Conversation history selector | Đã triển khai | `src/api/conversation_routes.py`, `app.js` |
| Tóm tắt chuyến đi và trạng thái booking | Đã triển khai | `app.html`, `app.js` |
| Dashboard admin cho users/bookings/audit | Đã triển khai | `src/web/admin.html`, `src/web/static/admin.js` |
| Driver dashboard | Chưa triển khai | Ngoài scope MVP hiện tại |
| Guest trip tracking | Chưa triển khai | Ngoài scope MVP hiện tại |
| Admin reset demo data | Chưa triển khai | Ngoài scope MVP hiện tại |
| Map panel | Chưa triển khai | Location choices đang ở dạng text |

## 9. Luồng tổng quát

```mermaid
flowchart TD
  A["User mở /app"] --> B{"Chọn input mode"}
  B -->|"Voice"| C["Browser MediaRecorder"]
  B -->|"Text"| D["POST /conversation/chat"]
  C --> E["POST /conversation/voice"]
  E --> F["Backend STT"]
  F --> G["Dialogue agent"]
  D --> G
  G --> H["Policy + workflow deterministic"]
  H --> I{"Thiếu hoặc mơ hồ dữ liệu?"}
  I -->|"Thiếu slot"| J["Trợ lý hỏi pickup/destination/vehicle"]
  I -->|"Địa điểm mơ hồ"| K["Trợ lý liệt kê candidates trong chat"]
  I -->|"Draft đã đủ"| L["Readback và chờ confirmation"]
  K --> G
  J --> G
  L --> M{"User xác nhận?"}
  M -->|"Không / sửa"| G
  M -->|"Có"| N["Lưu booking confirmed"]
  N --> O["Render trạng thái booking và hiện trong admin"]
```
