variable "nginx_host_port" {
  type    = number
  default = 8088
}

resource "docker_image" "nginx" {
  name = "nginx:alpine"
}

resource "docker_container" "nginx" {
  name  = "day9-nginx"
  image = docker_image.nginx.image_id

  networks_advanced {
    name = docker_network.study.name
  }

  ports {
    ip       = "127.0.0.1"
    internal = 80
    external = var.nginx_host_port
  }
}

output "web_url" {
  value = "http://127.0.0.1:${var.nginx_host_port}"
}