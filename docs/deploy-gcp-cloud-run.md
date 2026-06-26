# Hướng dẫn deploy V-VoiceRide lên Google Cloud Run bằng Terraform

Tài liệu này mô tả cách deploy V-VoiceRide lên Google Cloud Platform bằng Docker, Artifact Registry, Secret Manager, Cloud Run và Terraform.

## Điều kiện trước khi deploy

- Đã cài `gcloud`, `docker`, `terraform`.
- Đã đăng nhập Google Cloud:

```powershell
gcloud auth login
gcloud auth application-default login
```

- Đã chọn project:

```powershell
gcloud config set project YOUR_PROJECT_ID
```

- Đã có:
  - OpenAI API key
  - Vietmap API key
  - PostgreSQL production URL, ví dụ Supabase pooler/direct URL
  - `ADMIN_USERS_JSON`
  - SMTP production nếu muốn gửi email xác minh thật

Docker/Cloud Run mặc định dùng OpenAI STT/TTS để image build được từ clone sạch, không phụ thuộc model Zipformer/Piper trong `tmp/`. Local dev vẫn có thể dùng Zipformer/Piper qua `.env`.

## Kiểm tra Docker local

Chạy từ thư mục gốc project:

```powershell
docker build -t v-voiceride:local .
```

Chạy thử container với DB/Supabase test:

```powershell
docker run --rm -p 7860:7860 `
  -e DATABASE_URL="postgresql+psycopg://USER:PASSWORD@HOST:PORT/postgres" `
  -e PUBLIC_APP_URL="http://localhost:7860" `
  -e AUTH_COOKIE_SECURE="false" `
  -e ADMIN_USERS_JSON='[{"email":"admin@example.com","display_name":"V-VoiceRide Admin","password":"change-this-password"}]' `
  -e SMTP_HOST="" `
  -e OPENAI_API_KEY="sk-..." `
  -e VIETMAP_API_KEY="..." `
  v-voiceride:local
```

Mở:

```text
http://localhost:7860
```

## Tạo file `infra/terraform.tfvars`

File `infra/terraform.tfvars` không được commit lên Git.

```hcl
project_id = "YOUR_PROJECT_ID"
region     = "asia-southeast1"

image = "asia-southeast1-docker.pkg.dev/YOUR_PROJECT_ID/v-voiceride/v-voiceride:v1"

allow_unauthenticated = true

# Có thể để rỗng ở lần apply đầu; sau đó set bằng Cloud Run URL/custom domain.
public_app_url = "https://YOUR_PUBLIC_APP_URL"

auth_cookie_secure = true

smtp_host       = "smtp.example.com"
smtp_port       = 587
smtp_from_email = "no-reply@your-domain.com"
smtp_use_tls    = true
```

## Khởi tạo Terraform

```powershell
cd C:\path\to\C2-App-161\infra
terraform init
terraform plan
terraform apply
```

Nhập:

```text
yes
```

Lần đầu Cloud Run có thể báo lỗi image chưa tồn tại. Nếu gặp lỗi này, tiếp tục build/push image, sau đó chạy `terraform apply` lại.

## Thêm secrets vào Secret Manager

Terraform tạo secret container nhưng không tạo secret value để tránh lưu secret vào Terraform state. Sau `terraform apply`, thêm secret versions bằng `gcloud`.

OpenAI:

```powershell
gcloud secrets versions add v-voiceride-openai-api-key --data-file=-
```

Vietmap:

```powershell
gcloud secrets versions add v-voiceride-vietmap-api-key --data-file=-
```

Database URL:

```powershell
gcloud secrets versions add v-voiceride-database-url --data-file=-
```

Giá trị nên dùng dạng SQLAlchemy:

```text
postgresql+psycopg://USER:PASSWORD@HOST:PORT/postgres
```

Admin seed:

```powershell
gcloud secrets versions add v-voiceride-admin-users-json --data-file=-
```

Ví dụ nội dung:

```json
[{"email":"admin@example.com","display_name":"V-VoiceRide Admin","password":"change-this-admin-password"}]
```

SMTP username/password:

```powershell
gcloud secrets versions add v-voiceride-smtp-username --data-file=-
gcloud secrets versions add v-voiceride-smtp-password --data-file=-
```

Nếu chưa dùng SMTP thật, vẫn cần tạo version rỗng hoặc cấu hình lại Terraform để không mount hai secret này. Production nên dùng SMTP thật để user tự verify email.

Kiểm tra secret đã có version:

```powershell
gcloud secrets versions list v-voiceride-openai-api-key
gcloud secrets versions list v-voiceride-vietmap-api-key
gcloud secrets versions list v-voiceride-database-url
gcloud secrets versions list v-voiceride-admin-users-json
gcloud secrets versions list v-voiceride-smtp-username
gcloud secrets versions list v-voiceride-smtp-password
```

## Build và push image

Chọn tag mới cho mỗi lần deploy, vì Cloud Run tạo revision mới dựa trên thay đổi image/config.

```powershell
cd C:\path\to\C2-App-161

$PROJECT_ID="YOUR_PROJECT_ID"
$REGION="asia-southeast1"
$TAG="v1"
$IMAGE="$REGION-docker.pkg.dev/$PROJECT_ID/v-voiceride/v-voiceride:$TAG"

gcloud auth configure-docker asia-southeast1-docker.pkg.dev
docker build -t $IMAGE .
docker push $IMAGE
```

Cập nhật `infra/terraform.tfvars`:

```hcl
image = "asia-southeast1-docker.pkg.dev/YOUR_PROJECT_ID/v-voiceride/v-voiceride:v1"
```

## Chạy migration production

App không tự migrate khi startup. Trước khi đưa revision mới vào chạy, chạy Alembic với cùng `DATABASE_URL` production.

Cách đơn giản từ máy dev:

```powershell
$env:DATABASE_URL="postgresql+psycopg://USER:PASSWORD@HOST:PORT/postgres"
python -m alembic upgrade head
```

Hoặc chạy bằng Docker image vừa build:

```powershell
docker run --rm `
  -e DATABASE_URL="postgresql+psycopg://USER:PASSWORD@HOST:PORT/postgres" `
  $IMAGE `
  python -m alembic upgrade head
```

Với Supabase:

- Nếu môi trường chỉ IPv4 và project không có IPv4 add-on, dùng session pooler URL.
- Nếu password có ký tự đặc biệt, URL-encode password hoặc dùng connection string Supabase cung cấp.

## Deploy Cloud Run

```powershell
cd C:\path\to\C2-App-161\infra
terraform apply
```

Nhập:

```text
yes
```

Lấy URL:

```powershell
terraform output service_url
```

Nếu `public_app_url` đang rỗng, cập nhật `infra/terraform.tfvars` bằng URL Cloud Run hoặc custom domain, rồi `terraform apply` lại. Biến này giúp email verification link trỏ về domain public thật.

## Test sau deploy

Mở URL Cloud Run:

```text
https://YOUR_CLOUD_RUN_URL
```

Kiểm tra flow:

1. Login admin bằng email/password trong `ADMIN_USERS_JSON`.
2. Vào `/admin`, xác nhận thấy dashboard users/bookings/audit.
3. Đăng ký user mới bằng email thật.
4. Mở email verification và bấm link.
5. Login user, vào `/app`, gửi tin nhắn đặt xe.
6. Sau khi xác nhận booking, quay lại admin dashboard kiểm tra booking.

API `/conversation/*` và `/speech/*` yêu cầu user session + CSRF nên không còn test được bằng request unauthenticated đơn giản.

## Deploy phiên bản mới

Ví dụ deploy version `v2`:

```powershell
cd C:\path\to\C2-App-161

$PROJECT_ID="YOUR_PROJECT_ID"
$REGION="asia-southeast1"
$TAG="v2"
$IMAGE="$REGION-docker.pkg.dev/$PROJECT_ID/v-voiceride/v-voiceride:$TAG"

docker build -t $IMAGE .
docker push $IMAGE
```

Sau đó:

1. Cập nhật `image` trong `infra/terraform.tfvars`.
2. Chạy `alembic upgrade head` với DB production.
3. Chạy `terraform apply`.

Cloud Run sẽ tạo revision mới và chuyển traffic sang revision mới nhất.

## Xem dashboard và logs

Cloud Run dashboard:

```text
https://console.cloud.google.com/run
```

Xem logs:

```powershell
gcloud run services logs read v-voiceride `
  --region asia-southeast1 `
  --project YOUR_PROJECT_ID `
  --limit 100
```

Kiểm tra revision đang chạy:

```powershell
gcloud run services describe v-voiceride `
  --region asia-southeast1 `
  --project YOUR_PROJECT_ID `
  --format="yaml(status.latestReadyRevisionName,status.traffic,status.url)"
```

## Các file không được commit

Không commit:

```text
.env
tmp/
infra/.terraform/
infra/terraform.tfstate
infra/terraform.tfstate.backup
infra/terraform.tfvars
```
