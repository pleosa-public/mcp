#!/usr/bin/env bash
# Pleosa MCP server over curl. Needs: curl, and PLEOSA_API_KEY in the environment.
# Discovery (initialize, tools/list) needs no key; the key is sent here anyway so the same script works either way.
set -euo pipefail

URL="https://www.pleosa.com/api/v1/mcp"
VERSION="2025-11-25"
: "${PLEOSA_API_KEY:?Set PLEOSA_API_KEY first (Settings -> Developer on pleosa.com)}"

call() { # call '<json-rpc body>'
  curl -sS -X POST "$URL" \
    -H "Authorization: Bearer $PLEOSA_API_KEY" \
    -H "Content-Type: application/json" \
    -H "Accept: application/json" \
    -H "MCP-Protocol-Version: $VERSION" \
    -d "$1"
  echo
}

echo "--- initialize"
call '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"curl-example","version":"1.0.0"}}}'

echo "--- notifications/initialized (answered 202, no body)"
call '{"jsonrpc":"2.0","method":"notifications/initialized"}'

echo "--- tools/list"
call '{"jsonrpc":"2.0","id":2,"method":"tools/list"}'

echo "--- tools/call generate (text-to-image; the job's price is in credits_charged)"
call '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"generate","arguments":{"capability":"text-to-image","input":{"prompt":"a green glass bottle on wet stone","engine":"flash","resolution":"2K"},"idempotency_key":"'"$(uuidgen)"'"}}}'

# Copy the job_id from the answer above, then:
if [ "${1:-}" != "" ]; then
  echo "--- tools/call get_job $1"
  call '{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"get_job","arguments":{"job_id":"'"$1"'"}}}'
fi
# Usage: PLEOSA_API_KEY=... ./curl.sh [JOB_ID]
