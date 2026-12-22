#!/usr/bin/env python3
"""Turn the alert items of the inbox into notes, without an AI: alerts are mechanical.

For every inbox/<source>/*.md written by alertmanager-to-inbox.py:
  - firing   -> create or update notes/<source>/<id>.md (colour from the severity, instances in `meta`)
  - resolved -> set the note to `status: done`
then move the item to inbox/_done/. Fields you edit by hand in the note (owner, ask, reply, why,
doodle, status other than todo/done) are kept. Alerts below --min-severity get no note.

  python3 scripts/alert-inbox-to-notes.py [--source alert] [--min-severity warning]
"""
import argparse
import datetime as dt
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
from _inbox import front_matter  # noqa: E402
import ttobak  # noqa: E402

RANK = {"critical": 0, "error": 1, "warning": 2, "info": 3, "none": 4}
URGENCY = {"critical": "hot", "error": "hot", "warning": "warm", "info": "later"}
WORDS = {   # the status line of a note, in the language of the board (`lang` in the config)
    "en": "{n} instance(s) · since {since}", "it": "{n} istanze · dal {since}",
    "fr": "{n} instance(s) · depuis {since}", "ko": "{n}개 인스턴스 · {since}부터",
    "ja": "{n} インスタンス · {since} から", "zh": "{n} 个实例 · 自 {since}",
    "de": "{n} Instanz(en) · seit {since}", "es": "{n} instancia(s) · desde {since}",
}
OWNED = ("title", "source", "inbox_id", "label", "urgency", "meta", "created")   # rewritten at every update


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--source", default="alert")
    ap.add_argument("--min-severity", default="warning", choices=list(RANK))
    ap.add_argument("--notes")
    ap.add_argument("--inbox")
    args = ap.parse_args()

    cfg = ttobak.load_config()
    notes = ttobak.notes_dir(cfg, args.notes)
    inbox = ttobak.inbox_dir(cfg, args.inbox)
    folder = inbox / args.source
    items = sorted(folder.glob("*.md")) if folder.exists() else []
    stats = {"new": 0, "updated": 0, "closed": 0, "skipped": 0}
    today = dt.date.today().isoformat()

    for item in items:
        meta, body = ttobak.parse_note(item.read_text(encoding="utf-8"))
        target = notes / args.source / item.name
        old_meta, old_body = ({}, "")
        if target.exists():
            old_meta, old_body = ttobak.parse_note(target.read_text(encoding="utf-8"))
        sev = str(meta.get("severity") or "none").lower()
        resolved = meta.get("state") == "resolved"

        if resolved:
            if target.exists():
                old_meta["status"] = "done"
                old_meta["meta"] = f"{old_meta.get('meta') or ''} · resolved {today}".strip(" ·")
                target.write_text(front_matter(old_meta) + old_body.strip() + "\n", encoding="utf-8")
                stats["closed"] += 1
            else:
                stats["skipped"] += 1
        elif RANK.get(sev, 4) > RANK[args.min_severity] and not target.exists():
            stats["skipped"] += 1
        else:
            lines = [ln.strip() for ln in body.splitlines() if ln.strip()]
            summary = lines[0] if lines else ""
            description = lines[1] if len(lines) > 1 and not lines[1].startswith("## ") else ""
            new = {
                "title": meta.get("title") or item.stem,
                "source": args.source,
                "status": old_meta.get("status") if old_meta.get("status") not in (None, "done") else "todo",
                "created": old_meta.get("created") or str(meta.get("since") or today)[:10],
                "owner": old_meta.get("owner", "?"),
                "label": sev,
                "urgency": URGENCY.get(sev, "nodate"),
                "meta": WORDS.get(str(cfg.get("lang", "en"))[:2], WORDS["en"]).format(
                    n=meta.get("instances", "?"), since=str(meta.get("since") or "")[:16].replace("T", " ")),
                "ask": old_meta.get("ask") or summary,
                "why": old_meta.get("why") or description,
                "inbox_id": meta.get("inbox_id"),
            }
            for k, v in old_meta.items():          # keep what the user (or the skill) added
                if k not in new and k not in OWNED:
                    new[k] = v
            for k in ("reply", "doodle"):
                if old_meta.get(k):
                    new[k] = old_meta[k]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(front_matter({k: v for k, v in new.items() if v not in (None, "")}) + body.strip() + "\n",
                              encoding="utf-8")
            stats["updated" if old_meta else "new"] += 1

        done = inbox / "_done" / args.source / item.name
        done.parent.mkdir(parents=True, exist_ok=True)
        item.replace(done)

    print(f"alert notes: {len(items)} item(s) · new {stats['new']}, updated {stats['updated']}, "
          f"closed {stats['closed']}, skipped {stats['skipped']} -> {notes / args.source}")


if __name__ == "__main__":
    main()
