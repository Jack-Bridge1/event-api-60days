
run "configuration_contract" {
  command = plan

  assert {
    condition = (
      docker_container.registry.name == "day9-registry"
    )
    error_message = "Registry name is incorrect."
  }

  assert {
    condition = (
      docker_container.redis.name == "day9-redis"
    )
    error_message = "Redis name is incorrect."
  }

  assert {
    condition = (
      output.registry_url ==
      "http://127.0.0.1:${var.registry_port}"
    )
    error_message = "Registry output URL is incorrect."
  }
}
