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