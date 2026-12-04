
output "registry_url" {
  description = "Local registry API URL"
  value       = "http://127.0.0.1:${var.registry_port}"
}

output "registry_container" {
  value = docker_container.registry.name
}

output "redis_container" {
  value = docker_container.redis.name
}

output "network_name" {
  value = docker_network.study.name
}

output "registry_volume" {
  value = docker_volume.registry_data.name
}
