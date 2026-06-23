# Đánh giá - các ca kiểm thử thủ công

Ngày chạy: 2026-06-18
Mô hình: OpenAI `gpt-4o-mini`
STT: Zipformer local
Nhà cung cấp vị trí: Vietmap
Môi trường: Ứng dụng FastAPI chạy local tại `http://127.0.0.1:8000`
Trạng thái: Đã thực hiện kiểm thử thủ công

Tệp này ghi lại các ca kiểm thử thủ công dùng để đánh giá luồng đặt xe bằng giọng nói/văn bản trong ứng dụng. Mỗi ca kiểm thử bao gồm đầu vào của người dùng, hành vi kỳ vọng, kết quả thực tế từ hệ thống và trạng thái đánh giá.

| #   | Loại kiểm thử                                       | Đầu vào / lượt tương tác của người dùng                                                                     | Hành vi kỳ vọng                                                                                                                                                       | Kết quả thực tế                                                                                                                                                                                                                  | Trạng thái |
| --- | --------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------- |
| 1   | Luồng chính                                         | `Toi muon dat xe may tu VinUni den Benh vien Bach Mai` → chọn ứng viên địa điểm nếu hệ thống yêu cầu → `ok` | Hệ thống trích xuất được điểm đón, điểm đến và loại xe; yêu cầu người dùng xác nhận lần cuối; chỉ tạo booking mock sau khi người dùng xác nhận rõ ràng.               | Bot yêu cầu người dùng xác nhận thông tin chuyến đi. Sau khi người dùng trả lời xác nhận `ok`, hệ thống tạo booking mock và trả về thông báo: `Booking mock da duoc tao. Ma booking: BK-XXXXXXXX... Trang thai: mock_confirmed.` | Đạt        |
| 2   | Thiếu thông tin                                     | `Dua toi den Bach Mai bang xe may`                                                                          | Hệ thống phát hiện thiếu điểm đón và hỏi lại người dùng về điểm đón. Không tạo booking.                                                                               | Bot hỏi lại người dùng: `Ban muon don o dau?`                                                                                                                                                                                    | Đạt        |
| 3   | Địa điểm mơ hồ                                      | `Toi muon di Bach Mai`                                                                                      | Hệ thống tìm kiếm các ứng viên địa điểm phù hợp và yêu cầu người dùng chọn đúng điểm đến.                                                                             | Bot hiển thị nhiều ứng viên địa điểm liên quan đến `Bach Mai` và hỏi người dùng: `Ban muon chon so may?`                                                                                                                         | Đạt        |
| 4   | Luồng ngoại lệ - chỉnh sửa sau khi từ chối xác nhận | Hoàn thành luồng đặt xe đến bước xác nhận → `khong` → `xe`                                                  | Hệ thống không tạo booking; hỏi người dùng muốn thay đổi thông tin nào; phân loại `xe` là thông tin liên quan đến loại xe và hỏi lại người dùng về loại xe mong muốn. | Sau khi người dùng trả lời `khong`, bot hỏi: `Ban muon thay doi thong tin nao...`. Khi người dùng nhập `xe`, bot hiểu đây là yêu cầu thay đổi loại xe và hỏi lại loại xe mong muốn.                                              | Đạt        |
| 5   | Luồng lỗi - chọn sai số thứ tự ứng viên địa điểm    | Kích hoạt danh sách ứng viên địa điểm → `99`                                                                | Hệ thống từ chối lựa chọn không hợp lệ hoặc yêu cầu người dùng chọn lại. Không bị lỗi chương trình và không tạo booking.                                              | Bot thông báo lựa chọn không hợp lệ hoặc yêu cầu người dùng chọn một số hợp lệ trong danh sách. Hệ thống không bị crash và không tạo booking.                                                                                    | Đạt        |

## Ghi chú đánh giá

- Các ca kiểm thử bao gồm một luồng chính, một luồng thiếu thông tin, một luồng xử lý địa điểm mơ hồ, một luồng ngoại lệ và một luồng lỗi.
- Booking mock chỉ được tạo sau khi người dùng xác nhận rõ ràng.
- Hệ thống không tạo booking trong các trường hợp thiếu thông tin, từ chối xác nhận hoặc chọn sai ứng viên địa điểm.
- Các kết quả trên được ghi nhận từ quá trình chạy ứng dụng FastAPI local tại `http://127.0.0.1:8000`.
- Nếu có ảnh chụp màn hình minh chứng, lưu tại thư mục `docs/eval-assets/` và liên kết trực tiếp vào bảng kiểm thử.
