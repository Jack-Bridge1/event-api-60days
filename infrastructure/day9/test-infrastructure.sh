
#!/usr/bin/env bash
set -euo pipefail

echo "Checking Day 9 infrastructure..."

REGISTRY_URL="$(tofu output -raw registry_url)"

echo "1. Registry API"
curl --fail --silent --show-error \
  "$REGISTRY_URL/v2/"

echo
echo "2. Redis"
test "$(docker exec day9-redis redis-cli ping)" = "PONG"

echo "3. Docker network"
docker network inspect day9-study-network > /dev/null

echo "4. Docker registry volume"
docker volume inspect day9_registry_data > /dev/null

echo "All Day 9 infrastructure checks passed."
