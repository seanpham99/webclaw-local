#!/bin/bash
# Start the Webclaw-to-9Router LLM adapter
cd "$(dirname "$0")"
set -a; source .env; set +a
exec python3 adapter.py "${WEBCLAW_PROXY_PORT:-9000}"
