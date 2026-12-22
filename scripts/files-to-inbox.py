#!/usr/bin/env python3
"""Put the text files of a folder into the inbox, one item per file (standard library only).

Use it when another tool already exports one file per ticket, email or report:
the ttobak skill then turns the new or changed ones into notes.

  python scripts/files-to-inbox.py exports/tickets --source ticket
  python scripts/files-to-inbox.py exports/tickets --source ticket --signature '^- \\*\\*Updated:\\*\\*\\s*(.+)$'

The item id is the file name without extension. The signature (what decides "changed") is the
first group of --signature when it matches, else a hash of the whole file.
The title is the first Markdown heading (or the first line), the link the first http(s) URL.
"""
import argparse
import hashlib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _inbox import inbox_dir, write_item  # noqa: E402

URL_RE = re.compile(r"https?://[^\s)>\]]+")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", help="folder with one file per item")
    ap.add_argument("--source", required=True, help="inbox source / board section, e.g. ticket")
    ap.add_argument("--glob", default="*.md", help="which files (default *.md)")
    ap.add_argument("--signature", help="regex whose first group is the change marker (multiline)")
    ap.add_argument("--max-chars", type=int, default=20000, help="cut very long files (default 20000)")
    ap.add_argument("--inbox", help="inbox folder (default from the config)")
    args = ap.parse_args()

    folder = Path(args.folder)
    if not folder.is_dir():
        sys.exit(f"files-to-inbox: {folder} is not a folder")
    sig_re = re.compile(args.signature, re.M) if args.signature else None
    inbox = inbox_dir(args.inbox)
    counts = {"new": 0, "updated": 0, "same": 0}
    files = sorted(p for p in folder.glob(args.glob) if p.is_file())
    for path in files:
        text = path.read_text(encoding="utf-8", errors="replace")
        m = sig_re.search(text) if sig_re else None
        signature = m.group(1).strip() if m else hashlib.sha1(text.encode("utf-8")).hexdigest()[:16]
        heading = next((l.lstrip("# ").strip() for l in text.splitlines() if l.startswith("#")), "")
        title = heading or next((l.strip() for l in text.splitlines() if l.strip()), path.stem)
        url = URL_RE.search(text)
        body = text if len(text) <= args.max_chars else text[:args.max_chars] + "\n\n[... cut ...]\n"
        fields = {"title": title, "file": str(path), "signature": signature}
        if url:
            fields["link"] = url.group(0)
        counts[write_item(inbox, args.source, path.stem, fields, body)] += 1
    print(f"{args.source}: {len(files)} file(s) · new {counts['new']}, updated {counts['updated']}, "
          f"unchanged {counts['same']} -> {inbox / args.source}")


if __name__ == "__main__":
    main()
