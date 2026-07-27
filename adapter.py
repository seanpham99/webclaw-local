# Webclaw-to-9Router LLM proxy adapter.
# Webclaw (Rust) sends OpenAI-compatible requests; this adapter
# normalises them for 9Router and strips extraneous fields so
# Webclaw's strict serde parser can consume the response.

import http.server
import json
import logging
import os
import sys
import urllib.request

logging.basicConfig(stream=sys.stderr, level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("adapter")

_base_url_default = "http://localhost:20128/v1"
# Prefer NINEROUTER_BASE_URL, fall back to legacy NINEROUTER_URL (strip /chat/completions)
NINEROUTER_BASE = os.environ.get("NINEROUTER_BASE_URL")
if not NINEROUTER_BASE:
    _legacy = os.environ.get("NINEROUTER_URL", _base_url_default)
    NINEROUTER_BASE = _legacy.removesuffix("/chat/completions")
NINEROUTER_BASE = NINEROUTER_BASE.rstrip("/")
NINEROUTER_KEY = os.environ.get("NINEROUTER_KEY", "")
MODEL = os.environ.get("NINEROUTER_MODEL", "generalist-flow")
UPSTREAM_URL = f"{NINEROUTER_BASE}/chat/completions"


class Handler(http.server.BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        if self.path not in ("/", "/chat/completions"):
            self.respond(404, {"error": "not found"})
            return
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        try:
            data = self._forward(json.loads(body))
            self.respond(200, data)
        except Exception as e:
            log.exception("forward failed")
            self.respond(500, {"error": str(e)})

    def do_GET(self) -> None:
        if self.path == "/health":
            self.respond(200, {"status": "ok"})

    def _forward(self, req: dict[str, object]) -> dict[str, object]:
        req["model"] = MODEL
        req["stream"] = False
        data = json.dumps(req).encode()
        proxy = urllib.request.Request(
            UPSTREAM_URL,
            data=data,
            headers={
                "Content-Type": "application/json",
                "x-api-key": NINEROUTER_KEY,
            },
            method="POST",
        )
        with urllib.request.urlopen(proxy, timeout=120) as resp:
            raw = resp.read().decode("utf-8", "replace")
            parsed = json.loads(raw)

        choices = parsed.get("choices", [])
        content = ""
        if choices:
            msg = choices[0].get("message", {})
            content = msg.get("content", "")

        return {
            "id": parsed.get("id", ""),
            "object": "chat.completion",
            "model": parsed.get("model", req["model"]),
            "choices": [{
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": content,
                },
                "finish_reason": choices[0].get("finish_reason", "stop") if choices else "stop",
            }],
            "usage": parsed.get("usage", {}),
        }

    def respond(self, code: int, data: dict[str, object]) -> None:
        body = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    port = int(os.environ.get("ADAPTER_PORT", os.environ.get("WEBCLAW_PROXY_PORT", 9000)))
    if len(sys.argv) > 1:
        port = int(sys.argv[1])
    log.info("adapter starting on port %d, upstream=%s", port, UPSTREAM_URL)

    srv = http.server.HTTPServer(("0.0.0.0", port), Handler)
    srv.serve_forever()
