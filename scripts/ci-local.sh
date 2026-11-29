
#!/usr/bin/env bash

set -euo pipefail

echo "==> 1. Validating Docker Compose"
docker compose config --quiet

echo "==> 2. Starting the application"
docker compose up --build -d api

echo "==> 3. Running Python tests"
docker compose exec -T api python -m pytest -q

echo "==> 4. Building Docker image"
docker build -t event-api:day7 .

echo "==> Local CI checks passed"
