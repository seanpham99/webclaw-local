"""Tests for adapter.py — no external deps beyond pytest."""

import io
import json
import os
import sys
import unittest.mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from adapter import Handler  # noqa: E402


def _make_handler(method="POST", path="/", body=b""):
    """Build a Handler with minimal request-line setup."""
    rfile = io.BytesIO(body)
    wfile = io.BytesIO()

    # Mock BaseHTTPRequestHandler setup
    handler = Handler.__new__(Handler)
    handler.command = method
    handler.path = path
    handler.rfile = rfile
    handler.wfile = wfile
    handler.headers = {"Content-Length": str(len(body)), "Content-Type": "application/json"}
    handler.send_response = lambda code: setattr(handler, "_resp_code", code)
    handler.send_header = lambda k, v: None  # noqa: ARG005
    handler.end_headers = lambda: None
    handler.respond = lambda code, data: setattr(handler, "_resp_extra", (code, data))
    handler.log_message = lambda *a: None  # noqa: ARG005
    handler.client_address = ("127.0.0.1", 0)
    handler.close_connection = False

    # Inline respond override so tests can inspect
    def respond(code, data):
        handler._resp_code = code
        handler._resp_data = data
        body = json.dumps(data).encode()
        handler.resp_body = body
        handler.wfile.write(body)

    handler.respond = respond
    handler.resp_body = b""
    return handler


def test_health_check():
    """GET /health returns 200 with status ok."""
    handler = _make_handler("GET", "/health")
    handler.do_GET()
    assert handler._resp_code == 200
    assert handler._resp_data == {"status": "ok"}


def test_not_found():
    """Unknown path returns 404."""
    handler = _make_handler("POST", "/v1/unknown", b"{}")
    handler.do_POST()
    assert handler._resp_code == 404
    assert "error" in handler._resp_data


def test_empty_body_errors():
    """POST with empty body returns 500 (JSON parse failure)."""
    handler = _make_handler("POST", "/chat/completions", b"")
    handler.do_POST()
    assert handler._resp_code == 500
    assert "error" in handler._resp_data


def test_invalid_json_errors():
    """POST with bad JSON returns 500."""
    handler = _make_handler("POST", "/chat/completions", b"not json")
    handler.do_POST()
    assert handler._resp_code == 500


@unittest.mock.patch("adapter.urllib.request.urlopen")
def test_forward_success(mock_urlopen):
    """Successful upstream call returns stripped OpenAI response."""
    # Upstream returns an OpenAI-compatible response
    mock_resp = unittest.mock.MagicMock()
    mock_resp.read.return_value = json.dumps({
        "id": "chatcmpl-abc123",
        "object": "chat.completion",
        "created": 1234567890,
        "model": "generalist-flow",
        "choices": [{
            "index": 0,
            "message": {"role": "assistant", "content": "Hello!"},
            "finish_reason": "stop",
        }],
        "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
        "extra_field": "should be stripped",
    }).encode()
    mock_resp.__enter__.return_value = mock_resp
    mock_urlopen.return_value = mock_resp

    handler = _make_handler("POST", "/chat/completions",
                             body=json.dumps({"model": "some-model", "stream": True}).encode())
    handler.do_POST()

    assert handler._resp_code == 200
    data = handler._resp_data
    # Must be minimal OpenAI chat.completion shape
    assert data["object"] == "chat.completion"
    assert data["choices"][0]["message"]["content"] == "Hello!"
    assert "extra_field" not in data
    assert data["choices"][0]["finish_reason"] == "stop"


@unittest.mock.patch("adapter.urllib.request.urlopen")
def test_forward_upstream_error(mock_urlopen):
    """Upstream failure propagates as 500."""
    mock_urlopen.side_effect = Exception("upstream exploded")

    handler = _make_handler("POST", "/chat/completions",
                             body=json.dumps({"model": "x"}).encode())
    handler.do_POST()

    assert handler._resp_code == 500
    assert "upstream exploded" in handler._resp_data["error"]
