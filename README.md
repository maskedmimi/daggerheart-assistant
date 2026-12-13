# Daggerheart GM Assistant

[![CI](https://github.com/maskedmimi/daggerheart-assistant/actions/workflows/ci.yml/badge.svg)](https://github.com/maskedmimi/daggerheart-assistant/actions/workflows/ci.yml)
[![CD](https://github.com/maskedmimi/daggerheart-assistant/actions/workflows/cd.yml/badge.svg)](https://github.com/maskedmimi/daggerheart-assistant/actions/workflows/cd.yml)

A game master assistant for the **Daggerheart** tabletop RPG, built as an exercise in **running an LLM system in production and evaluating it**.
The game is the corpus, not the point: the core code is domain-agnostic, and every major architecture choice is meant to be measured against a golden set.

**Live service:** https://dh-assistant-gn6ylgbuha-ew.a.run.app/health

## Status

| Phase | Content | Status |
|---|---|---|
| 0 | FastAPI skeleton, Docker, Cloud Run, CI/CD | deployed; CI/CD in progress |
| 1 | Rules oracle: hybrid RAG over the SRD, `/ask` with section and page citations | planned |
| 2 | Evaluation: golden set, retrieval metrics on every push, RAGAS, RAG vs full-SRD-in-context | planned |
| 3 | Production hardening: access code, rate limit, cost cap, logging of latency and cost | planned |
| 4 | Agent layer: tools, MCP server, single- vs multi-agent comparison | planned |

## Stack

FastAPI · uv · Docker (multi-stage) · Google Cloud Run (`europe-west1`) · GitHub Actions with Workload Identity Federation (no service account keys).
Planned: Chroma, BM25 + multilingual embeddings, Claude Haiku via LiteLLM, RAGAS, LangGraph.

## Run locally

```bash
uv sync
uv run pytest -v
uv run uvicorn app.main:app --reload --port 8080   # http://localhost:8080/health

docker build -t daggerheart-assistant .
docker run --rm -p 8080:8080 daggerheart-assistant
```

Configuration comes from environment variables: see `.env.example`.

## Docs

- [`docs/vision.md`](docs/vision.md): goals, phases, cost estimates (in French)
- [`docs/decisions.md`](docs/decisions.md): architecture decision log

## License note

This repository contains no Daggerheart content. The source corpus is the Daggerheart SRD by Darrington Press, used under the Darrington Press Community Gaming License (terms to be reviewed before any SRD-derived content is committed). This project is not affiliated with Darrington Press.
