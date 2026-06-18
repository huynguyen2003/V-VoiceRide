# Low-Fidelity Wireframes: V-VoiceRide

## 1. Wireframe Principles

- Mobile-first for rider flow; single-column unless dashboard context requires density.
- Voice-first but never voice-only: every voice step has text/UI fallback.
- Confirmation/readback is the central safety moment; no Trip is created before explicit confirmation.
- Text equivalents are required for map/location/status information.
- Toasts are not used for safety-critical information; critical information stays in the main body.
- Browser TTS may read the confirmation, but visible text and screen-reader-compatible content remain the source of truth.

## 2. Rider Home / Voice Booking

### Mobile Low-Fi

```txt
┌────────────────────────────────────┐
│ V-VoiceRide             [Guest/User]│
├────────────────────────────────────┤
│ Demo notice                         │
│ "Chuyến xe giả lập cho demo."       │
│                                    │
│ Main prompt                         │
│ "Bạn muốn đi đâu?"                  │
│                                    │
│ Voice status area (aria-live)       │
│ [Rảnh / Đang nghe / Đang xử lý /   │
│  Cần xác nhận / Lỗi-dự phòng]       │
│                                    │
│              ┌────────┐            │
│              │  Mic   │            │
│              │  96px+ │            │
│              └────────┘            │
│        "Bắt đầu nói"                │
│                                    │
│ Fallback input                      │
│ Label: "Nhập điểm đến"              │
│ [______________________________]    │
│ [Tiếp tục]                          │
│                                    │
│ Current draft summary               │
│ Điểm đón: cần bổ sung / vị trí hiện │
│ Điểm đến: chưa có                   │
│                                    │
│ Secondary actions                   │
│ [Dùng vị trí hiện tại] [Nhập điểm đón]│
└────────────────────────────────────┘
```

### Desktop Low-Fi

```txt
┌────────────────────────────────────────────────────────────┐
│ V-VoiceRide                              [User] [History]  │
├────────────────────────────────────────────────────────────┤
│ ┌────────────────────────────┐ ┌─────────────────────────┐ │
│ │ Main booking column         │ │ Optional map/text panel │ │
│ │ "Bạn muốn đi đâu?"          │ │                         │ │
│ │ Voice status (aria-live)    │ │ Điểm đón text           │ │
│ │                             │ │ Điểm đến text           │ │
│ │         [ Mic 96px+ ]       │ │ Map is supporting only  │ │
│ │         "Bắt đầu nói"       │ │                         │ │
│ │                             │ │                         │ │
│ │ Fallback input              │ └─────────────────────────┘ │
│ │ Draft summary               │                             │
│ └────────────────────────────┘                             │
└────────────────────────────────────────────────────────────┘
```

### States

| State | Primary content | User action |
|---|---|---|
| Rảnh | Prompt and mic button | Start voice or type |
| Đang nghe | Listening status, stop option | Stop/cancel |
| Đang xử lý | Processing text, disabled duplicate submit | Wait or cancel if available |
| Lỗi/dự phòng | Friendly error and fallback input | Type manually |
| Cần xác nhận | Route to confirmation card | Confirm/edit/cancel |

## 3. Ambiguous Location Choice

### Mobile Low-Fi

```txt
┌────────────────────────────────────┐
│ Chọn địa điểm                      │
├────────────────────────────────────┤
│ Voice status (aria-live)            │
│ "Tôi tìm thấy 3 địa điểm."          │
│                                    │
│ Instruction                         │
│ "Bạn chọn số mấy?"                  │
│                                    │
│ ┌────────────────────────────────┐ │
│ │ 1                              │ │
│ │ Bệnh viện Chợ Rẫy              │ │
│ │ 201B Nguyễn Chí Thanh, Q.5      │ │
│ │ [Chọn số 1]                    │ │
│ └────────────────────────────────┘ │
│ ┌────────────────────────────────┐ │
│ │ 2                              │ │
│ │ Cổng phụ Bệnh viện Chợ Rẫy      │ │
│ │ Thuận Kiều, Q.5                │ │
│ │ [Chọn số 2]                    │ │
│ └────────────────────────────────┘ │
│ ┌────────────────────────────────┐ │
│ │ 3                              │ │
│ │ Khu khám bệnh Chợ Rẫy           │ │
│ │ Q.5                            │ │
│ │ [Chọn số 3]                    │ │
│ └────────────────────────────────┘ │
│                                    │
│ [Nói lại địa chỉ] [Nhập bằng chữ]  │
└────────────────────────────────────┘
```

### Behavior Notes

- Present maximum 3 choices.
- Each item has a large number, name, and distinguishing detail.
- Voice commands like "số một", "số hai", "chọn lại" map to the same UI action.
- This is not an error state; it is a controlled choice state.

## 4. Readback / Confirmation Card

### Mobile Low-Fi

```txt
┌────────────────────────────────────┐
│ Xác nhận chuyến đi                 │
├────────────────────────────────────┤
│ Demo notice                         │
│ "Đây là chuyến xe giả lập cho demo."│
│                                    │
│ Voice/readback status (aria-live)   │
│ "Đang đọc lại thông tin..."         │
│                                    │
│ ┌────────────────────────────────┐ │
│ │ Tóm tắt chuyến đi              │ │
│ │                                │ │
│ │ Điểm đón                       │ │
│ │ 123 Lê Lợi, Quận 1             │ │
│ │                                │ │
│ │ Điểm đến                       │ │
│ │ Bệnh viện Chợ Rẫy, Quận 5      │ │
│ │                                │ │
│ │ Tài xế giả lập                 │ │
│ │ Anh Minh - Toyota Vios          │ │
│ │ Biển số: 51A-123.45            │ │
│ │                                │ │
│ │ ETA/giá: nếu được cấu hình      │ │
│ └────────────────────────────────┘ │
│                                    │
│ [Xác nhận đặt chuyến]              │
│ [Sửa điểm đón] [Sửa điểm đến]      │
│ [Hủy]                              │
└────────────────────────────────────┘
```

### Safety Notes

- Main action is explicit: "Xác nhận đặt chuyến".
- Edit actions return to draft update and require readback again.
- If `SpeechSynthesis` fails, the card remains usable via text/screen reader.
- Voice intent "xác nhận" is treated as untrusted proposal until server validates draft/readback state.

## 5. Trip Tracking

### Mobile Low-Fi

```txt
┌────────────────────────────────────┐
│ Theo dõi chuyến đi                 │
├────────────────────────────────────┤
│ Status pill                         │
│ [Tài xế đang đến]                   │
│                                    │
│ Voice/status query                  │
│ [Hỏi trạng thái bằng giọng nói]     │
│ [Cập nhật trạng thái]               │
│                                    │
│ ┌────────────────────────────────┐ │
│ │ Tài xế giả lập                 │ │
│ │ Anh Minh                       │ │
│ │ Toyota Vios - 51A-123.45       │ │
│ └────────────────────────────────┘ │
│                                    │
│ ┌────────────────────────────────┐ │
│ │ Chuyến đi                      │ │
│ │ Đón: 123 Lê Lợi, Q.1           │ │
│ │ Đến: Bệnh viện Chợ Rẫy, Q.5    │ │
│ └────────────────────────────────┘ │
│                                    │
│ Assistance                         │
│ [Tôi cần hỗ trợ lên xe]             │
│ Trạng thái hỗ trợ: chưa gửi         │
│                                    │
│ Text equivalent for map/status      │
│ "Không cần nhìn bản đồ để hiểu..."  │
└────────────────────────────────────┘
```

### Empty State

```txt
┌────────────────────────────────────┐
│ Theo dõi chuyến đi                 │
├────────────────────────────────────┤
│ Chưa có chuyến đang theo dõi.       │
│ [Quay lại đặt chuyến]               │
└────────────────────────────────────┘
```

## 6. Trip History

```txt
┌────────────────────────────────────┐
│ Lịch sử chuyến đi                  │
├────────────────────────────────────┤
│ Filter/Scope                        │
│ [Phiên hiện tại / Tài khoản của tôi]│
│                                    │
│ ┌────────────────────────────────┐ │
│ │ Bệnh viện Chợ Rẫy              │ │
│ │ Trạng thái: Hoàn tất            │ │
│ │ Tạo lúc: 09:30                  │ │
│ │ Demo trip                       │ │
│ │ [Xem chi tiết]                  │ │
│ └────────────────────────────────┘ │
│ ┌────────────────────────────────┐ │
│ │ Chưa có chuyến nào              │ │
│ │ [Đặt chuyến mới]                │ │
│ └────────────────────────────────┘ │
└────────────────────────────────────┘
```

## 7. Driver Dashboard

### Desktop Low-Fi

```txt
┌────────────────────────────────────────────────────────────┐
│ Driver Dashboard                              [Driver user]│
├────────────────────────────────────────────────────────────┤
│ ┌───────────────────────┐ ┌──────────────────────────────┐ │
│ │ Trip list              │ │ Selected trip detail          │ │
│ │                       │ │                              │ │
│ │ [Requested]            │ │ Rider / guest session         │ │
│ │ Đón: 123 Lê Lợi        │ │ Pickup / destination          │ │
│ │ Đến: Chợ Rẫy           │ │ Current status                │ │
│ │ [Xem]                  │ │                              │ │
│ │                       │ │ Actions                       │ │
│ │ [Accepted]             │ │ [Nhận chuyến]                 │ │
│ │ ...                    │ │ [Tài xế đang đến]             │ │
│ └───────────────────────┘ │ [Tài xế đã đến]               │ │
│                           │ [Đang di chuyển]              │ │
│                           │ [Hoàn tất]                    │ │
│                           │                              │ │
│                           │ Assistance request            │ │
│                           │ [Đã ghi nhận] [Đã hỗ trợ]     │ │
│                           └──────────────────────────────┘ │
└────────────────────────────────────────────────────────────┘
```

### Mobile Low-Fi

```txt
┌────────────────────────────────────┐
│ Dashboard tài xế                   │
├────────────────────────────────────┤
│ Trip card list                      │
│ ┌────────────────────────────────┐ │
│ │ Trạng thái: Đã yêu cầu          │ │
│ │ Đón: 123 Lê Lợi                │ │
│ │ Đến: Chợ Rẫy                   │ │
│ │ Hỗ trợ: Có / Không             │ │
│ │ [Xem chi tiết]                 │ │
│ └────────────────────────────────┘ │
└────────────────────────────────────┘
```

## 8. Admin Dashboard

### Desktop Low-Fi

```txt
┌────────────────────────────────────────────────────────────┐
│ Admin Dashboard                                [Admin user]│
├────────────────────────────────────────────────────────────┤
│ Tabs: [Users] [Roles] [Demo Data] [Trips]                  │
│                                                            │
│ Users tab                                                  │
│ ┌────────────────────────────────────────────────────────┐ │
│ │ Search users                                           │ │
│ │ [________________________] [Create demo user]          │ │
│ │                                                        │ │
│ │ Name        Role       Status       Actions            │ │
│ │ Lan         user       active       [Edit role]        │ │
│ │ Minh Driver driver     active       [Edit role]        │ │
│ │ Admin       admin      active       [Edit role]        │ │
│ └────────────────────────────────────────────────────────┘ │
│                                                            │
│ Demo Data tab                                              │
│ ┌────────────────────────────────────────────────────────┐ │
│ │ Demo readiness                                         │ │
│ │ Driver available: yes                                  │ │
│ │ Vehicles seeded: yes                                   │ │
│ │ Recent trips: 4                                        │ │
│ │                                                        │ │
│ │ Danger zone                                            │ │
│ │ [Preview reset] [Reset demo data]                      │ │
│ │ Warning: only demo records                             │ │
│ └────────────────────────────────────────────────────────┘ │
└────────────────────────────────────────────────────────────┘
```

## 9. Flow Map

```mermaid
flowchart TD
  A["Rider home"] --> B{"Voice available?"}
  B -->|"Yes"| C["Record short utterance"]
  B -->|"No / denied / failed"| D["Fallback text input"]
  C --> E["Server STT + structured intent"]
  D --> F["Create or update BookingDraft"]
  E --> F
  F --> G{"Location clear?"}
  G -->|"Ambiguous"| H["Choice list, max 3"]
  H --> F
  G -->|"Clear"| I["Readback / confirmation card"]
  I --> J{"User confirms?"}
  J -->|"Edit pickup/destination"| F
  J -->|"Cancel"| A
  J -->|"Confirm"| K["confirmTripFromDraft"]
  K --> L["Trip tracking"]
  L --> M["Ask status / request assistance"]
  M --> N["Driver dashboard sees trip/request"]
```

## 10. Screen Coverage

| Surface | Wireframe coverage | Notes |
|---|---:|---|
| Rider home / voice booking | Covered | Mobile and desktop |
| Ambiguous location choice | Covered | Mobile-first |
| Readback / confirmation | Covered | Safety-critical |
| Trip tracking | Covered | Includes assistance |
| Trip history | Covered | Minimal list |
| Driver dashboard | Covered | Desktop and mobile |
| Admin dashboard | Covered | Desktop-focused |

## 11. Open Wireframe Questions

1. Có cần map panel trên Rider Home trong v1 không, hay chỉ dùng text equivalent và geocoding choices?
2. ETA/giá có xuất hiện trong confirmation card không, hay để trống đến khi có deterministic demo rule?
3. Admin dashboard cần reset demo data ngay trong MVP hay chỉ readiness check?
4. Trip history cho guest có giữ sau refresh không hay chỉ trong phiên hiện tại?
5. Dashboard tài xế có cần detail page riêng, hay list + side panel là đủ cho demo?
