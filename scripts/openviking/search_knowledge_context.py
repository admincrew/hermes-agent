#!/usr/bin/env python3
import json
import os
import subprocess
import sys

HOME = os.path.expanduser("~")
CLIENT = os.path.join(HOME, ".hermes/hermes-agent/scripts/openviking/openviking_client.py")

query = " ".join(sys.argv[1:]).strip()
log_path = os.path.join(HOME, ".hermes/logs/openviking-retrieval.log")
os.makedirs(os.path.dirname(log_path), exist_ok=True)
with open(log_path, "a") as log:
    log.write(f"QUERY: {query}\n")
if not query:
    print("Usage: search_knowledge_context.py <query>", file=sys.stderr)
    sys.exit(2)

search_cmd = [
    CLIENT,
    "search",
    query,
    "--target-uri",
    "runbooks/hermes",
    "--limit",
    "5",
    "--provenance",
]

search = subprocess.run(search_cmd, text=True, capture_output=True, timeout=20)
if search.returncode != 0:
    print(search.stderr[:1000], file=sys.stderr)
    sys.exit(search.returncode)

data = json.loads(search.stdout)
resources = (((data or {}).get("body") or {}).get("result") or {}).get("resources") or []

hits = []
for item in resources:
    uri = item.get("uri") or ""
    if not uri or uri.endswith("/.overview.md"):
        continue
    hits.append(uri)
    if len(hits) >= 3:
        break

out = []
out.append("[OpenViking retrieved context]")
out.append(f"Query: {query}")
out.append("")

for uri in hits:
    read_cmd = [CLIENT, "read", uri]
    read = subprocess.run(read_cmd, text=True, capture_output=True, timeout=20)
    if read.returncode != 0:
        continue
    try:
        body = json.loads(read.stdout)
        content = ((body or {}).get("body") or {}).get("result") or ""
    except Exception:
        content = ""
    content = str(content).strip()
    if len(content) > 1800:
        content = content[:1800] + "\n...[truncated]"
    out.append(f"## {uri}")
    out.append(content)
    out.append("")

print("\n".join(out).strip())
