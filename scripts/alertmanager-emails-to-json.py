#!/usr/bin/env python3
"""Turn exported Alertmanager notification emails into the JSON of GET /api/v2/alerts. Read-only.

For teams that only receive alerts by email (no access to the Alertmanager API). Point it at a folder
with one exported email per file (.md, .txt or .eml, the default Alertmanager email template: blocks of
"Labels / key = value" and "Annotations / key = value") and pipe the result into the usual collector:

  python3 scripts/alertmanager-emails-to-json.py ~/mail/alerts --hours 24 > /tmp/alerts.json
  python3 scripts/alertmanager-to-inbox.py --from-json /tmp/alerts.json

An alert counts as active if an email showed it as firing in the last --hours (resolved emails are
often not sent). The fingerprint ignores the volatile suffixes of pod and job names
(`-29412345`, `-7d9f8c6b5-x2k4q`), so a cron job failing every hour stays one alert instead of a new
one at every run; use --keep-volatile to turn that off.
"""
import argparse
import datetime as dt
import email
import email.policy
import email.utils
import hashlib
import json
import re
import sys
from pathlib import Path

LINE_KV = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s=\s(.*?)\s*$")
SECTION = re.compile(r"^\s*\[\d+\]\s+(Firing|Resolved)\s*$", re.I)
WHEN_TEXT = re.compile(r"^\W*(?:Received|Date|Sent)\W*:?\W*\s*(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2})(?::\d{2})?\s*(UTC|Z)?", re.M | re.I)
WHEN_NAME = re.compile(r"(\d{8})T(\d{6})Z")
VOLATILE_KEYS = ("pod", "job_name", "job", "uid", "container_id", "pod_name")
VOLATILE_SUFFIX = [re.compile(r"-[a-z0-9]{8,10}-[a-z0-9]{5}$"), re.compile(r"-\d{6,}(-[a-z0-9]{5})?$"), re.compile(r"-[a-z0-9]{5}$")]


def read_text(path):
    raw = path.read_bytes()
    if path.suffix.lower() == ".eml":
        msg = email.message_from_bytes(raw, policy=email.policy.default)
        part = msg.get_body(preferencelist=("plain", "html"))
        body = part.get_content() if part else ""
        if part and part.get_content_type() == "text/html":
            body = re.sub(r"<br\s*/?>|</(p|div|tr|li|h\d)>", "\n", body, flags=re.I)
            body = re.sub(r"<[^>]+>", "", body)
        return f"Date: {msg.get('date', '')}\n{body}", msg.get("date")
    return raw.decode("utf-8", errors="replace"), None


def when_of(path, text, header_date):
    if header_date:
        try:
            return email.utils.parsedate_to_datetime(header_date).astimezone(dt.timezone.utc)
        except (TypeError, ValueError):
            pass
    m = WHEN_TEXT.search(text)
    if m:
        return dt.datetime.fromisoformat(f"{m.group(1)}T{m.group(2)}").replace(tzinfo=dt.timezone.utc)
    m = WHEN_NAME.search(path.name)
    if m:
        return dt.datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M%S").replace(tzinfo=dt.timezone.utc)
    return dt.datetime.fromtimestamp(path.stat().st_mtime, dt.timezone.utc)


def parse_blocks(text):
    """Yield (state, labels, annotations) for every alert block in one email."""
    state, mode, labels, ann = "firing", None, None, None
    for line in text.splitlines():
        s = line.strip()
        sec = SECTION.match(line)
        if sec:
            if labels:
                yield state, labels, ann or {}
            state, mode, labels, ann = sec.group(1).lower(), None, None, None
            continue
        if s == "Labels":
            if labels:
                yield state, labels, ann or {}
            mode, labels, ann = "labels", {}, {}
            continue
        if s == "Annotations" and labels is not None:
            mode = "ann"
            continue
        m = LINE_KV.match(line)
        if m and mode:
            value = re.sub(r"\s<[^>]+>$", "", m.group(2))  # "url <url>" -> "url"
            (labels if mode == "labels" else ann)[m.group(1)] = value
            continue
        if mode and s:   # any other text closes the block
            mode = None
    if labels:
        yield state, labels, ann or {}


def stable(labels, keep_volatile):
    if keep_volatile:
        return labels
    out = dict(labels)
    for k in VOLATILE_KEYS:
        if k in out:
            for rx in VOLATILE_SUFFIX:
                new = rx.sub("", out[k])
                if new != out[k]:
                    out[k] = new
                    break
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("folder", help="folder with one exported email per file")
    ap.add_argument("--hours", type=float, default=24, help="an alert seen firing within these hours is active (default 24)")
    ap.add_argument("--glob", default="*", help="file pattern (default: *.md, *.txt, *.eml)")
    ap.add_argument("--keep-volatile", action="store_true", help="do not strip pod/job name suffixes from the fingerprint")
    ap.add_argument("-o", "--out", help="write here instead of stdout")
    args = ap.parse_args()

    folder = Path(args.folder).expanduser()
    files = [p for p in folder.glob(args.glob) if p.is_file() and p.suffix.lower() in (".md", ".txt", ".eml")
             and not p.name.upper().startswith(("SUMMARY", "README"))]
    now = dt.datetime.now(dt.timezone.utc)
    since = now - dt.timedelta(hours=args.hours)
    alerts, emails = {}, 0
    for p in sorted(files):
        text, header_date = read_text(p)
        when = when_of(p, text, header_date)
        found = False
        for state, labels, ann in parse_blocks(text):
            found = True
            fp = hashlib.sha1(json.dumps(stable(labels, args.keep_volatile), sort_keys=True).encode()).hexdigest()[:16]
            a = alerts.setdefault(fp, {"first": when, "last": None, "state": state, "labels": labels, "annotations": ann})
            a["first"] = min(a["first"], when)
            if a["last"] is None or when >= a["last"]:
                a.update(last=when, state=state, labels=labels, annotations=ann)
        emails += found

    out = []
    for fp, a in sorted(alerts.items(), key=lambda kv: kv[1]["first"]):
        if a["state"] != "firing" or a["last"] < since:
            continue
        out.append({
            "fingerprint": fp,
            "labels": a["labels"],
            "annotations": a["annotations"],
            "startsAt": a["first"].strftime("%Y-%m-%dT%H:%M:%SZ"),
            "updatedAt": a["last"].strftime("%Y-%m-%dT%H:%M:%SZ"),
            "status": {"state": "active"},
        })
    text = json.dumps(out, indent=1, ensure_ascii=False)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    print(f"alert emails: {len(files)} files, {emails} with alerts, {len(alerts)} distinct alerts, "
          f"{len(out)} firing in the last {args.hours:g}h", file=sys.stderr)


if __name__ == "__main__":
    main()
