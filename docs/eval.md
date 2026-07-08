# Đánh giá - baseline kiểm thử thủ công

Tài liệu này ghi lại baseline các ca kiểm thử thủ công cho luồng đặt xe bằng voice/text. Nội dung đã được cập nhật theo implementation hiện tại: auth/RBAC, conversation state lưu backend, Vietmap candidate selection, STT/TTS provider và booking status `confirmed`.

- Lần chạy thủ công được ghi nhận: 2026-06-18
- Cập nhật tài liệu theo code hiện tại: 2026-07-08
- Mô hình dialogue mặc định: OpenAI `gpt-4o-mini`
- STT local thường dùng: Zipformer
- TTS local/container thường dùng: Piper; local `.env.example` mặc định `openai`
- Nhà cung cấp vị trí: Vietmap
- Môi trường tham chiếu: FastAPI local tại `http://127.0.0.1:8000`

## Các scenario baseline

| # | Loại kiểm thử | Đầu vào / tương tác | Hành vi kỳ vọng theo code hiện tại | Kết quả ghi nhận | Trạng thái |
| --- | --- | --- | --- | --- | --- |
| 1 | Luồng chính | `Toi muon dat xe may tu VinUni den Benh vien Bach Mai` → chọn ứng viên địa điểm nếu hệ thống yêu cầu → `ok` | Hệ thống trích xuất pickup, destination, vehicle type; đọc lại thông tin; chỉ tạo booking sau xác nhận rõ ràng. | Bot yêu cầu xác nhận thông tin chuyến đi. Sau khi user xác nhận, hệ thống tạo booking `BK-XXXXXXXX` với status `confirmed`. | Đạt |
| 2 | Thiếu thông tin | `Dua toi den Bach Mai bang xe may` | Hệ thống phát hiện thiếu pickup và hỏi lại. Không tạo booking. | Bot hỏi lại điểm đón. | Đạt |
| 3 | Địa điểm mơ hồ | `Toi muon di Bach Mai` | Nếu Vietmap trả nhiều candidates, backend chuyển state `clarifying_location`, liệt kê tối đa 5 candidates và chờ user chọn/refine. | Bot hiển thị nhiều ứng viên liên quan đến `Bach Mai` và hỏi user chọn số. | Đạt |
| 4 | Từ chối xác nhận rồi sửa | Hoàn thành đến bước readback → `khong` → `xe` | Không tạo booking; state chuyển sang chọn field cần sửa; hệ thống hỏi lại thông tin liên quan đến loại xe. | Bot hỏi user muốn thay đổi thông tin nào, sau đó hiểu `xe` là yêu cầu sửa loại xe. | Đạt |
| 5 | Chọn sai số candidate | Kích hoạt danh sách candidate → `99` | Selection ngoài range bị từ chối. Không crash, không cập nhật slot, không tạo booking. | Bot yêu cầu chọn lại một số hợp lệ trong danh sách. | Đạt |

## Kết quả benchmark local 2026-06-28

Benchmark local đo pipeline backend đặt xe bằng giọng nói ở mode `e2e_voice_piper`: voice input qua Zipformer STT, OpenAI dialogue/action extraction, Vietmap location resolving, DB context load/save và Piper TTS.

| Nhóm chỉ số | Kết quả ghi nhận |
| --- | --- |
| Scenario đo được | 18 / 20 scenario; 2 scenario skipped |
| Tổng turn | 63 turn: 34 real voice turn, 29 auto turn |
| Runtime error | 0 |
| STT success rate | 100% |
| TTS success rate | 100% |
| OpenAI error | 0 |
| Token usage missing | 0 turn |
| Map error rate | 0% |
| Full request E2E latency | Avg 4039 ms; P50 3668 ms; P95 6003 ms; P99 12536 ms |
| Zipformer STT latency | Avg 1965 ms; P50 1948 ms; P95 2107 ms |
| OpenAI latency | Avg 1026 ms; P50 919 ms; P95 1557 ms |
| Vietmap latency | Avg 259 ms; P50 215 ms; P95 437 ms |
| Piper TTS latency | Avg 1319 ms; P50 1720 ms; P95 2066 ms |
| DB context load | Avg 1 ms; P95 2 ms |
| DB save reply | Avg 16 ms; P95 21 ms |
| OpenAI token usage | 63 requests; 173,392 prompt tokens; 1,551 completion tokens; 174,943 total tokens; 157,696 cached tokens |

Kết luận ngắn: benchmark local không ghi nhận lỗi runtime, lỗi OpenAI, lỗi provider bản đồ hoặc lỗi STT/TTS trên các voice file hợp lệ. P95 full request khoảng 6 giây là baseline backend local chấp nhận được cho MVP; nếu tối ưu tiếp, ưu tiên quan sát STT/TTS latency và rút gọn prompt/context vì prompt tokens chiếm phần lớn tổng token usage.

Nguồn raw data:

- `eval/dialogue/results/2026-06-28_222822_e2e_voice_piper_summary.json`
- `eval/dialogue/results/2026-06-28_222822_e2e_voice_piper_latency_breakdown.json`
- `eval/dialogue/results/2026-06-28_222822_e2e_voice_piper_token_usage.json`

## Checklist regression hiện tại

Các test tự động nên tiếp tục bảo vệ những invariant sau:

- User chưa verify email không login được.
- User thường không truy cập được admin API.
- Admin không dùng được `/app`.
- Client không gửi `context`; backend load context theo current user và `session_id`.
- Booking không tồn tại trước confirmation.
- Readback set `confirmation_revision = draft_revision`.
- Sửa draft sau readback làm stale confirmation không còn hợp lệ.
- Voice transcript đi qua cùng state machine với text.
- Admin chỉ đổi booking từ `confirmed` sang `cancelled` hoặc `completed`.
- Mutation thiếu `X-CSRF-Token` bị reject.

## Ghi chú đánh giá

- Các kết quả thủ công trên là baseline, không thay thế `pytest`.
- Raw audio không được persist như domain record trong implementation hiện tại.
- Nếu cần bằng chứng hình ảnh, lưu tại `docs/eval-assets/` và liên kết trực tiếp vào bảng scenario.
- Khi thay đổi prompt, schema action, workflow location hoặc confirmation guard, nên chạy lại các scenario này cùng test suite.
