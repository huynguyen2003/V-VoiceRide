variable "project_id" {
  type = string
}

variable "region" {
  type    = string
  default = "asia-southeast1"
}

variable "service_name" {
  type    = string
  default = "v-voiceride"
}

variable "image" {
  type = string
}

variable "allow_unauthenticated" {
  type    = bool
  default = true
}

variable "public_app_url" {
  type        = string
  description = "Public app URL used in email verification links. Leave empty to derive from request host."
  default     = ""
}

variable "auth_cookie_secure" {
  type    = bool
  default = true
}

variable "auth_session_ttl_hours" {
  type    = number
  default = 24
}

variable "email_verification_ttl_hours" {
  type    = number
  default = 24
}

variable "rate_limit_window_seconds" {
  type    = number
  default = 900
}

variable "rate_limit_max_attempts" {
  type    = number
  default = 20
}

variable "smtp_host" {
  type    = string
  default = ""
}

variable "smtp_port" {
  type    = number
  default = 587
}

variable "smtp_from_email" {
  type    = string
  default = "no-reply@v-voiceride.local"
}

variable "smtp_use_tls" {
  type    = bool
  default = true
}
