#!/usr/bin/env python3
import argparse
import os
import subprocess
from pathlib import Path

CLIENT = Path.home() / ".hermes/hermes-agent/scripts/openviking/openviking_client.py"

DEFAULT_MAPPINGS = [
    (Path.home() / ".hermes/runbooks", "runbooks"),
    (Path.home() / ".hermes/maintenance-notes", "maintenance-notes"),
]

def iter_docs(root):
    for p in sorted(root.rglob("*")):
        if p.is_file() and p.suffix.lower() in {".md", ".txt", ".json", ".yaml", ".yml", ".toml"}:
            yield p

def sync_one(path, local_root, remote_root, wait):
    rel = path.relative_to(local_root).as_posix()
    uri = f"{remote_root}/{rel}"
    cmd = [str(CLIENT), "write", uri, "--file", str(path)]
    if wait:
        cmd.append("--wait")
    print("sync", path, "->", uri)
    subprocess.run(cmd, check=True)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wait", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--root", action="append", help="Mapping local_path=remote_prefix, can repeat")
    args = ap.parse_args()

    mappings = []
    if args.root:
        for item in args.root:
            local, remote = item.split("=", 1)
            mappings.append((Path(local).expanduser(), remote.strip("/")))
    else:
        mappings = DEFAULT_MAPPINGS

    for local_root, remote_root in mappings:
        if not local_root.exists():
            print("skip missing", local_root)
            continue
        for path in iter_docs(local_root):
            rel = path.relative_to(local_root).as_posix()
            uri = f"{remote_root}/{rel}"
            if args.dry_run:
                print("would sync", path, "->", uri)
            else:
                sync_one(path, local_root, remote_root, args.wait)

if __name__ == "__main__":
    main()
