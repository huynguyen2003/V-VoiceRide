# V-VoiceRide

## Vấn đề (Problem)

Ứng dụng gọi xe công nghệ đã phổ biến tại Việt Nam, nhưng quy trình đặt xe vẫn yêu cầu nhiều thao tác trên màn hình:

- Nhập điểm đón và điểm đến.
- Chọn đúng địa điểm gợi ý.
- Chọn loại xe.
- Đọc thông tin chuyến đi.
- Xác nhận và theo dõi trạng thái.

Các bước này có thể gây khó khăn cho người lớn tuổi, người khiếm thị, người thị lực kém hoặc người không tự tin với công nghệ. Họ có thể phải nhờ người khác đặt xe hộ, gọi taxi truyền thống hoặc tự thao tác chậm và dễ nhầm lẫn.

## Giải pháp (Solution)

V-VoiceRide là một web/mobile web app mô phỏng quy trình đặt xe bằng giọng nói tiếng Việt. MVP không đặt xe thật, không tích hợp Grab/Be/Xanh SM, mà tập trung chứng minh voice-first workflow có thể giúp người dùng hoàn thành đặt xe mock với các guardrail rõ ràng.

- Voice booking flow: người dùng nói yêu cầu tự nhiên như "Đặt xe từ VinUni đến Bệnh viện Bạch Mai".
- AI dialogue: hệ thống trích xuất điểm đón, điểm đến, loại xe và hỏi lại khi thiếu thông tin.
- Confirmation guardrail: hệ thống đọc lại thông tin chuyến đi và chỉ tạo booking mock sau khi người dùng xác nhận.

## Target User

- Primary: Người lớn tuổi, người thị lực kém, người khiếm thị hoặc người ít quen thao tác ứng dụng đặt xe nhưng vẫn có nhu cầu di chuyển độc lập.
- Secondary: Admin/người hỗ trợ, dùng dashboard để xem booking mock và conversation logs phục vụ đánh giá hệ thống.

## Tech Stack

| Layer | Technology |
|-------|-----------|
| AI Agent | LLM intent extraction + dialogue workflow |
| Backend | FastAPI + Python |
| Frontend | React/Next.js + TypeScript |
| Database | PostgreSQL / Supabase hoặc SQLite cho prototype |
| Voice | STT/TTS cho tiếng Việt |
| DevOps | Vercel + Render/Railway/Supabase hoặc giải pháp tương đương |

## Quick Start

Yêu cầu Python bắt buộc cho toàn bộ dự án: **Python 3.11.x**.

Repo đã cấu hình:

- `.python-version`: khai báo Python `3.11` cho pyenv/asdf/uv/GitHub Actions.
- `pyproject.toml`: chặn cài project nếu Python không nằm trong khoảng `>=3.11,<3.12`.
- GitHub Actions CI: kiểm tra runtime đúng Python 3.11.x.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python --version
python -m pip install --upgrade pip
pip install -e ".[dev]"
copy .env.example .env
```

Nếu `python --version` không hiện `Python 3.11.x`, hãy xóa `.venv` hiện tại và tạo lại bằng `py -3.11 -m venv .venv`.

## Project Structure

```text
├── docs/
│   ├── brief.md              # 1-page brief
│   ├── prd.md                # Product Requirements Document
│   ├── wireframe.md          # UI flow / wireframe
│   └── github-setup.md       # Hướng dẫn setup repo
├── presentation/
│   └── README.md             # Tài liệu/thư mục chuẩn bị trình bày
├── scripts/                  # Script hỗ trợ log/workflow của repo
├── src/                      # Source code sản phẩm
├── tests/                    # Test sản phẩm
├── JOURNAL.md
├── WORKLOG.md
├── README.md
├── README_template.md
└── README_test.md
```

## API Endpoints

Các endpoint dự kiến sẽ được xác định sau khi backend được xây dựng, ví dụ cho dialogue, booking mock, authentication và admin dashboard.

## Demo Video

Status: Available on Google Drive.

Video link: [V-VoiceRide demo video](https://drive.google.com/file/d/1HJPkD4OYThkyynwcHL69hyj8o6D4jPbD/view?usp=drive_link)

The demo video should be about 3 minutes and show the end-to-end user flow: voice/text input, transcript, LLM dialogue, location clarification, final confirmation, and mock booking creation. The Google Drive sharing setting must be `Anyone with the link can view` before submission.

## Deliverables Checklist

- [ ] Source Code
- [x] README.md
- [x] Brief (`docs/brief.md`)
- [x] PRD (`docs/prd.md`)
- [x] Wireframe/UI Flow (`docs/wireframe.md`)
- [x] GitHub setup notes (`docs/github-setup.md`)
- [x] Project Package (`AI20K244_VoiceRide_Project_Package.md`)
- [ ] Live URL / Deploy
- [x] Video Demo
- [ ] Pitch Deck (`presentation/`)
- [x] Weekly Journal (`JOURNAL.md`)
- [x] Worklog (`WORKLOG.md`)
- [ ] Evaluation Evidence

## Team

| Member | Role | Student ID |
|--------|------|-----------|
| TBD | Dialogue Intelligence & Intent Quality | 2A202600889 |
| TBD | Speech Interaction & User Flow | 2A202600743 |
| TBD | System, Booking Mock, Admin, Deploy & Evaluation | 2A202600927 |

## License

MIT
