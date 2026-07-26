#!/bin/bash
# Start the Webclaw-to-9Router LLM adapter
cd "$(dirname "$0")"
set -a; source .env; set +a

# Wait for Webclaw to be ready on port ${WEBCLAW_PORT:-3001}
port="${WEBCLAW_PORT:-3001}"
for i in $(seq 1 15); do
  if curl -sf "http://localhost:${port}/health" >/dev/null 2>&1; then
    break
  fi
  echo "waiting for Webclaw on port ${port} (attempt $i/15)..."
  sleep 1
done

exec python3 adapter.py
