#!/usr/bin/env python3
import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE_URL = os.environ.get("OPENVIKING_BASE_URL", "https://openviking.hermes.local").rstrip("/")
API_KEY = os.environ.get("OPENVIKING_API_KEY", "")
ACCOUNT = os.environ.get("OPENVIKING_ACCOUNT", "default")
USER = os.environ.get("OPENVIKING_USER", "hermes")
AGENT = os.environ.get("OPENVIKING_AGENT", "seemaull")

def headers(content_type=True):
    h = {
        "x-api-key": API_KEY,
        "X-OpenViking-Account": ACCOUNT,
        "X-OpenViking-User": USER,
        "X-OpenViking-Agent": AGENT,
    }
    if content_type:
        h["Content-Type"] = "application/json"
    return h

def request(method, path, payload=None, timeout=90):
    data = None
    h = headers(content_type=payload is not None)
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    req = urllib.request.Request(
        BASE_URL + path,
        data=data,
        method=method,
        headers=h,
    )

    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read().decode("utf-8", errors="replace")
            try:
                return r.status, json.loads(body)
            except Exception:
                return r.status, body
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        try:
            body = json.loads(body)
        except Exception:
            pass
        return e.code, body

def normalize_uri(uri):
    if uri.startswith("viking://"):
        return uri
    return "viking://resources/" + uri.lstrip("/")

def cmd_health(args):
    status, body = request("GET", "/api/v1/debug/health", payload=None)
    print(json.dumps({"http_status": status, "body": body}, indent=2, ensure_ascii=False))

def cmd_write(args):
    content = args.content
    if args.file:
        content = Path(args.file).read_text(encoding="utf-8")

    uri = normalize_uri(args.uri)

    # create first; if already exists, replace
    payload = {
        "uri": uri,
        "content": content,
        "mode": "create",
        "wait": args.wait,
        "timeout": args.timeout,
    }
    status, body = request("POST", "/api/v1/content/write", payload)

    if status in (400, 404, 409):
        payload["mode"] = "replace"
        status, body = request("POST", "/api/v1/content/write", payload)

    print(json.dumps({"http_status": status, "body": body}, indent=2, ensure_ascii=False))

def cmd_read(args):
    uri = normalize_uri(args.uri)
    qs = urllib.parse.urlencode({"uri": uri})
    status, body = request("GET", "/api/v1/content/read?" + qs, payload=None)
    print(json.dumps({"http_status": status, "body": body}, indent=2, ensure_ascii=False))

def cmd_search(args):
    target = args.target_uri
    if target:
        target = normalize_uri(target)

    payload = {
        "query": args.query,
        "target_uri": target,
        "limit": args.limit,
        "include_provenance": args.provenance,
    }
    status, body = request("POST", "/api/v1/search/search", payload)
    print(json.dumps({"http_status": status, "body": body}, indent=2, ensure_ascii=False)[:12000])

def main():
    parser = argparse.ArgumentParser(description="OpenViking helper for Hermes")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("health")
    p.set_defaults(func=cmd_health)

    p = sub.add_parser("write")
    p.add_argument("uri")
    p.add_argument("--file")
    p.add_argument("--content", default="")
    p.add_argument("--wait", action="store_true")
    p.add_argument("--timeout", type=float, default=60)
    p.set_defaults(func=cmd_write)

    p = sub.add_parser("read")
    p.add_argument("uri")
    p.set_defaults(func=cmd_read)

    p = sub.add_parser("search")
    p.add_argument("query")
    p.add_argument("--target-uri", default="")
    p.add_argument("--limit", type=int, default=5)
    p.add_argument("--provenance", action="store_true")
    p.set_defaults(func=cmd_search)

    args = parser.parse_args()

    if not API_KEY:
        print("OPENVIKING_API_KEY is not set", file=sys.stderr)
        sys.exit(2)

    args.func(args)

if __name__ == "__main__":
    main()
