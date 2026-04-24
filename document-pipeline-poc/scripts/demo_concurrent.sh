#!/usr/bin/env bash
set -e
for name in small medium large; do
  TEXT=$(cat test_documents/$name.txt | python -c 'import json,sys; print(json.dumps(sys.stdin.read()))')
  curl -s -X POST http://localhost:8080/process \
    -H "Content-Type: application/json" \
    -d "{\"document_id\":\"doc-$name\",\"text\":$TEXT}" | jq &
done
wait
