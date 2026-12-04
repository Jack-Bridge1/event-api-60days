
variable "registry_port" {
  description = "Host port for the Day 9 local registry"
  type        = number
  default     = 5002

  validation {
    condition = (
      var.registry_port >= 1024 &&
      var.registry_port <= 65535
    )

    error_message = "Port must be between 1024 and 65535."
  }
}
