#!/usr/bin/env bash
set -euo pipefail

QUERY="${*:-}"
if [ -z "$QUERY" ]; then
  echo "Usage: search_knowledge.sh <query>" >&2
  exit 2
fi

set -a
. "$HOME/.hermes/openviking.env"
set +a

"$HOME/.hermes/hermes-agent/scripts/openviking/openviking_client.py" search \
  "$QUERY" \
  --target-uri runbooks/hermes \
  --limit 8 \
  --provenance
