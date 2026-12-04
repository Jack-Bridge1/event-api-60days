
terraform {
  required_version = ">= 1.9.0"

  required_providers {
    docker = {
      source  = "registry.opentofu.org/kreuzwerker/docker"
      version = "= 4.7.0"
    }
  }
}

provider "docker" {
  host = "unix:///var/run/docker.sock"
}
