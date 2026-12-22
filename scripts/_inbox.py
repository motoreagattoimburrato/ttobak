"""Shared helpers for the ttobak collectors: write raw items into the inbox only when they changed.

Inbox layout (default <repo>/inbox, or $TTOBAK_INBOX, or "inbox_dir" in ttobak.json):
  inbox/<source>/<id>.md        new or changed items, waiting for the ttobak skill
  inbox/_done/<source>/<id>.md  items the skill already turned into notes
An item is written again (and taken out of _done) only when its `signature` changes.
"""
import datetime as dt
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent   # the folder with ttobak.py and the config
SIG_RE = re.compile(r'^signature:\s*"?(.*?)"?\s*$', re.M)


def inbox_dir(override=None):
    raw = override or os.environ.get("TTOBAK_INBOX")
    base = ROOT
    if not raw:
        cfg = config_file()
        base = cfg.parent
        raw = json.loads(cfg.read_text(encoding="utf-8")).get("inbox_dir", "inbox") if cfg.exists() else "inbox"
    p = Path(os.path.expanduser(raw))
    return p if p.is_absolute() else base / p


def config_file():
    """$TTOBAK_CONFIG, else ttobak.local.json (private, ignored by git), else ttobak.json."""
    if os.environ.get("TTOBAK_CONFIG"):
        return Path(os.path.expanduser(os.environ["TTOBAK_CONFIG"])).resolve()
    return next((p for p in (ROOT / "ttobak.local.json", ROOT / "ttobak.json") if p.exists()), ROOT / "ttobak.json")


def q(value):
    """Quote a value for the front matter."""
    if value is None:
        return ""
    s = str(value).replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ")
    return f'"{s}"'


def front_matter(fields):
    lines = ["---"]
    for k, v in fields.items():
        if isinstance(v, bool):
            v = "true" if v else "false"
        elif isinstance(v, (int, float)):
            v = str(v)
        else:
            v = q(v)
        lines.append(f"{k}: {v}")
    lines.append("---")
    return "\n".join(lines) + "\n"


def write_item(inbox, source, item_id, fields, body):
    """Write inbox/<source>/<item_id>.md if its signature changed. Returns 'new', 'updated' or 'same'."""
    safe = re.sub(r"[^A-Za-z0-9._-]+", "-", item_id).strip("-")
    pending = inbox / source / f"{safe}.md"
    done = inbox / "_done" / source / f"{safe}.md"
    old = pending if pending.exists() else done if done.exists() else None
    if old:
        m = SIG_RE.search(old.read_text(encoding="utf-8"))
        if m and m.group(1) == str(fields.get("signature")):
            return "same"
    fields = {"inbox_id": f"{source}/{safe}", "source": source, **fields,
              "collected": dt.datetime.now().strftime("%Y-%m-%dT%H:%M")}
    pending.parent.mkdir(parents=True, exist_ok=True)
    pending.write_text(front_matter(fields) + body.strip() + "\n", encoding="utf-8")
    if done.exists():
        done.unlink()
    return "updated" if old else "new"


def known_ids(inbox, source):
    """Ids of the items already in the inbox (pending or done) for one source."""
    ids = set()
    for folder in (inbox / source, inbox / "_done" / source):
        if folder.exists():
            ids.update(p.stem for p in folder.glob("*.md"))
    return ids


def read_item(inbox, source, item_id):
    for p in (inbox / source / f"{item_id}.md", inbox / "_done" / source / f"{item_id}.md"):
        if p.exists():
            return p.read_text(encoding="utf-8")
    return None
