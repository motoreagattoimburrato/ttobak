#!/usr/bin/env python3
"""Collect firing Prometheus Alertmanager alerts into ttobak's inbox: one file per alert group. Read-only.

Hundreds of alert emails usually are a handful of problems. This groups the active alerts
(by alertname and namespace by default) and writes one item per group. When a group stops
firing, its item is rewritten with `state: resolved`, so the ttobak skill can close the note.

Environment:
  ALERTMANAGER_URL     e.g. https://alertmanager.example.com
  ALERTMANAGER_TOKEN   optional Bearer token
  ALERTMANAGER_CA      optional CA file

Usage:
  python3 scripts/alertmanager-to-inbox.py [--group-by alertname,namespace] [--inbox DIR]
  python3 scripts/alertmanager-to-inbox.py --from-json alerts.json     # offline, from GET /api/v2/alerts
"""
import argparse
import hashlib
import json
import os
import re
import ssl
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _inbox import inbox_dir, known_ids, read_item, write_item  # noqa: E402

SEVERITY = {"critical": 0, "error": 1, "warning": 2, "info": 3}
DETAIL_LABELS = ("pod", "job_name", "instance", "persistentvolumeclaim", "deployment", "statefulset", "container", "service")


def fetch(url, token, cafile):
    req = urllib.request.Request(f"{url.rstrip('/')}/api/v2/alerts?active=true&silenced=false&inhibited=false",
                                 headers={"Accept": "application/json"})
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    ctx = ssl.create_default_context(cafile=cafile) if cafile else None
    with urllib.request.urlopen(req, context=ctx, timeout=60) as r:
        return json.load(r)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--group-by", default="alertname,namespace")
    ap.add_argument("--inbox")
    ap.add_argument("--source", default="alert")
    ap.add_argument("--from-json")
    args = ap.parse_args()

    if args.from_json:
        alerts = json.loads(Path(args.from_json).read_text(encoding="utf-8"))
    else:
        url = os.environ.get("ALERTMANAGER_URL")
        if not url:
            sys.exit("set ALERTMANAGER_URL")
        alerts = fetch(url, os.environ.get("ALERTMANAGER_TOKEN"), os.environ.get("ALERTMANAGER_CA"))

    keys = [k.strip() for k in args.group_by.split(",") if k.strip()]
    groups = {}
    for a in alerts:
        labels = a.get("labels", {})
        gid = "-".join(labels.get(k, "none") for k in keys)
        groups.setdefault(gid, []).append(a)

    inbox = inbox_dir(args.inbox)
    count = {"new": 0, "updated": 0, "same": 0, "resolved": 0}
    written = set()
    for gid, items in sorted(groups.items()):
        items.sort(key=lambda a: a.get("startsAt", ""))
        labels = items[0].get("labels", {})
        ann = items[0].get("annotations", {})
        sev = min((a.get("labels", {}).get("severity", "info") for a in items), key=lambda s: SEVERITY.get(s, 9))
        fps = sorted(a.get("fingerprint", json.dumps(a.get("labels", {}), sort_keys=True)) for a in items)
        body = [ann.get("summary") or ann.get("message") or "", "", ann.get("description") or "", "", f"## Instances ({len(items)})"]
        for a in items[:30]:
            lab = a.get("labels", {})
            detail = ", ".join(f"{k}={lab[k]}" for k in DETAIL_LABELS if k in lab) or json.dumps(lab, sort_keys=True)
            body.append(f"- {detail} · since {a.get('startsAt', '')[:16]}")
        if len(items) > 30:
            body.append(f"- … and {len(items) - 30} more")
        fields = {
            "title": " ".join(labels.get(k, "") for k in keys).strip(),
            "state": "firing",
            "severity": sev,
            "instances": len(items),
            "since": items[0].get("startsAt", "")[:16],
            "signature": hashlib.sha1("|".join(fps).encode()).hexdigest()[:12],
        }
        safe = re.sub(r"[^A-Za-z0-9._-]+", "-", gid).strip("-")
        written.add(safe)
        count[write_item(inbox, args.source, gid, fields, "\n".join(body))] += 1

    # groups that stopped firing: tell the skill once
    for gone in known_ids(inbox, args.source) - written:
        old = read_item(inbox, args.source, gone) or ""
        if "state: \"resolved\"" in old:
            continue
        title = re.search(r'^title:\s*"(.*)"', old, re.M)
        write_item(inbox, args.source, gone,
                   {"title": title.group(1) if title else gone, "state": "resolved", "signature": "resolved"},
                   "No longer firing in Alertmanager.")
        count["resolved"] += 1
    print(f"alertmanager: {len(alerts)} alerts in {len(groups)} groups · new {count['new']}, updated {count['updated']}, "
          f"unchanged {count['same']}, resolved {count['resolved']} -> {inbox}")


if __name__ == "__main__":
    main()
