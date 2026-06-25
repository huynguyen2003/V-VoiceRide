# Huong dan deploy len Google Cloud Run bang Terraform

Tai lieu nay mo ta cach deploy V-VoiceRide len Google Cloud Platform bang Docker, Artifact Registry, Secret Manager, Cloud Run va Terraform.

## Dieu kien truoc khi deploy

- Da cai `gcloud`, `docker`, `terraform`.
- Da dang nhap Google Cloud:

```powershell
gcloud auth login
gcloud auth application-default login
```

- Da chon project:

```powershell
gcloud config set project YOUR_PROJECT_ID
```

- Da co API key cho:
  - OpenAI
  - Vietmap

## Kiem tra Docker local

Chay tu thu muc goc project:

```powershell
cd C:\study\lab_aiinaction\C2-App-161
docker build -t v-voiceride:local .
```

Chay thu container:

```powershell
docker run --rm -p 7860:7860 `
  -e OPENAI_API_KEY="sk-..." `
  -e VIETMAP_API_KEY="..." `
  v-voiceride:local
```

Mo trinh duyet:

```text
http://localhost:7860
```

## Tao file terraform.tfvars local

File `infra/terraform.tfvars` khong duoc commit len Git. Tao file nay o may local:

```hcl
project_id = "YOUR_PROJECT_ID"
region     = "asia-southeast1"

image = "asia-southeast1-docker.pkg.dev/YOUR_PROJECT_ID/v-voiceride/v-voiceride:v1"

allow_unauthenticated = true
```

## Khoi tao Terraform

```powershell
cd C:\study\lab_aiinaction\C2-App-161\infra
terraform init
terraform plan
terraform apply
```

Nhap:

```text
yes
```

Lan dau Cloud Run co the bao loi image chua ton tai. Neu gap loi nay, tiep tuc build va push image, sau do chay `terraform apply` lai.

## Them secrets

Khong luu API key trong Git hoac Terraform state. Them value vao Secret Manager bang `gcloud`.

Them OpenAI key:

```powershell
gcloud secrets versions add v-voiceride-openai-api-key --data-file=-
```

Dan key that vao terminal, sau do bam:

```text
Ctrl + Z
Enter
```

Them Vietmap key:

```powershell
gcloud secrets versions add v-voiceride-vietmap-api-key --data-file=-
```

Dan key that vao terminal, sau do bam:

```text
Ctrl + Z
Enter
```

Kiem tra secret da co version:

```powershell
gcloud secrets versions list v-voiceride-openai-api-key
gcloud secrets versions list v-voiceride-vietmap-api-key
```

Neu secret bi loi do dinh ky tu xuong dong, tao version moi tu chuoi da trim:

```powershell
$openai = (gcloud secrets versions access latest --secret=v-voiceride-openai-api-key | Select-Object -First 1).Trim()
$tmp = Join-Path $env:TEMP 'v-voiceride-openai-key.txt'
[System.IO.File]::WriteAllText($tmp, $openai, [System.Text.UTF8Encoding]::new($false))
gcloud secrets versions add v-voiceride-openai-api-key --data-file=$tmp
Remove-Item -LiteralPath $tmp -Force
```

Lam tuong tu voi Vietmap neu can.

## Build va push image

Chon tag moi cho moi lan deploy, vi Cloud Run tao revision moi dua tren thay doi image/config.

```powershell
cd C:\study\lab_aiinaction\C2-App-161

$PROJECT_ID="YOUR_PROJECT_ID"
$REGION="asia-southeast1"
$TAG="v1"
$IMAGE="$REGION-docker.pkg.dev/$PROJECT_ID/v-voiceride/v-voiceride:$TAG"

gcloud auth configure-docker asia-southeast1-docker.pkg.dev
docker build -t $IMAGE .
docker push $IMAGE
```

Cap nhat `infra/terraform.tfvars`:

```hcl
image = "asia-southeast1-docker.pkg.dev/YOUR_PROJECT_ID/v-voiceride/v-voiceride:v1"
```

Deploy:

```powershell
cd C:\study\lab_aiinaction\C2-App-161\infra
terraform apply
```

Nhap:

```text
yes
```

## Lay URL va test

```powershell
terraform output service_url
```

Test API:

```powershell
$body = @{
  session_id = "demo-01"
  message = "Toi muon dat xe may tu VinUni den Benh vien Bach Mai"
} | ConvertTo-Json

Invoke-RestMethod `
  -Method Post `
  -Uri "YOUR_CLOUD_RUN_URL/conversation/chat" `
  -ContentType "application/json" `
  -Body $body
```

## Deploy phien ban moi

Vi du deploy version `v2`:

```powershell
cd C:\study\lab_aiinaction\C2-App-161

$PROJECT_ID="YOUR_PROJECT_ID"
$REGION="asia-southeast1"
$TAG="v2"
$IMAGE="$REGION-docker.pkg.dev/$PROJECT_ID/v-voiceride/v-voiceride:$TAG"

docker build -t $IMAGE .
docker push $IMAGE
```

Sua `infra/terraform.tfvars`:

```hcl
image = "asia-southeast1-docker.pkg.dev/YOUR_PROJECT_ID/v-voiceride/v-voiceride:v2"
```

Apply:

```powershell
cd C:\study\lab_aiinaction\C2-App-161\infra
terraform apply
```

Cloud Run se tao revision moi va chuyen traffic sang revision moi nhat. Revision cu van ton tai de rollback nhung khong nhan traffic nua.

## Xem dashboard va logs

Cloud Run dashboard:

```text
https://console.cloud.google.com/run
```

Xem logs bang command:

```powershell
gcloud run services logs read v-voiceride `
  --region asia-southeast1 `
  --project YOUR_PROJECT_ID `
  --limit 100
```

Kiem tra revision dang chay:

```powershell
gcloud run services describe v-voiceride `
  --region asia-southeast1 `
  --project YOUR_PROJECT_ID `
  --format="yaml(status.latestReadyRevisionName,status.traffic,status.url)"
```

## Cac file khong duoc commit

Khong commit cac file sau:

```text
.env
tmp/
infra/.terraform/
infra/terraform.tfstate
infra/terraform.tfstate.backup
infra/terraform.tfvars
```
