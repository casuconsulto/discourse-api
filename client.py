#!/usr/bin/env python3
"""Tiny client for the discourse api, for tacitus-shaped hands.

token: ~/.config/discourse/write-token (mode 600, never printed).
api base: DISCOURSE_API_BASE env, default
https://api.casuconsulto.click/discourse.

usage:
  client.py pins
  client.py queue
  client.py by-subject cads entry 20
  client.py post /discourse payload.json
  client.py put /discourse/<id> payload.json
  client.py post /discourse/<id>/publish
"""

import json
import os
import pathlib
import sys
import urllib.request

API = os.environ.get("DISCOURSE_API_BASE",
                     "https://api.casuconsulto.click/discourse")
TOKEN_FILE = pathlib.Path.home() / ".config/discourse/write-token"


def call(method, path, payload=None, auth=True):
    """One api call; returns parsed json. token never leaves the header."""
    headers = {"Content-Type": "application/json"}
    if auth:
        headers["Authorization"] = "Bearer " + TOKEN_FILE.read_text().strip()
    req = urllib.request.Request(
        API + path if path == "" or path.startswith("/") else path,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    cmd, args = argv[0], argv[1:]
    if cmd == "pins":
        out = call("GET", "/pins")
    elif cmd == "queue":
        out = call("GET", "/commentary/queue")
    elif cmd == "by-subject":
        prop, stype, sid = args
        out = call("GET", f"/by-subject?property={prop}"
                          f"&subject_type={stype}&subject_id={sid}")
    elif cmd in ("post", "put"):
        path = args[0]
        if path.startswith("/discourse"):
            path = path[len("/discourse"):]
        payload = (json.loads(pathlib.Path(args[1]).read_text())
                   if len(args) > 1 else {})
        out = call(cmd.upper(), path, payload)
    else:
        print(__doc__)
        return 2
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
