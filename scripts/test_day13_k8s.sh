
#!/usr/bin/env bash
set -euo pipefail

NAMESPACE="study-day13"
CONTEXT="kind-event-study"

echo "1. Checking Kubernetes context"

kubectl config current-context |
    grep -qx "$CONTEXT"

echo "2. Checking Deployment availability"

kubectl --context "$CONTEXT" \
    -n "$NAMESPACE" \
    wait --for=condition=Available \
    deployment/day13-web \
    --timeout=120s

echo "3. Checking Service"

kubectl --context "$CONTEXT" \
    -n "$NAMESPACE" \
    get service/day13-web \
    -o name

echo "4. Checking ready Pods"

kubectl --context "$CONTEXT" \
    -n "$NAMESPACE" \
    get pods \
    -l app=day13-web

echo "5. Checking website"

curl -fsS http://127.0.0.1:8080/ |
    grep -q "Day 13: Kubernetes v2 is working!"

echo "All Day 13 checks passed."
