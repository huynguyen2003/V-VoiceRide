# Product Brief: Trợ Lý Đặt Xe An Toàn (V-VoiceRide)

## Executive Summary

**Trợ Lý Đặt Xe An Toàn** là một responsive web app mobile-first cho phép người dùng đặt xe giả lập bằng giọng nói tiếng Việt, tập trung vào các nhóm khó thao tác app truyền thống như người lớn tuổi, người khiếm thị và người đang bận tay/mắt. Sản phẩm dùng STT, TTS và LLM để hiểu nhu cầu đặt xe, hỏi lại khi thông tin thiếu hoặc mơ hồ, cho phép sửa từng phần bằng giọng nói, yêu cầu xác nhận rõ trước khi đặt, và đọc thông tin xe/tài xế sau khi đặt.

Vấn đề không chỉ là "đặt xe nhanh hơn". Với nhóm người yếu thế, rủi ro thật nằm ở việc đặt sai điểm đến, chọn sai điểm đón, không biết sửa khi hệ thống hiểu sai, hoặc lên nhầm xe. Vì vậy concept AI-first của sản phẩm là: **LLM hiểu và sửa hội thoại; state machine giữ an toàn**. MVP không cần tích hợp dịch vụ đặt xe thật, nhưng phải chứng minh được trải nghiệm voice safety end-to-end từ lúc người dùng nói nhu cầu đến lúc họ có đủ thông tin để lên đúng xe.

MVP cần hoàn thành trong 4 tuần dưới dạng web/app hoàn chỉnh, deployed online có URL truy cập, có đăng nhập, phân quyền User/Admin, UI/UX hoàn chỉnh, quản lý user, và một luồng đặt xe giả lập đủ thuyết phục để đánh giá khả năng hỗ trợ người dùng.

## The Problem

App đặt xe hiện tại giả định người dùng có thể nhìn màn hình, nhập địa chỉ, đọc thông tin, chọn đúng điểm đón, hiểu trạng thái tài xế và tự sửa lỗi khi nhập sai. Giả định này tạo rào cản lớn cho:

- **Người lớn tuổi:** khó nhập địa chỉ, khó đọc thông tin nhỏ, dễ bối rối khi có nhiều lựa chọn.
- **Người khiếm thị:** không thể dựa vào màn hình làm kênh kiểm chứng chính.
- **Người đang lái xe hoặc bận tay/mắt:** cần thao tác ngắn, không gây mất tập trung.

Các pain point nghiêm trọng nhất là:

- Đặt sai điểm đến.
- Chọn sai điểm đón.
- Lên nhầm xe.
- Không biết sửa khi AI/app hiểu sai.

Nếu voice assistant chỉ nhận lệnh nhanh nhưng không xác nhận, không cho sửa từng phần, hoặc tự đoán khi thiếu thông tin, nó có thể làm vấn đề nguy hiểm hơn. Sản phẩm phải ưu tiên cảm giác kiểm soát và an toàn, không chỉ tối ưu tốc độ.

## The Solution

Trợ Lý Đặt Xe An Toàn cung cấp một luồng đặt xe bằng hội thoại tiếng Việt:

1. Người dùng nói nhu cầu đi lại tự nhiên.
2. Hệ thống chuyển giọng nói thành text và dùng LLM để hiểu intent, điểm đón, điểm đến, loại xe và yêu cầu sửa lỗi.
3. Hệ thống kiểm tra thông tin còn thiếu hoặc mơ hồ.
4. Nếu cần, hệ thống hỏi lại bằng câu ngắn, dễ hiểu.
5. Trước khi đặt, hệ thống đọc lại điểm đón, điểm đến và loại xe.
6. Chỉ khi người dùng nói **"xác nhận đặt xe"**, hệ thống mới tạo booking giả lập.
7. Sau booking, hệ thống đọc thông tin nhận diện xe/tài xế và tiếp tục hỗ trợ đến trạng thái "người dùng đã lên xe an toàn".

Với địa chỉ mơ hồ, MVP dùng geocoding API trong phạm vi Hà Nội để đề xuất tối đa 2-3 ứng viên, sau đó yêu cầu người dùng chọn/xác nhận bằng giọng nói.

## What Makes This Different

Điểm khác biệt của sản phẩm là định vị **safety-first voice booking**, không phải voice UI phụ trợ. Trợ lý không chỉ tạo booking, mà hỗ trợ cả hành trình từ ý định đi lại đến lúc lên đúng xe.

Các nguyên tắc khác biệt:

- **Ambiguous yes is not booking consent:** "ừ", "ok", "đúng rồi" không đủ để đặt xe; hệ thống hướng dẫn người dùng nói "xác nhận đặt xe".
- **Partial correction first:** người dùng có thể nói "không phải X, là Y", "đổi sang xe 4 chỗ", "điểm đón là cổng số 2" mà không phải đặt lại từ đầu.
- **Risk-based clarification:** hệ thống hỏi lại khi thông tin high-risk như điểm đón, điểm đến hoặc loại xe bị thiếu/mơ hồ/confidence thấp.
- **Door-to-car support:** success không dừng ở booking created; success là người dùng có đủ thông tin để lên đúng xe.

## Who This Serves

**Primary users**

- Người lớn tuổi cần đi bệnh viện, cơ quan hành chính, hoặc các điểm đến quen thuộc nhưng khó thao tác app.
- Người khiếm thị cần đặt xe và kiểm chứng thông tin bằng giọng nói thay vì màn hình.
- Người đang bận tay/mắt, cần thao tác ngắn và an toàn.

**Secondary users**

- Người chăm sóc/người thân muốn người dùng yếu thế tự di chuyển an toàn hơn.
- Admin vận hành demo, quản lý user và theo dõi booking giả lập.

## MVP Scope

**In scope**

- Responsive web app mobile-first, deployed online.
- Đăng ký/đăng nhập.
- Phân quyền User/Admin.
- Admin quản lý user và xem booking giả lập.
- Màn hình đặt xe bằng voice.
- Transcript hội thoại.
- STT tiếng Việt.
- TTS tiếng Việt.
- LLM hiểu điểm đón, điểm đến, loại xe và yêu cầu sửa lỗi.
- Hỏi lại khi thiếu hoặc mơ hồ.
- Sửa từng phần bằng giọng nói.
- Câu xác nhận bắt buộc: **"xác nhận đặt xe"**.
- Booking giả lập với tài xế, xe, biển số, màu xe, ETA.
- 5 trạng thái chuyến xe: đang tìm tài xế, đã có tài xế, tài xế đang đến, tài xế đã đến điểm đón, người dùng đã lên xe an toàn.
- Đọc lại thông tin xe/tài xế sau booking.
- Real geocoding API trong phạm vi Hà Nội.

**Out of scope**

- Gọi tài xế thật.
- Thanh toán.
- Tích hợp Grab/Be/Gojek thật.
- Mobile app native.
- Bản đồ realtime đầy đủ như app gọi xe thương mại.

## Success Criteria

MVP sẽ được đánh giá bằng một test set khoảng 20 scenarios tiếng Việt, bao gồm flow đặt xe bình thường, thiếu thông tin, sửa lỗi và địa chỉ mơ hồ/geocoding.

Ngưỡng thành công ban đầu:

- **Booking Completion Rate:** >= 80%.
- **Critical Error Rate:** 0% trong demo scenarios.
- **Correction Success Rate:** >= 70%.
- **STT Vietnamese Accuracy:** >= 85% với câu lệnh rõ trong môi trường ít ồn.
- **Time to Booking:** <= 90 giây cho flow bình thường.
- **User Trust/Satisfaction:** >= 4/5.

Critical error bao gồm đặt sai điểm đến/điểm đón hoặc tạo booking khi người dùng chưa nói "xác nhận đặt xe".

## Key Risks and Guardrails

- **STT nghe sai địa danh tiếng Việt:** dùng geocoding candidates, read-back và xác nhận.
- **LLM đoán bừa khi thiếu thông tin:** required slots do state machine kiểm soát; thiếu thông tin thì phải hỏi lại.
- **Người dùng sửa một phần nhưng hệ thống mất state cũ:** lưu booking state theo slot và chỉ cập nhật slot liên quan.
- **Demo chậm do nhiều API:** cache geocoding phổ biến, giới hạn số API calls, mock booking nhanh và có fallback nhập text/manual.

## Vision

Nếu MVP thành công, Trợ Lý Đặt Xe An Toàn có thể phát triển thành lớp trợ lý di chuyển dễ tiếp cận cho nhiều dịch vụ mobility, không chỉ đặt xe giả lập. Sản phẩm có thể mở rộng sang tích hợp gọi xe thật, hỗ trợ người chăm sóc, chia sẻ hành trình an toàn, cảnh báo lên nhầm xe, và các workflow di chuyển cho người yếu thế trong đô thị.

Tầm nhìn dài hạn là một trợ lý giọng nói tiếng Việt giúp người dùng yếu thế tự tin di chuyển độc lập hơn, với AI không chỉ "hiểu lời nói", mà còn biết khi nào phải hỏi lại để bảo vệ người dùng.
