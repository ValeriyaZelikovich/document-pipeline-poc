#!/usr/bin/env bash
set -e
TEXT=$(cat test_documents/small.txt | python -c 'import json,sys; print(json.dumps(sys.stdin.read()))')
curl -s -X POST http://localhost:8080/process \
  -H "Content-Type: application/json" \
  -d "{\"document_id\":\"doc-small\",\"text\":$TEXT}" | jq

echo "Polling status..."
for i in {1..20}; do
  curl -s http://localhost:8080/documents/doc-small/status | jq
  sleep 2
done

echo "Tokens:"
curl -s 'http://localhost:8080/documents/doc-small/tokens?limit=20' | jq
