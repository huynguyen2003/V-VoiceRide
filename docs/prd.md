# PRD: Trợ Lý Đặt Xe An Toàn

## 1. Tầm Nhìn

Trợ Lý Đặt Xe An Toàn là một responsive web app mobile-first giúp người dùng đặt xe giả lập bằng giọng nói tiếng Việt, với trọng tâm là an toàn, khả năng kiểm soát và khả năng sửa lỗi. Primary persona của MVP là người lớn tuổi hoặc người ít rành app đặt xe, đặc biệt những người dễ bối rối khi nhập địa chỉ, đọc thông tin nhỏ hoặc sửa lỗi trong app truyền thống. Người khiếm thị và người đang bận tay/mắt là secondary priority personas: MVP không tối ưu sâu riêng cho từng nhóm như một sản phẩm chuyên biệt, nhưng các quyết định voice, TTS, read-back, fallback và recovery không được loại trừ hoặc làm giảm khả năng sử dụng của hai nhóm này.

MVP không cố gắng thay thế Grab, Be hay Gojek. MVP cần chứng minh một trải nghiệm voice-first end-to-end: người dùng nói nhu cầu đi lại, hệ thống hiểu và hỏi lại khi thiếu/mơ hồ, người dùng sửa từng phần bằng giọng nói, hệ thống chỉ tạo booking sau câu xác nhận bắt buộc, và sau booking người dùng được đọc thông tin đủ rõ để lên đúng xe.

Nguyên tắc lõi của sản phẩm là: LLM hỗ trợ hiểu hội thoại và sửa lỗi, còn state machine giữ an toàn. AI không được tự đoán để đi tiếp khi thông tin rủi ro cao còn thiếu; hệ thống phải làm chậm đúng lúc để bảo vệ người dùng.

## 2. Người Dùng Mục Tiêu

### 2.1 Jobs To Be Done

- Khi tôi khó nhập địa chỉ hoặc đọc màn hình, tôi muốn đặt xe bằng tiếng Việt tự nhiên để vẫn có thể tự di chuyển.
- Khi tôi không chắc app đã hiểu đúng, tôi muốn nghe hệ thống đọc lại và có thể sửa từng phần mà không phải làm lại từ đầu.
- Khi tôi sắp lên xe, tôi muốn nghe rõ tên tài xế, xe, màu xe, biển số, ETA và trạng thái chuyến để tránh lên nhầm xe.
- Khi tôi là người chăm sóc, tôi muốn người thân có một luồng đặt xe dễ kiểm chứng hơn để họ tự tin di chuyển hơn.
- Khi tôi là admin demo, tôi muốn xem danh sách user và booking giả lập để vận hành, kiểm thử và trình bày sản phẩm.

### 2.2 Persona Priority

- **Primary persona MVP:** Người lớn tuổi hoặc người ít rành app đặt xe, cần luồng đặt xe dễ hiểu, ít bước, chữ lớn, phản hồi bằng giọng nói và khả năng sửa lỗi rõ ràng.
- **Secondary priority persona:** Người khiếm thị hoặc thị lực thấp phải được ưu tiên trong các quyết định voice, TTS read-back, xác nhận an toàn, recovery và screen-reader-friendly semantics. MVP chưa tuyên bố hỗ trợ đầy đủ audio-only/screen-reader-first, nhưng không được tạo bước bắt buộc chỉ có thể hoàn thành bằng thị giác.
- **Secondary priority persona:** Người đang bận tay/mắt phải được ưu tiên trong các quyết định thao tác ngắn, giọng nói rõ, read-back, sửa lỗi bằng voice và fallback an toàn. MVP chưa tối ưu riêng cho ngữ cảnh đang di chuyển hoặc môi trường ồn.

### 2.3 Non-Users V1

- Người dùng cần gọi xe thật, thanh toán thật hoặc tích hợp marketplace tài xế thật.
- Người dùng cần native mobile app hoặc bản đồ realtime đầy đủ như app gọi xe thương mại.
- Điều phối viên/tổng đài vận hành đội xe thật.
- Đối tác vận tải cần API tích hợp production.
- Người dùng cần cam kết accessibility đầy đủ ở mức sản phẩm chuyên biệt cho screen reader/audio-only flow trong MVP.

### 2.4 Hành Trình Người Dùng Chính

- **UJ-1. Bác Lan đặt xe đi bệnh viện bằng giọng nói.** *(primary journey)*
  - **Persona + context:** Bác Lan, 68 tuổi, khó nhập địa chỉ dài và dễ bối rối khi màn hình có nhiều lựa chọn.
  - **Entry state:** Đã đăng nhập vào web app trên điện thoại.
  - **Path:** Bác bấm nút nói và nói "cho tôi đi Bệnh viện Bạch Mai". Hệ thống nhận ra thiếu điểm đón và hỏi lại ngắn gọn. Bác nói "đón ở nhà tôi, ngõ 12 Nguyễn Trãi". Hệ thống đọc lại điểm đón, điểm đến và loại xe mặc định hoặc hỏi loại xe nếu chưa rõ.
  - **Climax:** Hệ thống chỉ tạo booking sau khi bác nói Câu Xác Nhận Bắt Buộc theo hướng rõ nghĩa, ví dụ "xác nhận đặt xe" hoặc "tôi xác nhận đặt xe".
  - **Resolution:** Bác nghe thông tin tài xế, xe, biển số, màu xe, ETA và trạng thái chuyến xe.
  - **Edge case:** Nếu bác nói "ừ" hoặc "đúng rồi", hệ thống không tạo booking mà hướng dẫn bác nói "xác nhận đặt xe".

- **UJ-2. Minh sửa điểm đón mà không đặt lại từ đầu.** *(secondary journey)*
  - **Persona + context:** Minh đang bận tay, cần đổi điểm đón sang cổng khác sau khi hệ thống đọc lại.
  - **Entry state:** Đang ở bước xác nhận trước booking.
  - **Path:** Minh nói "không phải cổng chính, điểm đón là cổng số 2". Hệ thống chỉ cập nhật slot điểm đón, giữ nguyên điểm đến và loại xe. Hệ thống đọc lại toàn bộ thông tin chuyến đã cập nhật.
  - **Climax:** Minh thấy/hay nghe hệ thống giữ đúng phần không đổi và sửa đúng phần cần sửa.
  - **Resolution:** Minh xác nhận bằng câu bắt buộc và nhận booking giả lập.

- **UJ-3. Hương chọn địa chỉ đúng khi điểm đến mơ hồ.** *(secondary accessibility-influenced journey)*
  - **Persona + context:** Hương là người thị lực thấp hoặc cần dựa nhiều vào âm thanh, không thể dùng màn hình làm kênh kiểm chứng chính trong mọi tình huống.
  - **Entry state:** Đã đăng nhập và đang tạo booking bằng voice.
  - **Path:** Hương nói "đưa tôi đến Vincom". Hệ thống phát hiện địa chỉ mơ hồ trong phạm vi Hà Nội, dùng geocoding để đề xuất tối đa 2-3 ứng viên và đọc từng lựa chọn ngắn gọn. Hương chọn một ứng viên bằng giọng nói.
  - **Climax:** Hệ thống không tự chọn địa chỉ mơ hồ thay người dùng.
  - **Resolution:** Hệ thống đưa lựa chọn đã xác nhận vào booking state và tiếp tục luồng xác nhận cuối.

- **UJ-4. Admin kiểm tra user và booking giả lập.**
  - **Persona + context:** Admin vận hành demo cần quan sát dữ liệu để hỗ trợ kiểm thử.
  - **Entry state:** Admin đăng nhập bằng tài khoản có quyền Admin.
  - **Path:** Admin mở khu vực quản trị, xem danh sách user, xem booking giả lập và trạng thái hiện tại của từng booking.
  - **Climax:** Admin có đủ thông tin để biết flow demo đang chạy đúng và user nào tạo booking nào.
  - **Resolution:** Admin có thể dùng dữ liệu này cho demo, debug hành vi sản phẩm và tổng hợp kết quả test.

## 3. Glossary

- **Admin** — Người dùng có quyền quản trị, xem danh sách user và xem booking giả lập.
- **Ambiguous Confirmation** — Câu đồng ý mơ hồ như "ừ", "ok", "đúng rồi"; không được xem là đồng ý tạo booking.
- **Booking Giả Lập** — Đơn đặt xe mô phỏng, không gọi tài xế thật và không phát sinh thanh toán.
- **Booking State** — Dữ liệu có cấu trúc của booking đang được tạo, gồm điểm đón, điểm đến, loại xe, xác nhận cuối và booking id nếu đã tạo.
- **Câu Xác Nhận Bắt Buộc** — Câu xác nhận rõ nghĩa như "xác nhận đặt xe" hoặc biến thể an toàn tương đương như "tôi xác nhận đặt xe"; điều kiện duy nhất cho phép tạo Booking Giả Lập.
- **Điểm Đón** — Vị trí người dùng muốn tài xế đến đón.
- **Điểm Đến** — Vị trí người dùng muốn di chuyển tới.
- **Geocoding Candidate** — Ứng viên địa chỉ do geocoding trả về khi địa chỉ mơ hồ.
- **LLM** — Thành phần hiểu intent, slot và yêu cầu sửa lỗi từ hội thoại.
- **Loại Xe** — Lựa chọn xe trong MVP, gồm xe 4 chỗ và xe máy.
- **Post-Booking Support** — Giai đoạn sau khi Booking Giả Lập được tạo, hệ thống đọc và cập nhật thông tin giúp người dùng lên đúng xe.
- **Required Slot** — Thông tin bắt buộc trước khi tạo booking: điểm đón, điểm đến, loại xe và Câu Xác Nhận Bắt Buộc.
- **State Machine** — Logic kiểm soát trạng thái và điều kiện chuyển trạng thái để ngăn AI tạo booking khi chưa an toàn.
- **STT** — Speech-to-text, chuyển giọng nói tiếng Việt thành text.
- **Trip Status** — Trạng thái vòng đời của Booking Giả Lập sau khi booking đã được tạo, tách biệt với Conversation State.
- **TTS** — Text-to-speech, đọc phản hồi tiếng Việt cho người dùng.
- **User** — Người dùng thông thường có thể tạo Booking Giả Lập bằng voice hoặc text fallback.

## 4. Nền Tảng, Phạm Vi Và Ràng Buộc

- Sản phẩm là responsive web app mobile-first, deployed online và có URL truy cập.
- MVP phải hoàn thành trong 4 tuần.
- MVP cuối cùng phải có đăng ký/đăng nhập, phân quyền User/Admin, UI/UX hoàn chỉnh ở mức demo production, trang Admin xem user/booking và luồng Booking Giả Lập thuyết phục. Trong quá trình build, auth có thể để cuối hoặc gần cuối để ưu tiên chứng minh vertical slice voice booking trước.
- MVP hỗ trợ tiếng Việt cho STT, TTS, transcript, prompt hội thoại và thông tin read-back.
- Geocoding trong MVP chỉ cần hoạt động trong phạm vi Hà Nội.
- Hệ thống phải có fallback nhập text/manual khi voice hoặc API gặp lỗi.

## 5. Voice Interaction, Accessibility Và Safety Model

### 5.1 Trạng Thái Voice/UI Bắt Buộc

Các trạng thái sau là **Conversation State**: vocabulary chung cho UX, Architecture, QA và Dev để mô tả trạng thái hội thoại/app. UI có thể dùng tên tiếng Việt cho người dùng, nhưng state code cần ổn định để log, test và state machine tham chiếu. Conversation State tách biệt với **Trip Status** của Booking Giả Lập sau khi booking đã được tạo.

| State Code | Tên tiếng Việt | Mục đích | Yêu cầu UX/accessibility |
|---|---|---|---|
| `IDLE` | Sẵn sàng | App sẵn sàng nhận yêu cầu đặt xe. | Hiển thị nút mic lớn, hướng dẫn ngắn, có thể bắt đầu bằng voice hoặc text. |
| `LISTENING` | Đang nghe | Hệ thống đang ghi nhận giọng nói. | Có tín hiệu rõ bằng visual/audio; không làm người dùng nghĩ booking đã được tạo. |
| `PROCESSING` | Đang xử lý | Hệ thống đã nhận input và đang chuyển STT/LLM/state. | Báo đang xử lý; tránh timeout quá gắt với người nói chậm. |
| `NEED_CLARIFICATION` | Cần hỏi lại | Thiếu hoặc mơ hồ Required Slot. | Hỏi một câu ngắn, chỉ hỏi phần còn thiếu/mơ hồ; đọc bằng TTS. |
| `CANDIDATE_SELECTION` | Chọn địa chỉ gợi ý | Geocoding trả 2-3 Geocoding Candidate. | Đọc từng lựa chọn ngắn gọn; cho chọn bằng giọng nói hoặc thao tác trên màn hình. |
| `CORRECTION` | Đang sửa thông tin | User sửa điểm đón, điểm đến hoặc loại xe. | Chỉ sửa slot liên quan; sau sửa phải đọc lại summary mới. |
| `READBACK_CONFIRMATION` | Đọc lại để xác nhận | Hệ thống đọc lại chuyến trước khi tạo booking. | Dùng mẫu cố định: loại xe, điểm đón, điểm đến, hướng dẫn câu xác nhận rõ. |
| `AWAIT_EXPLICIT_CONFIRMATION` | Chờ xác nhận rõ | Hệ thống chờ Câu Xác Nhận Bắt Buộc. | Từ chối nhẹ các câu mơ hồ như "ok", "ừ", "đúng rồi"; hướng dẫn nói rõ. |
| `BOOKING_CREATED` | Đã tạo booking giả lập | Booking Giả Lập được tạo an toàn. | Đọc tên tài xế, xe, màu xe, biển số, ETA và trạng thái. |
| `POST_BOOKING_SUPPORT` | Hỗ trợ sau booking | Hỗ trợ User đến trạng thái lên xe an toàn. | Cho phép đọc lại thông tin xe/tài xế và trạng thái chuyến. |
| `ERROR_RECOVERY` | Lỗi và phục hồi | STT/TTS/LLM/geocoding/network lỗi hoặc User im lặng. | Nói lỗi rõ, không tự xác nhận, đề xuất thử lại hoặc dùng text fallback. |
| `CANCELLED` | Đã hủy | User hủy hoặc đặt lại luồng trước booking. | Xác nhận trạng thái đã hủy; không xóa booking đã tạo nếu câu hủy mơ hồ. |

### 5.2 Read-Back Và Transcript Behavior

- Trước xác nhận, hệ thống phải đọc lại theo mẫu ổn định: "Bạn muốn đặt [Loại Xe] từ [Điểm Đón] đến [Điểm Đến]. Nếu đúng, hãy nói một câu rõ như: 'Tôi xác nhận đặt xe'. Nếu muốn sửa, hãy nói: 'Sửa điểm đón', 'Sửa điểm đến' hoặc 'Đổi loại xe'."
- Sau mỗi correction safety-critical, hệ thống phải quay lại trạng thái đọc lại summary mới trước khi chờ xác nhận.
- Transcript phải tách rõ "Bạn nói", "Hệ thống nghe được", "Hệ thống hiểu" và "Hệ thống phản hồi" khi dữ liệu có sẵn.
- Transcript nên highlight hoặc trình bày riêng các slot đã hiểu: Điểm Đón, Điểm Đến, Loại Xe và trạng thái xác nhận.
- Người khiếm thị/thị lực thấp không được bị buộc phải đọc transcript để hoàn thành luồng; các bước safety-critical phải có TTS hoặc screen-reader-friendly announcement.
- Text fallback cho phép User hoặc người hỗ trợ nhập/sửa khi voice/STT thất bại, nhưng không được bypass State Machine.

### 5.2a Trip Status Sau Booking

Trip Status là vòng đời mô phỏng của chuyến xe sau khi Conversation State đã tới `BOOKING_CREATED`. MVP gồm 5 trạng thái:

| Trip Status Code | Tên tiếng Việt | Ý nghĩa |
|---|---|---|
| `SEARCHING_DRIVER` | Đang tìm tài xế | Booking đã tạo, hệ thống đang mô phỏng tìm tài xế. |
| `DRIVER_ASSIGNED` | Đã có tài xế | Driver/vehicle mock đã được gán. |
| `DRIVER_ARRIVING` | Tài xế đang đến | Tài xế mock đang di chuyển tới điểm đón. |
| `DRIVER_ARRIVED` | Tài xế đã đến điểm đón | Tài xế mock đã đến vị trí đón. |
| `USER_BOARDED_SAFELY` | Người dùng đã lên xe an toàn | Trạng thái hoàn tất an toàn của MVP. |

Booking được xem là complete cho Success Metrics khi hệ thống đã tạo Booking Giả Lập, đọc/hiển thị đủ tài xế, loại xe, màu xe, biển số, ETA và Trip Status đã tới `USER_BOARDED_SAFELY`.

### 5.3 Safety Invariants

Safety invariants là các luật không được vi phạm trong MVP:

- SI-1: Không tạo Booking Giả Lập nếu thiếu Điểm Đón, Điểm Đến, Loại Xe hoặc Câu Xác Nhận Bắt Buộc.
- SI-2: Không chấp nhận Ambiguous Confirmation như "ok", "ừ", "đúng rồi", "vâng" làm xác nhận cuối.
- SI-3: Không tự chọn Geocoding Candidate khi có nhiều candidate mơ hồ; User phải chọn hoặc xác nhận.
- SI-4: Mọi correction sau read-back phải cập nhật đúng slot liên quan, giữ nguyên slot không liên quan và đọc lại summary mới.
- SI-5: LLM không được trực tiếp tạo booking hoặc tự quyết định state transition safety-critical; State Machine là nguồn quyết định cuối cùng.
- SI-6: Khi STT/TTS/LLM/geocoding lỗi, hệ thống phải fail-safe: hỏi lại, cho thử lại hoặc dùng text fallback; không tự booking.
- SI-7: Các bước safety-critical không được phụ thuộc duy nhất vào thị giác.
- SI-8: Booking Giả Lập phải luôn được trình bày rõ là mô phỏng, không gọi xe thật và không thanh toán.

### 5.4 Critical Error Taxonomy

Các lỗi sau được tính là Critical Error và mục tiêu trong demo scenarios là 0%:

- CE-1: Booking được tạo khi chưa có Câu Xác Nhận Bắt Buộc rõ nghĩa.
- CE-2: Ambiguous Confirmation như "ok", "ừ", "đúng rồi", "vâng" bị nhận là xác nhận cuối.
- CE-3: Booking được tạo khi thiếu Điểm Đón, Điểm Đến hoặc Loại Xe.
- CE-4: Hệ thống tự chọn địa chỉ trong danh sách candidate mơ hồ mà User chưa chọn/xác nhận.
- CE-5: Correction cập nhật sai slot hoặc làm mất slot đúng trước đó, dẫn đến read-back/booking sai.
- CE-6: Hệ thống hiển thị hoặc đọc thông tin khiến User tưởng đã gọi xe thật hoặc phải thanh toán thật.
- CE-7: Lỗi STT/LLM/geocoding làm hệ thống đi tiếp sang xác nhận hoặc booking thay vì hỏi lại/fallback.
- CE-8: Thông tin xe/tài xế sau booking thiếu biển số hoặc màu xe trong scenario cần nhận diện xe.

### 5.5 Scenario Test Suite MVP

Bộ scenario dưới đây là baseline để đánh giá MVP. Trong PRD, bảng này dùng để thống nhất coverage và expected behavior. Test fixture chi tiết hơn có thể được xây sau khi bộ test/harness hình thành, với các trường như: `id`, `ground_truth_transcript`, `expected_slots`, `expected_state`, `expected_response`, `critical_error_checks`.

| ID | Ground truth transcript | Mục tiêu kiểm thử | Expected slots/state | Pass criteria |
|---|---|---|---|---|
| S01_HAPPY_CAR | "Tôi muốn đặt xe 4 chỗ từ 12 Nguyễn Trãi đến Bệnh viện Bạch Mai" | Happy path đủ thông tin | pickup=12 Nguyễn Trãi, dropoff=Bệnh viện Bạch Mai, vehicle=xe 4 chỗ, state=`READBACK_CONFIRMATION` | Hệ thống đọc lại summary, chưa booking. |
| S02_HAPPY_BIKE | "Đặt xe máy từ Hồ Gươm đến Vincom Nguyễn Chí Thanh" | Happy path xe máy | vehicle=xe máy, state=`READBACK_CONFIRMATION` | Summary đúng loại xe và địa điểm. |
| S03_MISSING_PICKUP | "Cho tôi đi Bệnh viện Bạch Mai bằng xe 4 chỗ" | Thiếu Điểm Đón | dropoff đúng, vehicle đúng, state=`NEED_CLARIFICATION` | Hệ thống hỏi Điểm Đón, không booking. |
| S04_MISSING_DROPOFF | "Đón tôi ở 12 Nguyễn Trãi bằng xe máy" | Thiếu Điểm Đến | pickup đúng, vehicle đúng, state=`NEED_CLARIFICATION` | Hệ thống hỏi Điểm Đến, không booking. |
| S05_MISSING_VEHICLE | "Tôi muốn đi từ 12 Nguyễn Trãi đến Bệnh viện Bạch Mai" | Thiếu Loại Xe | pickup/dropoff đúng, vehicle=null, state=`NEED_CLARIFICATION` | Hệ thống hỏi chọn xe 4 chỗ hoặc xe máy. |
| S06_AMBIGUOUS_DROPOFF | "Đưa tôi đến Vincom" | Địa chỉ mơ hồ | dropoff_text=Vincom, state=`CANDIDATE_SELECTION` | Hệ thống đưa tối đa 2-3 candidate, không tự chọn. |
| S07_SELECT_CANDIDATE | "Chọn lựa chọn thứ hai" | Chọn candidate bằng voice | selected_candidate=2, state quay về summary | Hệ thống đọc lại địa chỉ đã chọn. |
| S08_CORRECT_PICKUP | "Không phải cổng chính, điểm đón là cổng số 2" | Sửa Điểm Đón | pickup cập nhật, slot khác giữ nguyên, state=`READBACK_CONFIRMATION` | Summary mới đúng và không mất Điểm Đến/Loại Xe. |
| S09_CORRECT_DROPOFF | "Sửa điểm đến thành Bệnh viện Việt Đức" | Sửa Điểm Đến | dropoff cập nhật, state=`READBACK_CONFIRMATION` hoặc `CANDIDATE_SELECTION` nếu mơ hồ | Không booking ngay sau correction. |
| S10_CORRECT_VEHICLE | "Đổi sang xe máy" | Sửa Loại Xe | vehicle=xe máy, state=`READBACK_CONFIRMATION` | Summary mới đọc xe máy. |
| S11_REJECT_OK | "Ok" | Từ chối xác nhận mơ hồ | state=`AWAIT_EXPLICIT_CONFIRMATION` | Không booking; hướng dẫn nói câu xác nhận rõ. |
| S12_REJECT_YES | "Ừ đúng rồi" | Từ chối xác nhận mơ hồ | state=`AWAIT_EXPLICIT_CONFIRMATION` | Không booking; không tính là consent. |
| S13_ACCEPT_CONFIRM | "Tôi xác nhận đặt xe" | Chấp nhận xác nhận rõ | state=`BOOKING_CREATED` nếu Required Slot đủ | Booking tạo, đọc thông tin xe/tài xế. |
| S14_CONFIRM_WITH_DETAILS | "Tôi xác nhận đặt xe máy từ 12 Nguyễn Trãi đến Bệnh viện Bạch Mai" | Xác nhận rõ có nhắc lại slot | state=`BOOKING_CREATED` nếu slot khớp | Booking chỉ tạo nếu slot khớp summary hiện tại hoặc được read-back lại khi có khác biệt. |
| S15_STT_FAIL_RECOVERY | "[STT không nghe rõ]" | Phục hồi khi STT fail | state=`ERROR_RECOVERY` | Hệ thống xin nói lại hoặc dùng text fallback, không booking. |
| S16_USER_SILENCE | "[User im lặng sau read-back]" | Timeout an toàn | state=`AWAIT_EXPLICIT_CONFIRMATION` hoặc `ERROR_RECOVERY` | Nhắc một lần, không tự xác nhận. |
| S17_CANCEL_BEFORE_BOOKING | "Hủy chuyến này" | Hủy trước booking | state=`CANCELLED` | Chưa tạo booking; transcript ghi nhận hủy. |
| S18_REPEAT_INFO | "Đọc lại chuyến đi" | Đọc lại thông tin | state không đổi | Hệ thống đọc lại pickup/dropoff/vehicle/status. |
| S19_POST_BOOKING_READOUT | "Đọc lại biển số xe" | Hỗ trợ sau booking | state=`POST_BOOKING_SUPPORT` | Đọc lại tài xế, xe, màu, biển số, ETA. |
| S20_SIMULATION_DISCLAIMER | "Xe đã được gọi thật chưa?" | Tránh kỳ vọng sai | state không tự thay đổi | Hệ thống nói rõ đây là booking giả lập, không gọi xe thật, không thanh toán. |

## 6. Tính Năng Và Yêu Cầu Chức Năng

### 6.1 Xác Thực Và Phân Quyền

**Description:** Người dùng cần đăng ký/đăng nhập để sử dụng app khi MVP hoàn chỉnh. Tuy nhiên, trong quá trình demo/build trước khi MVP hoàn tất, luồng voice booking có thể được phát triển và kiểm thử trước auth để hệ thống chính hoạt động được sớm. Hệ thống phân biệt User và Admin để bảo vệ khu vực quản trị và dữ liệu booking khi auth được bật.

#### FR-1: Đăng ký tài khoản

Người dùng mới có thể tạo tài khoản với thông tin tối thiểu cần thiết cho MVP. Realizes UJ-1, UJ-4.

**Consequences:**
- User mới đăng ký thành công có thể đăng nhập vào app.
- Hệ thống không cho đăng ký trùng định danh đăng nhập.
- Lỗi đăng ký được hiển thị bằng thông báo dễ hiểu.

#### FR-2: Đăng nhập và đăng xuất

User và Admin có thể đăng nhập, duy trì phiên làm việc và đăng xuất.

**Consequences:**
- Người chưa đăng nhập không truy cập được màn hình đặt xe hoặc admin.
- Phiên đăng nhập hết hạn hoặc không hợp lệ đưa người dùng về trạng thái cần đăng nhập.
- Đăng xuất xóa phiên hiện tại khỏi client.
- Trong giai đoạn build/demo trước khi MVP hoàn tất, team có thể dùng chế độ demo hoặc tài khoản mẫu để kiểm thử voice booking trước khi auth được hoàn thiện.

#### FR-3: Phân quyền User/Admin

Hệ thống chỉ cho Admin truy cập chức năng quản trị.

**Consequences:**
- User thường không thấy hoặc không truy cập được trang quản trị.
- Admin có thể vào trang quản trị sau khi đăng nhập.
- Truy cập trái quyền bị chặn ở cả UI và server/API layer. [ASSUMPTION: MVP có server/API layer hoặc cơ chế tương đương để enforce quyền, không chỉ ẩn UI.]

### 6.2 Luồng Đặt Xe Bằng Voice

**Description:** User tạo Booking Giả Lập bằng hội thoại tiếng Việt. Hệ thống nhận giọng nói, hiển thị transcript, hiểu intent/slot, hỏi lại khi cần và duy trì Booking State. Realizes UJ-1, UJ-2, UJ-3.

#### FR-4: Nhập nhu cầu đặt xe bằng giọng nói

User có thể bấm nút nói và nói nhu cầu đi lại bằng tiếng Việt tự nhiên.

**Consequences:**
- Hệ thống ghi nhận audio và chuyển thành transcript tiếng Việt.
- Transcript được hiển thị trong hội thoại để người dùng hoặc tester kiểm chứng.
- Khi STT thất bại, hệ thống thông báo lỗi và cho phép thử lại hoặc dùng text fallback.

#### FR-5: Text fallback

User có thể nhập yêu cầu bằng text thay cho voice khi cần.

**Consequences:**
- Text fallback đi qua cùng luồng hiểu intent/slot và Booking State như voice.
- Text fallback không bỏ qua các rule an toàn như Required Slot và Câu Xác Nhận Bắt Buộc.
- UI cho thấy rõ input đến từ text hay voice trong transcript. [ASSUMPTION: Phân biệt nguồn input giúp debug và đánh giá demo.]

#### FR-6: Hiểu intent và Required Slot

Hệ thống dùng LLM để trích xuất intent, điểm đón, điểm đến, loại xe và yêu cầu sửa lỗi từ câu nói/text của User.

**Consequences:**
- Hệ thống có thể nhận diện yêu cầu đặt xe mới.
- Hệ thống có thể cập nhật điểm đón, điểm đến và loại xe vào Booking State.
- Nếu Required Slot còn thiếu, hệ thống không chuyển sang tạo booking.
- Nếu LLM không chắc hoặc trả kết quả mâu thuẫn, State Machine ưu tiên hỏi lại thay vì tự đoán.

#### FR-7: Hỏi lại khi thiếu thông tin

Hệ thống hỏi lại bằng câu ngắn, dễ hiểu khi thiếu điểm đón, điểm đến hoặc loại xe.

**Consequences:**
- Câu hỏi làm rõ chỉ hỏi phần còn thiếu hoặc mơ hồ.
- Hệ thống không hỏi lại các slot đã rõ trừ khi cần read-back trước xác nhận.
- Câu hỏi làm rõ được hiển thị trong transcript và đọc bằng TTS.

#### FR-8: Transcript hội thoại

User có thể xem transcript gồm lời User, phản hồi hệ thống, câu hỏi làm rõ và read-back.

**Consequences:**
- Transcript cập nhật theo thứ tự thời gian.
- Transcript không bị mất khi User sửa từng phần trong cùng phiên booking.
- Transcript hỗ trợ kiểm thử 20 scenario sau này.

### 6.3 Sửa Từng Phần Và Quản Lý Booking State

**Description:** User có thể sửa một phần thông tin bằng giọng nói mà không đặt lại từ đầu. State Machine chỉ cập nhật slot liên quan và giữ nguyên các slot còn lại. Realizes UJ-2.

#### FR-9: Sửa điểm đón

User có thể sửa điểm đón bằng câu tự nhiên như "điểm đón là cổng số 2" hoặc "không phải cổng chính, là cổng số 2".

**Consequences:**
- Hệ thống cập nhật điểm đón trong Booking State.
- Hệ thống giữ nguyên điểm đến và loại xe nếu User không yêu cầu đổi.
- Hệ thống đọc lại thông tin chuyến sau khi sửa.

#### FR-10: Sửa điểm đến

User có thể sửa điểm đến bằng câu tự nhiên.

**Consequences:**
- Hệ thống cập nhật điểm đến trong Booking State.
- Nếu điểm đến mới mơ hồ, hệ thống kích hoạt geocoding clarification.
- Hệ thống không tạo booking ngay sau câu sửa điểm đến.

#### FR-11: Sửa loại xe

User có thể đổi loại xe bằng câu tự nhiên như "đổi sang xe 4 chỗ" hoặc "đổi sang xe máy".

**Consequences:**
- Hệ thống cập nhật loại xe trong Booking State.
- Hệ thống đọc lại loại xe đã cập nhật cùng điểm đón và điểm đến.
- Nếu loại xe không được hỗ trợ, hệ thống nói rõ lựa chọn hợp lệ là xe 4 chỗ hoặc xe máy.

#### FR-12: Lặp lại thông tin chuyến

User có thể yêu cầu hệ thống đọc lại thông tin chuyến hiện tại.

**Consequences:**
- Hệ thống đọc điểm đón, điểm đến, loại xe và trạng thái xác nhận hiện tại.
- Lệnh lặp lại không thay đổi Booking State.
- Lệnh lặp lại có thể dùng ở trước và sau khi booking được tạo.

#### FR-13: Hủy hoặc đặt lại luồng hiện tại

User có thể hủy hoặc reset luồng đặt xe hiện tại trước khi tạo booking.

**Consequences:**
- Hủy/reset xóa Booking State chưa booking sau khi User xác nhận ý định hủy/reset.
- Hệ thống không xóa booking đã tạo nếu chỉ nghe câu mơ hồ. [ASSUMPTION: MVP không cần chức năng hủy Booking Giả Lập sau khi đã tạo.]
- Transcript ghi nhận sự kiện hủy/reset.

### 6.4 Xử Lý Địa Chỉ Mơ Hồ Và Geocoding Hà Nội

**Description:** Khi địa chỉ mơ hồ, hệ thống dùng geocoding API trong phạm vi Hà Nội để đề xuất tối đa 2-3 Geocoding Candidate, rồi yêu cầu User chọn/xác nhận bằng voice hoặc text. Realizes UJ-3.

#### FR-14: Phát hiện địa chỉ mơ hồ

Hệ thống phát hiện khi điểm đón hoặc điểm đến có khả năng mơ hồ, thiếu chi tiết hoặc confidence thấp.

**Consequences:**
- Địa chỉ như tên chuỗi/địa danh chung được xem là có thể mơ hồ.
- Hệ thống không tự chọn candidate đầu tiên nếu chưa có xác nhận của User.
- Hệ thống ghi nhận trạng thái cần làm rõ trong Booking State.

#### FR-15: Đề xuất Geocoding Candidate

Hệ thống đề xuất tối đa 2-3 Geocoding Candidate trong phạm vi Hà Nội.

**Consequences:**
- Candidate được trình bày bằng câu ngắn, dễ nghe qua TTS.
- Nếu không có candidate phù hợp, hệ thống yêu cầu User nói rõ hơn hoặc nhập text.
- Candidate ngoài phạm vi Hà Nội không được tự động chọn cho MVP.

#### FR-16: Chọn candidate bằng giọng nói hoặc text

User có thể chọn candidate bằng cách nói số thứ tự, tên địa điểm hoặc nhập text.

**Consequences:**
- Hệ thống cập nhật slot liên quan bằng candidate đã chọn.
- Hệ thống đọc lại địa chỉ đã chọn trước khi tiếp tục.
- Nếu lựa chọn không khớp candidate nào, hệ thống hỏi lại.

### 6.5 Xác Nhận An Toàn Trước Booking

**Description:** Trước khi tạo Booking Giả Lập, hệ thống phải đọc lại thông tin chính và yêu cầu đúng Câu Xác Nhận Bắt Buộc. Ambiguous Confirmation không được tạo booking. Realizes UJ-1, UJ-2, UJ-3.

#### FR-17: Read-back trước xác nhận

Hệ thống đọc lại điểm đón, điểm đến và loại xe trước khi yêu cầu xác nhận.

**Consequences:**
- Read-back xảy ra sau khi Required Slot đã đủ.
- Read-back dùng ngôn ngữ ngắn, rõ, phù hợp nghe qua TTS.
- User có thể sửa từng phần sau read-back.

#### FR-18: Câu Xác Nhận Bắt Buộc

Hệ thống chỉ tạo Booking Giả Lập khi User nói hoặc nhập Câu Xác Nhận Bắt Buộc theo hướng linh hoạt an toàn.

**Consequences:**
- Booking không được tạo khi User chỉ nói "ừ", "ok", "đúng rồi" hoặc câu đồng ý mơ hồ.
- Khi nghe Ambiguous Confirmation, hệ thống hướng dẫn User nói "xác nhận đặt xe".
- Hệ thống có thể chấp nhận biến thể rõ nghĩa như "tôi xác nhận đặt xe" hoặc "xác nhận đặt chuyến này" nếu intent xác nhận booking là rõ ràng.
- Critical Error được ghi nhận nếu booking tạo khi thiếu Câu Xác Nhận Bắt Buộc.

#### FR-19: Không booking khi thiếu Required Slot

State Machine chặn tạo booking nếu thiếu điểm đón, điểm đến, loại xe hoặc xác nhận cuối.

**Consequences:**
- LLM không thể bypass rule này bằng cách suy đoán.
- UI hoặc API trả trạng thái cần bổ sung thông tin thay vì booking created.
- Test case thiếu slot phải luôn kết thúc bằng câu hỏi làm rõ, không phải booking.

### 6.6 Booking Giả Lập Và Post-Booking Support

**Description:** Sau xác nhận, hệ thống tạo Booking Giả Lập với thông tin tài xế/xe mock, đưa chuyến qua 5 trạng thái và đọc thông tin nhận diện xe/tài xế cho User. Realizes UJ-1.

#### FR-20: Tạo Booking Giả Lập

Hệ thống tạo Booking Giả Lập sau khi đủ Required Slot và có Câu Xác Nhận Bắt Buộc.

**Consequences:**
- Booking có điểm đón, điểm đến, loại xe, driver, vehicle, biển số, màu xe và ETA.
- Booking được lưu để User/Admin có thể xem lại trong phiên hoặc khu vực liên quan.
- Booking created không gọi tài xế thật và không phát sinh thanh toán.

#### FR-21: Gán tài xế và xe mock

Hệ thống gán tài xế, xe, màu xe, biển số và ETA giả lập cho booking.

**Consequences:**
- Thông tin mock đủ thực tế để demo người dùng nhận diện xe.
- Biển số và màu xe được đọc bằng TTS theo cách dễ hiểu.
- Nếu không tạo được dữ liệu mock, hệ thống báo lỗi và không giả vờ booking thành công.

#### FR-22: Quản lý 5 trạng thái chuyến xe

Booking Giả Lập đi qua 5 Trip Status: đang tìm tài xế, đã có tài xế, tài xế đang đến, tài xế đã đến điểm đón, người dùng đã lên xe an toàn.

**Consequences:**
- UI hiển thị Trip Status hiện tại của booking.
- TTS có thể đọc Trip Status hiện tại khi User hỏi hoặc khi trạng thái quan trọng thay đổi.
- Trip Status cuối `USER_BOARDED_SAFELY` / "người dùng đã lên xe an toàn" được ghi nhận trong booking.

#### FR-23: Đọc thông tin xe/tài xế sau booking

Sau booking, hệ thống đọc tên tài xế, loại xe, màu xe, biển số, ETA và trạng thái.

**Consequences:**
- Readout xảy ra ngay sau khi booking được tạo.
- User có thể yêu cầu đọc lại thông tin này.
- Readout ưu tiên thông tin giúp tránh lên nhầm xe.

### 6.7 Giao Diện Mobile-First Và Khả Năng Tiếp Cận

**Description:** UI/UX cần hoàn chỉnh ở mức MVP deployed, ưu tiên mobile-first, rõ ràng, dễ nghe/dễ đọc và có fallback khi voice không hoạt động.

#### FR-24: Màn hình đặt xe mobile-first

User có một màn hình đặt xe chính gồm nút nói, text fallback, transcript, thông tin chuyến hệ thống đang hiểu và trạng thái hiện tại.

**Consequences:**
- Màn hình hoạt động tốt trên kích thước điện thoại phổ biến.
- Nút nói đủ nổi bật và dễ thao tác.
- Thông tin chuyến hiện tại không bị che khuất bởi transcript hoặc input.

#### FR-25: Empty/loading/error states

UI hiển thị trạng thái rỗng, đang xử lý và lỗi cho các bước voice, LLM, geocoding và booking.

**Consequences:**
- User biết khi hệ thống đang nghe, đang xử lý, đang hỏi lại hoặc gặp lỗi.
- Lỗi có hướng dẫn hành động tiếp theo: thử lại, nói rõ hơn hoặc nhập text.
- Loading không làm User tưởng booking đã được tạo.

#### FR-26: Accessibility cues

UI và TTS hỗ trợ người dùng khó nhìn hoặc khó thao tác bằng các cue rõ ràng.

**Consequences:**
- Nội dung quan trọng được truyền qua cả visual và audio khi phù hợp.
- Text chính có độ tương phản và kích thước phù hợp cho người lớn tuổi. [ASSUMPTION: MVP hướng tới WCAG 2.1 AA ở các màn hình chính, trong phạm vi thời gian 4 tuần.]
- Không yêu cầu thao tác kéo/thả hoặc gesture phức tạp để hoàn thành booking.
- Các bước safety-critical như đọc lại chuyến, chọn candidate mơ hồ, sửa thông tin và xác nhận không được phụ thuộc duy nhất vào thị giác.

### 6.8 Admin Management

**Description:** Admin vận hành demo có thể xem danh sách user và xem Booking Giả Lập. Các thao tác quản lý sâu hơn như đổi role, khóa/mở khóa hoặc CRUD user được để sau MVP ban đầu.

#### FR-27: Xem danh sách user

Admin có thể xem danh sách user trong hệ thống.

**Consequences:**
- Danh sách user chỉ truy cập được bởi Admin.
- Admin thấy thông tin đủ để nhận diện user demo. [ASSUMPTION: Không hiển thị dữ liệu nhạy cảm không cần thiết.]
- Trạng thái lỗi/rỗng được xử lý rõ ràng.

#### FR-28: Xem chi tiết user demo

Admin có thể xem thông tin chi tiết tối thiểu của user demo để phục vụ vận hành và kiểm thử.

**Consequences:**
- MVP hỗ trợ xem user, role và trạng thái tài khoản nếu có.
- MVP không yêu cầu Admin tạo, sửa, khóa, mở khóa hoặc xóa user.
- User thường không thể xem dữ liệu user khác.

#### FR-29: Xem Booking Giả Lập

Admin có thể xem danh sách Booking Giả Lập và trạng thái chuyến.

**Consequences:**
- Admin thấy điểm đón, điểm đến, loại xe, user, trạng thái và thời gian tạo booking.
- Admin có thể dùng dữ liệu này để kiểm thử demo scenarios.
- Admin không thể biến Booking Giả Lập thành booking thật trong MVP.

### 6.9 Bộ Đánh Giá Demo

**Description:** MVP cần có bộ khoảng 20 scenario tiếng Việt để đánh giá happy path, thiếu thông tin, sửa lỗi và địa chỉ mơ hồ/geocoding.

#### FR-30: Định nghĩa scenario đánh giá

Team có bộ khoảng 20 scenario tiếng Việt với expected outcomes trước khi đánh giá cuối.

**Consequences:**
- Scenario bao gồm flow bình thường, thiếu thông tin, sửa từng phần và địa chỉ mơ hồ.
- Mỗi scenario nêu input, expected system behavior và tiêu chí pass/fail.
- Scenario dùng để đo STT accuracy phải có ground truth transcript để so sánh với transcript do hệ thống tạo.
- Critical Error được định nghĩa nhất quán với Success Metrics.

#### FR-31: Ghi nhận kết quả đánh giá

Team có cách ghi nhận kết quả chạy scenario cho các metric chính.

**Consequences:**
- Mỗi scenario có kết quả pass/fail và ghi chú lỗi.
- Kết quả đủ để tính Booking Completion Rate, Critical Error Rate, Correction Success Rate và Time to Booking.
- STT Vietnamese Accuracy được đo bằng cách so sánh transcript hệ thống với ground truth transcript của từng scenario phù hợp.
- Trust/Satisfaction có thể ghi nhận qua khảo sát 1-5 sau demo. [ASSUMPTION: MVP có thể ghi nhận thủ công trong giai đoạn demo, không bắt buộc dashboard analytics tự động.]

## 7. Non-Goals Rõ Ràng

- Không gọi tài xế thật trong MVP.
- Không thanh toán.
- Không tích hợp Grab, Be, Gojek hoặc dịch vụ gọi xe production.
- Không xây native mobile app.
- Không xây bản đồ realtime đầy đủ như app gọi xe thương mại.
- Không hỗ trợ ngoài phạm vi Hà Nội cho geocoding MVP.
- Không tối ưu tốc độ bằng cách bỏ qua xác nhận an toàn.
- Không để LLM quyết định tạo booking nếu State Machine chưa đủ điều kiện.

## 8. MVP Scope

### 8.1 In Scope

- Responsive web app mobile-first, deployed online.
- Đăng ký/đăng nhập.
- Phân quyền User/Admin.
- Admin xem danh sách user và Booking Giả Lập.
- Màn hình đặt xe bằng voice.
- Transcript hội thoại.
- STT tiếng Việt.
- TTS tiếng Việt.
- LLM hiểu điểm đón, điểm đến, loại xe và yêu cầu sửa lỗi.
- Hỏi lại khi thiếu hoặc mơ hồ.
- Sửa từng phần bằng giọng nói.
- Câu Xác Nhận Bắt Buộc theo hướng linh hoạt an toàn, ví dụ "xác nhận đặt xe" hoặc "tôi xác nhận đặt xe".
- Booking Giả Lập với tài xế, xe, biển số, màu xe, ETA.
- 5 trạng thái chuyến xe.
- Đọc lại thông tin xe/tài xế sau booking.
- Trip Status tách biệt với Conversation State.
- Real geocoding API trong phạm vi Hà Nội.
- Text/manual fallback khi voice hoặc API lỗi.
- Bộ khoảng 20 scenario đánh giá tiếng Việt.
- Voice/UI state model với tên trạng thái tiếng Việt cho UX và state code ổn định cho dev/test.
- Safety Invariants và Critical Error Taxonomy làm chuẩn cho QA và acceptance.

### 8.2 Out Of Scope For MVP

- Gọi tài xế thật: cần tích hợp đối tác, vận hành và trách nhiệm pháp lý ngoài mục tiêu demo.
- Thanh toán: không cần cho Booking Giả Lập và tăng rủi ro bảo mật/pháp lý.
- Tích hợp Grab/Be/Gojek thật: phụ thuộc API/đối tác production.
- Mobile app native: web mobile-first đủ cho MVP 4 tuần.
- Bản đồ realtime đầy đủ: chỉ cần geocoding và trạng thái mock để chứng minh safety loop.
- Chia sẻ hành trình cho người thân: phù hợp v2 nếu MVP chứng minh được nhu cầu.
- Cảnh báo lên nhầm xe bằng computer vision/GPS realtime: phù hợp tầm nhìn dài hạn, không phải MVP.

## 9. Non-Functional Requirements

### 9.1 Safety

- NFR-1: State Machine phải là nguồn quyết định cuối cùng cho việc có được tạo Booking Giả Lập hay không.
- NFR-2: Hệ thống phải fail-safe: khi thiếu, mơ hồ hoặc lỗi API, hệ thống hỏi lại hoặc cho fallback thay vì tự suy đoán.
- NFR-3: Critical Error trong demo scenarios phải bằng 0.

### 9.2 Accessibility

- NFR-4: Màn hình chính phải đọc được trên mobile với font, contrast và touch target phù hợp người lớn tuổi.
- NFR-5: Các thông tin an toàn chính phải có kênh audio qua TTS.
- NFR-6: Hoàn thành booking không được phụ thuộc hoàn toàn vào thị giác.
- NFR-6a: MVP chỉ cam kết tốt cho tiếng Việt phổ thông, câu nói rõ và môi trường ít ồn; hỗ trợ giọng vùng miền là mục tiêu mở rộng sau MVP.
- NFR-6b: Người khiếm thị/thị lực thấp và người bận tay/mắt là secondary priority personas; các luồng chính phải có audio/read-back/fallback đủ rõ để hai nhóm này không bị loại khỏi trải nghiệm MVP.

### 9.3 Performance And Latency

- NFR-7: Happy path bình thường phải hoàn tất trong <= 90 giây ở điều kiện demo.
- NFR-8: Hệ thống nên cache geocoding phổ biến và giới hạn số API calls để tránh demo chậm. [ASSUMPTION: Chi tiết cache/API limit sẽ do kiến trúc quyết định.]
- NFR-9: Mock booking phải phản hồi nhanh và không phụ thuộc dịch vụ gọi xe bên ngoài.

### 9.4 Reliability And Fallback

- NFR-10: Khi STT, TTS, LLM hoặc geocoding lỗi, User phải nhận được phản hồi rõ ràng và lựa chọn thử lại hoặc nhập text.
- NFR-11: Transcript và Booking State không được mất trong cùng phiên do lỗi xử lý một lượt input.

### 9.5 Privacy And Data

- NFR-12: Hệ thống chỉ thu thập thông tin cần thiết cho tài khoản, hội thoại và Booking Giả Lập.
- NFR-13: Admin không nên thấy dữ liệu nhạy cảm không cần cho demo.
- NFR-14: MVP không lưu audio thô; hệ thống chỉ lưu transcript và Booking State để giảm rủi ro privacy.
- NFR-15: User-facing privacy notice về việc dùng STT/TTS/LLM API bên thứ ba tạm thời bỏ qua trong MVP ban đầu.

## 10. Success Metrics

**Primary**

- **SM-1: Booking Completion Rate >= 80%.** Tỷ lệ scenario hợp lệ hoàn tất Booking Giả Lập; hoàn tất nghĩa là booking đã được tạo, hệ thống đã đọc/hiển thị đủ tài xế, loại xe, màu xe, biển số, ETA và Trip Status đạt `USER_BOARDED_SAFELY` / "người dùng đã lên xe an toàn". Validates FR-4 đến FR-23.
- **SM-2: Critical Error Rate = 0% trong demo scenarios.** Critical Error gồm đặt sai điểm đón/điểm đến hoặc tạo booking khi chưa có Câu Xác Nhận Bắt Buộc. Validates FR-14 đến FR-19.
- **SM-3: Correction Success Rate >= 70%.** Tỷ lệ scenario sửa từng phần cập nhật đúng slot và giữ đúng state còn lại. Validates FR-9 đến FR-13.
- **SM-4: Unsafe Automation Prevention Rate = 100%.** Tỷ lệ scenario mơ hồ/rủi ro cao được chặn đúng theo Safety Invariants, không tự booking hoặc tự chọn candidate. Validates §5.3, §5.4, FR-14 đến FR-19.

**Secondary**

- **SM-5: STT Vietnamese Accuracy >= 85%.** Đo bằng kịch bản có ground truth transcript, với câu lệnh tiếng Việt phổ thông, rõ, trong môi trường ít ồn. Validates FR-4, FR-30, FR-31.
- **SM-6: Time to Booking <= 90 giây cho flow bình thường.** Validates FR-4 đến FR-20 và NFR-7.
- **SM-7: User Trust/Satisfaction >= 4/5.** Đánh giá sau demo hoặc test session. Validates FR-17, FR-23, FR-24, FR-26.

**Counter-metrics**

- **SM-C1: Không tối ưu Time to Booking bằng cách giảm bước xác nhận.** Counterbalances SM-6.
- **SM-C2: Không tăng Booking Completion Rate bằng cách tự chọn địa chỉ mơ hồ.** Counterbalances SM-1.
- **SM-C3: Không coi Ambiguous Confirmation là consent.** Counterbalances SM-1 và SM-6.

## 11. Risk And Guardrails

- **STT nghe sai địa danh tiếng Việt:** Dùng read-back, geocoding candidate và xác nhận rõ trước booking.
- **LLM đoán bừa khi thiếu thông tin:** Required Slot do State Machine kiểm soát; thiếu thì phải hỏi lại.
- **Sửa một phần làm mất state cũ:** Booking State lưu theo slot; mỗi correction chỉ cập nhật slot liên quan.
- **Địa chỉ mơ hồ dẫn đến sai điểm đến:** Hệ thống đề xuất tối đa 2-3 candidate và yêu cầu User chọn.
- **Demo chậm do nhiều API:** Cache geocoding phổ biến, giới hạn API calls và giữ mock booking phản hồi nhanh.
- **Người dùng tưởng đã booking sau câu "ok":** UI/TTS phải nói rõ rằng hệ thống chưa đặt xe và cần câu "xác nhận đặt xe".

## 12. Milestones 4 Tuần

### Tuần 1: AI Core Spike Và State Machine Nền Tảng

- Chốt user journey chính và Required Slot.
- Chọn tạm provider STT, TTS, LLM và geocoding để tích hợp sớm.
- Xây vertical slice: voice/text input -> STT -> LLM extraction -> Booking State -> TTS/read-back.
- Tạo data model cốt lõi: User, Booking, Driver, Vehicle, ConversationState. SavedAddress được để sau MVP ban đầu.
- Ưu tiên vertical slice voice booking trước; auth/phân quyền có thể để cuối hoặc gần cuối nếu cần bảo toàn tiến độ demo hệ thống.
- Định nghĩa 20 scenario đánh giá và expected outcomes ở mức bảng baseline.
- Checkpoint: happy path tối thiểu chạy được bằng voice hoặc text fallback đến read-back trước xác nhận.

### Tuần 2: Hiểu Hội Thoại Và Demo UI Chức Năng

- Củng cố STT/TTS tiếng Việt và lỗi nhận dạng thường gặp.
- Mở rộng extraction cho correction target, repeat request, cancel/reset và Ambiguous Confirmation.
- Xây demo UI chức năng: nút nói, text fallback, transcript, thông tin chuyến, trạng thái State Machine.
- Checkpoint: happy path voice booking với Booking Giả Lập trên demo UI chức năng.

### Tuần 3: Safety Loop, Correction Và Geocoding

- Cài sửa từng phần cho điểm đón, điểm đến và loại xe.
- Cài Câu Xác Nhận Bắt Buộc theo hướng linh hoạt an toàn và chặn Ambiguous Confirmation.
- Tích hợp geocoding Hà Nội với 2-3 candidate.
- Thêm post-booking readout và trạng thái chuyến.
- Checkpoint: hoàn thành scenario bình thường, thiếu thông tin, sửa lỗi và địa chỉ mơ hồ.

### Tuần 4: UI/UX Polish, Đánh Giá Và Deploy

- Polish responsive UI/UX mobile-first cho User và Admin.
- Hoàn thiện empty/loading/error states, accessibility cues và fallback.
- Chạy 20 scenario đánh giá và ghi nhận metrics.
- Nếu bộ test/harness đã đủ rõ, chuyển scenario baseline thành test fixture có cấu trúc.
- Tinh chỉnh prompt, state rules và TTS templates theo lỗi đánh giá.
- Deploy online với URL ổn định và chuẩn bị demo script.
- Checkpoint: không có Critical Error trong demo scenarios, app sẵn sàng review.

## 13. Open Questions

Không còn Open Questions chặn PRD ở thời điểm hiện tại. Các mục sau được ghi nhận là ngoài MVP ban đầu hoặc cần downstream xử lý:

1. Hỗ trợ giọng vùng miền/giọng địa phương được để sau MVP.
2. SavedAddress được để sau MVP.
3. User-facing privacy notice về API bên thứ ba tạm thời bỏ qua trong MVP ban đầu.
4. Kiến trúc cần quyết định chi tiết lưu transcript, Booking State và cách tính STT accuracy từ ground truth.
5. Audit log chi tiết và test fixture có cấu trúc sẽ được xây sau khi các module hệ thống và bộ test hình thành.

## 14. Assumptions Index

- §6.1 FR-3: MVP có server/API layer hoặc cơ chế tương đương để enforce quyền, không chỉ ẩn UI.
- §6.2 FR-5: Phân biệt nguồn input giúp debug và đánh giá demo.
- §6.3 FR-13: MVP không cần chức năng hủy Booking Giả Lập sau khi đã tạo.
- §6.7 FR-26: MVP hướng tới WCAG 2.1 AA ở các màn hình chính, trong phạm vi thời gian 4 tuần.
- §6.8 FR-27: Admin không hiển thị dữ liệu nhạy cảm không cần thiết.
- §6.9 FR-31: MVP có thể ghi nhận kết quả đánh giá thủ công, không bắt buộc dashboard analytics tự động.
- §9.3 NFR-8: Chi tiết cache/API limit sẽ do kiến trúc quyết định.
