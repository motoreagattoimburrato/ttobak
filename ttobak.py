#!/usr/bin/env python3
"""ttobak — a cozy sticky-note board built from Markdown files.

Every note is one Markdown file with a small YAML front matter block.
This script turns the notes folder into site/data.js, which site/index.html shows.
Standard library only; Python 3.8+.

Usage:
  python3 ttobak.py build [--out DIR]        # notes -> site/data.js (or a static copy in DIR)
  python3 ttobak.py serve [--port 8888]      # serve site/ on 127.0.0.1, rebuilding on every page load
  python3 ttobak.py new "Title" [--source chat] [--due 2026-12-18]
  python3 ttobak.py check                    # validate the notes without writing anything
  python3 ttobak.py inbox [--done FILE...]   # list raw items from the collectors, or move processed ones to _done

Common options:
  --notes DIR   notes folder (default: $TTOBAK_NOTES, then "notes_dir" in ttobak.json)
  --inbox DIR   inbox folder (default: $TTOBAK_INBOX, then "inbox_dir" in ttobak.json)
"""
import argparse
import datetime as dt
import shutil
import http.server
import json
import os
import re
import sys
import textwrap
from pathlib import Path

__version__ = "0.1.0"

# When packaged as a single binary (PyInstaller), the page is bundled inside the executable
# and ttobak.json / relative folders are looked up in the current directory.
FROZEN = getattr(sys, "frozen", False)
SITE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / "site"
ROOT = Path.cwd() if FROZEN else Path(__file__).resolve().parent
# ttobak.local.json (your private copy, ignored by git) wins over the shared ttobak.json
CONFIG_FILE = next((p for p in (ROOT / "ttobak.local.json", ROOT / "ttobak.json") if p.exists()), ROOT / "ttobak.json")
if os.environ.get("TTOBAK_CONFIG"):   # also when imported by the scripts in scripts/
    CONFIG_FILE = Path(os.path.expanduser(os.environ["TTOBAK_CONFIG"])).resolve()
    ROOT = CONFIG_FILE.parent

STATUSES = {
    "todo": "todo", "open": "todo",
    "waiting": "waiting", "blocked": "waiting",
    "done": "done", "closed": "done",
    # low impact, kept for later: shown folded at the bottom, not counted as open
    "background": "background", "parked": "background", "someday": "background",
}
# languages of the page (the texts live in site/app.js); `lang` in the config is the default one
LANGS = ("en", "it", "fr", "ko", "ja", "zh", "de", "es")
PREF_KEYS = ("title", "subtitle", "lang")      # what the page itself may change (click the title, pick a language)
PREF_MAX = 80
URGENCIES = {"hot", "warm", "later", "nodate", "wait"}
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


# ── config ───────────────────────────────────────────────────────────────
def load_config(with_prefs=True):
    cfg = {"title": "Things to do", "subtitle": "할 일", "lang": "en", "notes_dir": "notes", "sections": []}
    if CONFIG_FILE.exists():
        cfg.update(json.loads(CONFIG_FILE.read_text(encoding="utf-8")))
    if with_prefs:
        cfg.update(load_prefs())
    return cfg


def prefs_file():
    """What you change from the page (title, subtitle, language) is kept next to the config, ignored by git."""
    return CONFIG_FILE.parent / "ttobak.prefs.json"


def load_prefs():
    try:
        raw = json.loads(prefs_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return clean_prefs(raw) if isinstance(raw, dict) else {}


def clean_prefs(raw):
    """Keep only known keys with sane values; an empty string means 'back to the config value'."""
    out = {}
    for k in PREF_KEYS:
        v = raw.get(k)
        if not isinstance(v, str):
            continue
        v = " ".join(v.split())[:PREF_MAX]
        if k == "lang" and v and v not in LANGS:
            continue
        out[k] = v
    return out


def save_prefs(changes):
    """Merge `changes` into the prefs file; an empty value removes the key. Returns the prefs now stored."""
    prefs = load_prefs()
    for k, v in clean_prefs(changes).items():
        if v:
            prefs[k] = v
        else:
            prefs.pop(k, None)
    path = prefs_file()
    if prefs:
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(prefs, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        tmp.replace(path)
    elif path.exists():
        path.unlink()
    return prefs


def notes_dir(cfg, override=None):
    raw = override or os.environ.get("TTOBAK_NOTES") or cfg.get("notes_dir") or "notes"
    p = Path(os.path.expanduser(raw))
    return p if p.is_absolute() else (ROOT / p)


def inbox_dir(cfg, override=None):
    raw = override or os.environ.get("TTOBAK_INBOX") or cfg.get("inbox_dir") or "inbox"
    p = Path(os.path.expanduser(raw))
    return p if p.is_absolute() else (ROOT / p)


# ── a tiny front matter parser (the YAML subset the notes use) ───────────
def parse_scalar(v):
    v = v.strip()
    if v in ("", "~", "null"):
        return None
    if v in ("true", "yes"):
        return True
    if v in ("false", "no"):
        return False
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        inner = v[1:-1]
        if v[0] == '"':
            inner = inner.replace('\\"', '"').replace("\\n", "\n").replace("\\\\", "\\")
        else:
            inner = inner.replace("''", "'")
        return inner
    if v.startswith("[") and v.endswith("]"):
        return [parse_scalar(x) for x in v[1:-1].split(",") if x.strip()]
    return v


def parse_note(text):
    """Return (meta, body). Supports `key: value`, quoted values, [a, b] lists and | or > blocks."""
    text = text.lstrip("﻿")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text.strip()
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        raise ValueError("front matter is not closed with ---")
    meta, i = {}, 1
    while i < end:
        line = lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        m = re.match(r"^([A-Za-z_][\w-]*)\s*:\s?(.*)$", line)
        if not m:
            raise ValueError(f"line {i + 1}: cannot read {line!r}")
        key, val = m.group(1), m.group(2)
        if val.strip() in ("|", "|-", ">", ">-"):
            block = []
            i += 1
            while i < end and (lines[i].startswith((" ", "\t")) or not lines[i].strip()):
                block.append(lines[i])
                i += 1
            txt = textwrap.dedent("\n".join(block)).strip("\n")
            if val.strip().startswith(">"):
                txt = "\n\n".join(" ".join(p.split("\n")) for p in txt.split("\n\n"))
            meta[key] = txt
            continue
        meta[key] = parse_scalar(val)
        i += 1
    return meta, "\n".join(lines[end + 1:]).strip("\n")


# ── notes ────────────────────────────────────────────────────────────────
def load_notes(folder):
    notes, problems = [], []
    if not folder.exists():
        problems.append(f"notes folder not found: {folder}")
        return notes, problems
    for p in sorted(folder.rglob("*.md")):
        if p.name.startswith(("_", ".")) or p.name.lower() == "readme.md":
            continue
        rel = p.relative_to(folder).as_posix()
        try:
            meta, body = parse_note(p.read_text(encoding="utf-8"))
        except (ValueError, UnicodeDecodeError) as e:
            problems.append(f"{rel}: {e}")
            continue
        n = {k.replace("-", "_"): v for k, v in meta.items()}
        n["id"] = str(n.get("id") or rel[:-3])
        n["file"] = rel
        n["source"] = str(n.get("source") or (rel.split("/")[0] if "/" in rel else "other")).lower()
        if not n.get("title"):
            h1 = re.search(r"^#\s+(.+)$", body, re.M)
            n["title"] = h1.group(1).strip() if h1 else p.stem
            problems.append(f"{rel}: no title, using {n['title']!r}")
        status = str(n.get("status") or "todo").strip().lower()
        if status not in STATUSES:
            problems.append(f"{rel}: unknown status {status!r}, using todo")
        n["status"] = STATUSES.get(status, "todo")
        due = n.get("due")
        if due is not None:
            due = str(due)
            if DATE_RE.match(due):
                n["due"] = due
            else:
                problems.append(f"{rel}: due {due!r} is not YYYY-MM-DD, moved to due_note")
                n["due"], n["due_note"] = None, n.get("due_note") or due
        if n.get("urgency") and n["urgency"] not in URGENCIES:
            problems.append(f"{rel}: unknown urgency {n['urgency']!r}, ignored")
            n["urgency"] = None
        n["original"] = body
        notes.append(n)
    ids = [n["id"] for n in notes]
    for dup in sorted({x for x in ids if ids.count(x) > 1}):
        problems.append(f"duplicate id {dup!r}")
    return notes, problems


def make_data(args):
    """Return (data.js text, notes, problems, notes folder)."""
    cfg = load_config()
    folder = notes_dir(cfg, args.notes)
    notes, problems = load_notes(folder)
    public_cfg = {k: v for k, v in cfg.items() if k not in ("notes_dir", "inbox_dir", "chats_dir")}
    base = load_config(with_prefs=False)
    public_cfg["defaults"] = {k: base.get(k, "") for k in PREF_KEYS}   # what "reset" goes back to
    data = {"generated": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "config": public_cfg, "notes": notes}
    js = "// generated by ttobak — do not edit\nwindow.TTOBAK = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n"
    return js, notes, problems, folder


def report(notes, problems, folder, target):
    open_ = sum(1 for n in notes if n["status"] not in ("done", "background"))
    bg = sum(1 for n in notes if n["status"] == "background")
    print(f"ttobak: {len(notes)} notes ({open_} open, {bg} in background) from {folder} -> {target}")
    for p in problems:
        print(f"  ! {p}", file=sys.stderr)


def build(args):
    """Write data.js next to the page. With --out (or in the binary) copy the whole page there first."""
    out = Path(args.out).resolve() if getattr(args, "out", None) else (ROOT / "ttobak-site" if FROZEN else SITE)
    if out != SITE:
        shutil.copytree(SITE, out, dirs_exist_ok=True, ignore=shutil.ignore_patterns("data.js", "data.tmp"))
    js, notes, problems, folder = make_data(args)
    tmp = out / "data.tmp"
    tmp.write_text(js, encoding="utf-8")
    tmp.replace(out / "data.js")
    report(notes, problems, folder, out / "index.html")
    return 0


def check(args):
    cfg = load_config()
    folder = notes_dir(cfg, args.notes)
    notes, problems = load_notes(folder)
    print(f"ttobak: {len(notes)} notes in {folder}, {len(problems)} problem(s)")
    for p in problems:
        print(f"  ! {p}")
    return 1 if problems else 0


def serve(args):
    """Serve the page on 127.0.0.1 only; data.js is generated in memory at every request."""
    _, notes, problems, folder = make_data(args)
    report(notes, problems, folder, f"http://127.0.0.1:{args.port}/")

    # Only answer to requests addressed to this machine by name: a web page on the internet cannot
    # reach the board by pointing its own host name at 127.0.0.1 (DNS rebinding).
    allowed = {"127.0.0.1", "localhost", "::1"} | {h.strip().lower() for h in os.environ.get("TTOBAK_ALLOWED_HOSTS", "").split(",") if h.strip()}

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=str(SITE), **k)

        def host_ok(self):
            host = self.headers.get("Host", "").strip().lower()
            host = host[1:host.index("]")] if host.startswith("[") and "]" in host else host.rsplit(":", 1)[0] if host.count(":") == 1 else host
            if host in allowed:
                return True
            self.send_error(403, "unknown host name")
            return False

        def do_POST(self):
            """The page saves its title, subtitle and language here (nothing else can be written)."""
            if not self.host_ok():
                return
            ok = (self.path.split("?")[0] == "/prefs" and self.headers.get("X-Ttobak") == "1"
                  and self.headers.get("Content-Type", "").split(";")[0].strip() == "application/json")
            try:
                size = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                size = -1
            if not ok or not 0 < size <= 4096:
                self.send_error(400, "bad request")
                return
            try:
                changes = json.loads(self.rfile.read(size).decode("utf-8"))
                if not isinstance(changes, dict):
                    raise ValueError("not an object")
                body = json.dumps(save_prefs(changes)).encode("utf-8")
            except (ValueError, OSError) as e:
                self.send_error(400, str(e)[:80])
                return
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if not self.host_ok():
                return
            if self.path.split("?")[0] == "/data.js":
                body = make_data(args)[0].encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/javascript; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            super().do_GET()

        def end_headers(self):
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

        def log_message(self, *a):
            pass

    srv = http.server.ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"ttobak: serving on http://{args.host}:{args.port}/  (Ctrl+C to stop)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print()
    return 0


def new(args):
    cfg = load_config(with_prefs=False)
    folder = notes_dir(cfg, args.notes)
    today = dt.date.today().isoformat()
    slug = re.sub(r"[^a-z0-9]+", "-", args.title.lower()).strip("-")[:50] or "note"
    path = folder / args.source / f"{today}-{slug}.md"
    if path.exists():
        print(f"ttobak: {path} already exists", file=sys.stderr)
        return 1
    path.parent.mkdir(parents=True, exist_ok=True)
    title = args.title.replace('"', '\\"')
    path.write_text(textwrap.dedent(f"""\
        ---
        title: "{title}"
        source: {args.source}
        status: todo
        created: {today}
        due: {args.due or ""}
        owner: "?"
        ask:
        reply:
        ---
        Paste the original message here.
        """), encoding="utf-8")
    print(f"ttobak: created {path}")
    return 0


def inbox(args):
    """List the raw items waiting in the inbox, or move processed ones to inbox/_done/."""
    folder = inbox_dir(load_config(), args.inbox)
    if args.done:
        for f in args.done:
            p = Path(f)
            p = p if p.is_absolute() else (folder / p if (folder / p).exists() else Path.cwd() / p)
            rel = p.resolve().relative_to(folder.resolve())
            if rel.parts[0] == "_done":
                continue
            target = folder / "_done" / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            p.replace(target)
            print(f"ttobak: {rel.as_posix()} -> _done/")
        return 0
    items = sorted(p for p in folder.rglob("*.md") if "_done" not in p.relative_to(folder).parts) if folder.exists() else []
    print(f"ttobak: {len(items)} item(s) waiting in {folder}")
    for p in items:
        print(f"  {p.relative_to(folder).as_posix()}")
    return 0


def main(argv=None):
    global ROOT, CONFIG_FILE
    ap = argparse.ArgumentParser(prog="ttobak", description="A cozy sticky-note board built from Markdown files.")
    ap.add_argument("--version", action="version", version=f"ttobak {__version__}")
    ap.add_argument("--config", help="path of ttobak.json (default: next to ttobak.py, or the current folder for the binary)")
    ap.add_argument("--notes", help="notes folder (default: $TTOBAK_NOTES or notes_dir in ttobak.json)")
    ap.add_argument("--inbox", help="inbox folder (default: $TTOBAK_INBOX or inbox_dir in ttobak.json)")
    sp = ap.add_subparsers(dest="cmd", required=True)
    i = sp.add_parser("inbox", help="list raw items from the collectors, or move processed ones to _done")
    i.add_argument("--done", nargs="+", metavar="FILE", help="items to move to inbox/_done/")
    b = sp.add_parser("build", help="write data.js (and, with --out, a copy of the page) from the notes")
    b.add_argument("--out", help="folder for a static copy of the board (default: site/, or ./ttobak-site for the binary)")
    sp.add_parser("check", help="validate the notes")
    s = sp.add_parser("serve", help="serve the board locally")
    s.add_argument("--port", type=int, default=int(os.environ.get("TTOBAK_PORT", 8888)))
    s.add_argument("--host", default=os.environ.get("TTOBAK_HOST", "127.0.0.1"),
                   help="address to bind (default 127.0.0.1; only change it inside a container)")
    n = sp.add_parser("new", help="create an empty note")
    n.add_argument("title")
    n.add_argument("--source", default="chat")
    n.add_argument("--due", help="YYYY-MM-DD")
    args = ap.parse_args(argv)
    cfg_path = args.config or os.environ.get("TTOBAK_CONFIG")
    if cfg_path:
        CONFIG_FILE = Path(os.path.expanduser(cfg_path)).resolve()
        ROOT = CONFIG_FILE.parent
    return {"build": build, "check": check, "serve": serve, "new": new, "inbox": inbox}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
