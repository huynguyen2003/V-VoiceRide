terraform {
  required_version = ">= 1.6.0"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 6.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

locals {
  required_apis = [
    "run.googleapis.com",
    "artifactregistry.googleapis.com",
    "secretmanager.googleapis.com",
    "iam.googleapis.com",
    "cloudbuild.googleapis.com",
    "serviceusage.googleapis.com"
  ]
}

resource "google_project_service" "apis" {
  for_each = toset(local.required_apis)

  project            = var.project_id
  service            = each.value
  disable_on_destroy = false
}

resource "google_artifact_registry_repository" "app" {
  location      = var.region
  repository_id = "v-voiceride"
  description   = "Docker images for V-VoiceRide"
  format        = "DOCKER"

  depends_on = [google_project_service.apis]
}

resource "google_service_account" "cloud_run" {
  account_id   = "v-voiceride-runner"
  display_name = "V-VoiceRide Cloud Run runtime"

  depends_on = [google_project_service.apis]
}

resource "google_secret_manager_secret" "openai_api_key" {
  secret_id = "v-voiceride-openai-api-key"

  replication {
    auto {}
  }

  depends_on = [google_project_service.apis]
}

resource "google_secret_manager_secret" "vietmap_api_key" {
  secret_id = "v-voiceride-vietmap-api-key"

  replication {
    auto {}
  }

  depends_on = [google_project_service.apis]
}

resource "google_secret_manager_secret" "database_url" {
  secret_id = "v-voiceride-database-url"

  replication {
    auto {}
  }

  depends_on = [google_project_service.apis]
}

resource "google_secret_manager_secret" "admin_users_json" {
  secret_id = "v-voiceride-admin-users-json"

  replication {
    auto {}
  }

  depends_on = [google_project_service.apis]
}

resource "google_secret_manager_secret" "smtp_username" {
  secret_id = "v-voiceride-smtp-username"

  replication {
    auto {}
  }

  depends_on = [google_project_service.apis]
}

resource "google_secret_manager_secret" "smtp_password" {
  secret_id = "v-voiceride-smtp-password"

  replication {
    auto {}
  }

  depends_on = [google_project_service.apis]
}

resource "google_secret_manager_secret_iam_member" "openai_access" {
  secret_id = google_secret_manager_secret.openai_api_key.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.cloud_run.email}"
}

resource "google_secret_manager_secret_iam_member" "vietmap_access" {
  secret_id = google_secret_manager_secret.vietmap_api_key.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.cloud_run.email}"
}

resource "google_secret_manager_secret_iam_member" "database_url_access" {
  secret_id = google_secret_manager_secret.database_url.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.cloud_run.email}"
}

resource "google_secret_manager_secret_iam_member" "admin_users_json_access" {
  secret_id = google_secret_manager_secret.admin_users_json.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.cloud_run.email}"
}

resource "google_secret_manager_secret_iam_member" "smtp_username_access" {
  secret_id = google_secret_manager_secret.smtp_username.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.cloud_run.email}"
}

resource "google_secret_manager_secret_iam_member" "smtp_password_access" {
  secret_id = google_secret_manager_secret.smtp_password.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.cloud_run.email}"
}

resource "google_cloud_run_v2_service" "app" {
  name     = var.service_name
  location = var.region
  ingress  = "INGRESS_TRAFFIC_ALL"

  template {
    service_account = google_service_account.cloud_run.email

    scaling {
      min_instance_count = 0
      max_instance_count = 3
    }

    containers {
      image = var.image

      ports {
        container_port = 7860
      }

      resources {
        limits = {
          cpu    = "2"
          memory = "4Gi"
        }
      }

      env {
        name  = "DIALOGUE_PROVIDER"
        value = "agent"
      }

      env {
        name  = "LLM_PROVIDER"
        value = "openai"
      }

      env {
        name  = "OPENAI_DIALOGUE_MODEL"
        value = "gpt-4o-mini"
      }

      env {
        name  = "MAP_PROVIDER"
        value = "vietmap"
      }

      env {
        name  = "PUBLIC_APP_URL"
        value = var.public_app_url
      }

      env {
        name  = "AUTH_SESSION_TTL_HOURS"
        value = tostring(var.auth_session_ttl_hours)
      }

      env {
        name  = "AUTH_COOKIE_SECURE"
        value = tostring(var.auth_cookie_secure)
      }

      env {
        name  = "AUTH_CSRF_COOKIE_NAME"
        value = "vvr_csrf"
      }

      env {
        name  = "EMAIL_VERIFICATION_TTL_HOURS"
        value = tostring(var.email_verification_ttl_hours)
      }

      env {
        name  = "RATE_LIMIT_WINDOW_SECONDS"
        value = tostring(var.rate_limit_window_seconds)
      }

      env {
        name  = "RATE_LIMIT_MAX_ATTEMPTS"
        value = tostring(var.rate_limit_max_attempts)
      }

      env {
        name  = "SMTP_HOST"
        value = var.smtp_host
      }

      env {
        name  = "SMTP_PORT"
        value = tostring(var.smtp_port)
      }

      env {
        name  = "SMTP_FROM_EMAIL"
        value = var.smtp_from_email
      }

      env {
        name  = "SMTP_USE_TLS"
        value = tostring(var.smtp_use_tls)
      }

      env {
        name  = "STT_ENABLED"
        value = "true"
      }

      env {
        name  = "TTS_ENABLED"
        value = "true"
      }

      env {
        name  = "STT_PROVIDER"
        value = "openai"
      }

      env {
        name  = "TTS_PROVIDER"
        value = "openai"
      }

      env {
        name  = "LOG_LEVEL"
        value = "INFO"
      }

      env {
        name = "OPENAI_API_KEY"

        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.openai_api_key.secret_id
            version = "latest"
          }
        }
      }

      env {
        name = "VIETMAP_API_KEY"

        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.vietmap_api_key.secret_id
            version = "latest"
          }
        }
      }

      env {
        name = "DATABASE_URL"

        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.database_url.secret_id
            version = "latest"
          }
        }
      }

      env {
        name = "ADMIN_USERS_JSON"

        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.admin_users_json.secret_id
            version = "latest"
          }
        }
      }

      env {
        name = "SMTP_USERNAME"

        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.smtp_username.secret_id
            version = "latest"
          }
        }
      }

      env {
        name = "SMTP_PASSWORD"

        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.smtp_password.secret_id
            version = "latest"
          }
        }
      }
    }
  }

  depends_on = [
    google_project_service.apis,
    google_secret_manager_secret_iam_member.openai_access,
    google_secret_manager_secret_iam_member.vietmap_access,
    google_secret_manager_secret_iam_member.database_url_access,
    google_secret_manager_secret_iam_member.admin_users_json_access,
    google_secret_manager_secret_iam_member.smtp_username_access,
    google_secret_manager_secret_iam_member.smtp_password_access
  ]
}

resource "google_cloud_run_v2_service_iam_member" "public" {
  count = var.allow_unauthenticated ? 1 : 0

  location = google_cloud_run_v2_service.app.location
  name     = google_cloud_run_v2_service.app.name
  role     = "roles/run.invoker"
  member   = "allUsers"
}
