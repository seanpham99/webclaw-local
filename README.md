# Webclaw Local

Self-hosted [Webclaw](https://github.com/0xMassi/webclaw) server with LLM routing via [9Router](https://github.com/decolua/9router).

Direct scraping works without any LLM. Structured extraction routes through
a small Python adapter that normalises requests for 9Router.

## Files

```
.
├── docker-compose.yml   # Webclaw server container (host network)
├── .env                 # secrets (git-ignored)
├── .env.example         # template
├── adapter.py           # 9Router proxy (host-side)
├── start-adapter.sh     # launch adapter with .env
└── README.md
```

## Quick Start

### 1. Configure

```bash
cp .env.example .env
# Edit .env — set your 9Router NINEROUTER_KEY
```

### 2. Start Webclaw (scraping, no LLM needed)

```bash
docker compose up -d
```

### 3. Start LLM adapter (for /v1/extract and /v1/summarize)

```bash
NINEROUTER_KEY=your-9router-key ./start-adapter.sh
# or:
# export NINEROUTER_KEY=sk-...
# nohup python3 adapter.py 9000 &
```

## Usage

### Scrape (pure Rust, no LLM)

```bash
curl -X POST http://localhost:3001/v1/scrape \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer mysecret' \
  -d '{"url":"https://example.com","formats":["markdown"]}'
```

### Extract (LLM via 9Router)

```bash
curl -X POST http://localhost:3001/v1/extract \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer mysecret' \
  -d '{"url":"https://example.com","schema":{"type":"object","properties":{"title":{"type":"string"}},"required":["title"]}}'
```

### Summarize (LLM via 9Router)

```bash
curl -X POST http://localhost:3001/v1/summarize \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer mysecret' \
  -d '{"url":"https://example.com"}'
```

## How it works

```
Webclaw (Rust) ──POST /chat/completions──▶ adapter.py (Python) ──▶ 9Router
                                          │
                                          ▼ normalises model,
                                            strips non-OpenAI fields
```

- Webclaw's Rust LLM parser is strict. 9Router may return extra fields.
- `adapter.py` strips the response to a minimal OpenAI `chat.completion` shape.
- `adapter.py` forces `model` to `generalist-flow` (override via `NINEROUTER_MODEL` env).

## Troubleshooting

- **Adapter returns 401**: set `NINEROUTER_KEY` env var to your 9Router key.
- **Webclaw returns `invalid JSON response`**: adapter not running or port mismatched.
- **Empty scrape result**: site is JS-rendered or anti-bot. Requires Webclaw Cloud API key.
