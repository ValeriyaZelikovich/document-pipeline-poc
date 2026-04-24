#!/usr/bin/env bash
set -e
if [ ! -f .env ]; then
  cp .env.example .env
  echo "Created .env from .env.example. Edit OPENAI_API_KEY or set USE_FAKE_LLM=true for local demo."
fi
docker compose up --build
