"""Pleosa MCP server from Python 3 (standard library only).

Run: PLEOSA_API_KEY=... python3 python_example.py
"""
import json
import os
import time
import urllib.error
import urllib.request
import uuid

URL = "https://www.pleosa.com/api/v1/mcp"
VERSION = "2025-11-25"
KEY = os.environ.get("PLEOSA_API_KEY")
if not KEY:
    raise SystemExit("Set PLEOSA_API_KEY first (Settings -> Developer on pleosa.com).")

_next_id = 0


def rpc(method, params=None):
    global _next_id
    _next_id += 1
    body = {"jsonrpc": "2.0", "id": _next_id, "method": method}
    if params is not None:
        body["params"] = params
    request = urllib.request.Request(
        URL,
        data=json.dumps(body).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {KEY}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "MCP-Protocol-Version": VERSION,
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            message = json.load(response)
    except urllib.error.HTTPError as error:  # protocol errors can come with a 4xx and a JSON body
        message = json.load(error)
    if "error" in message:
        raise RuntimeError(f"{message['error']['code']}: {message['error']['message']}")
    return message["result"]


def call_tool(name, arguments):
    result = rpc("tools/call", {"name": name, "arguments": arguments})
    data = result.get("structuredContent") or json.loads(result["content"][0]["text"])
    if result.get("isError"):
        raise RuntimeError(f"Tool refused: {data}")
    return data


print("initialize:", rpc("initialize", {
    "protocolVersion": VERSION,
    "capabilities": {},
    "clientInfo": {"name": "python-example", "version": "1.0.0"},
})["serverInfo"])

print("tools:", [tool["name"] for tool in rpc("tools/list")["tools"]])

job = call_tool("generate", {
    "capability": "text-to-image",
    "input": {"prompt": "a green glass bottle on wet stone", "engine": "flash", "resolution": "2K"},
    "idempotency_key": str(uuid.uuid4()),  # reuse the same value if you retry this call
})
print("started:", job)  # job_id, status "processing", credits_charged

while True:
    time.sleep(3)
    state = call_tool("get_job", {"job_id": job["job_id"]})
    print("status:", state["status"])
    if state["status"] != "processing":
        print(state)  # result holds the file addresses; credits_charged is what was kept
        break
