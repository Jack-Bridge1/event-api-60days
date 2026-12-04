
# Day 9 isolated Docker network
resource "docker_network" "study" {
  name   = "day9-study-network"
  driver = "bridge"
}

# Persistent storage for the local registry
resource "docker_volume" "registry_data" {
  name = "day9_registry_data"
}

# Images
resource "docker_image" "registry" {
  name         = "registry:3"
  keep_locally = true
}

resource "docker_image" "redis" {
  name         = "redis:7-alpine"
  keep_locally = true
}

# Local OCI container registry
resource "docker_container" "registry" {
  name    = "day9-registry"
  image   = docker_image.registry.image_id
  restart = "no"

  ports {
    internal = 5000
    external = var.registry_port
    ip       = "127.0.0.1"
  }

  networks_advanced {
    name = docker_network.study.name
  }

  volumes {
    volume_name    = docker_volume.registry_data.name
    container_path = "/var/lib/registry"
  }
}

# Separate Redis lab container
resource "docker_container" "redis" {
  name    = "day9-redis"
  image   = docker_image.redis.image_id
  restart = "no"

  networks_advanced {
    name = docker_network.study.name
  }
}
