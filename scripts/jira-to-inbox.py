#!/usr/bin/env python3
"""Collect Jira issues into ttobak's inbox: one Markdown file per issue. Read-only.

Environment:
  JIRA_URL         https://jira.example.com (Server/Data Center) or https://you.atlassian.net (Cloud)
  JIRA_TOKEN       Server/DC: a personal access token (Bearer). Cloud: an API token (with JIRA_USER).
  JIRA_USER        Cloud only: your account email (Basic auth).
  JIRA_JQL         default: assignee = currentUser() AND statusCategory != Done ORDER BY updated DESC
  JIRA_CA_BUNDLE   optional CA file, e.g. behind a corporate TLS proxy.

Usage:
  python3 scripts/jira-to-inbox.py [--jql "..."] [--inbox DIR] [--comments 5]
  python3 scripts/jira-to-inbox.py --from-json search.json      # offline, from a saved search response
"""
import argparse
import base64
import json
import os
import ssl
import sys
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _inbox import inbox_dir, write_item  # noqa: E402

FIELDS = "summary,status,priority,duedate,updated,created,reporter,assignee,description,comment,labels,issuetype"
DEFAULT_JQL = "assignee = currentUser() AND statusCategory != Done ORDER BY updated DESC"


def adf_text(node):
    """Plain text from Atlassian Document Format (Cloud API v3), or the string itself (v2)."""
    if node is None:
        return ""
    if isinstance(node, str):
        return node
    if isinstance(node, list):
        return "".join(adf_text(n) for n in node)
    text = node.get("text", "") + adf_text(node.get("content"))
    return text + ("\n" if node.get("type") in ("paragraph", "heading", "listItem", "codeBlock") else "")


def request(url, token, user, cafile):
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    if user:
        req.add_header("Authorization", "Basic " + base64.b64encode(f"{user}:{token}".encode()).decode())
    else:
        req.add_header("Authorization", f"Bearer {token}")
    ctx = ssl.create_default_context(cafile=cafile) if cafile else None
    with urllib.request.urlopen(req, context=ctx, timeout=60) as r:
        return json.load(r)


def fetch(base, jql, token, user, cafile):
    cloud = base.endswith(".atlassian.net")
    issues, start, page_token = [], 0, None
    while True:
        params = {"jql": jql, "fields": FIELDS, "maxResults": 100}
        if cloud:
            if page_token:
                params["nextPageToken"] = page_token
            data = request(f"{base}/rest/api/3/search/jql?{urllib.parse.urlencode(params)}", token, user, cafile)
            issues += data.get("issues", [])
            page_token = data.get("nextPageToken")
            if not page_token:
                return issues
        else:
            params["startAt"] = start
            data = request(f"{base}/rest/api/2/search?{urllib.parse.urlencode(params)}", token, user, cafile)
            issues += data.get("issues", [])
            start += len(data.get("issues", []))
            if not data.get("issues") or start >= data.get("total", 0):
                return issues


def name(person):
    return (person or {}).get("displayName") or ""


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--jql", default=os.environ.get("JIRA_JQL", DEFAULT_JQL))
    ap.add_argument("--inbox", help="inbox folder (default: $TTOBAK_INBOX or inbox_dir in ttobak.json)")
    ap.add_argument("--source", default="ticket", help="ttobak section key (default: ticket)")
    ap.add_argument("--comments", type=int, default=5, help="last N comments to keep")
    ap.add_argument("--from-json", help="read a saved /search response instead of calling Jira")
    args = ap.parse_args()

    base = os.environ.get("JIRA_URL", "https://jira.example.com").rstrip("/")
    if args.from_json:
        issues = json.loads(Path(args.from_json).read_text(encoding="utf-8")).get("issues", [])
    else:
        token = os.environ.get("JIRA_TOKEN")
        if not os.environ.get("JIRA_URL") or not token:
            sys.exit("set JIRA_URL and JIRA_TOKEN (and JIRA_USER for Jira Cloud)")
        issues = fetch(base, args.jql, token, os.environ.get("JIRA_USER"), os.environ.get("JIRA_CA_BUNDLE"))

    inbox = inbox_dir(args.inbox)
    count = {"new": 0, "updated": 0, "same": 0}
    for it in issues:
        f = it.get("fields", {})
        comments = (f.get("comment") or {}).get("comments", [])
        body = ["## Description", "", adf_text(f.get("description")).strip() or "(empty)"]
        if comments:
            body += ["", f"## Last comments ({len(comments)} in total)"]
            for c in comments[-args.comments:]:
                body += ["", f"### {name(c.get('author'))} · {str(c.get('created', ''))[:16]}", adf_text(c.get("body")).strip()]
        fields = {
            "ref": it["key"],
            "url": f"{base}/browse/{it['key']}",
            "title": f.get("summary"),
            "type": (f.get("issuetype") or {}).get("name"),
            "status": (f.get("status") or {}).get("name"),
            "priority": (f.get("priority") or {}).get("name"),
            "due": f.get("duedate"),
            "created": str(f.get("created", ""))[:10],
            "updated": str(f.get("updated", ""))[:16],
            "reporter": name(f.get("reporter")),
            "assignee": name(f.get("assignee")),
            "comments": len(comments),
            "signature": f"{f.get('updated')}|{len(comments)}",
        }
        count[write_item(inbox, args.source, it["key"], fields, "\n".join(body))] += 1
    print(f"jira: {len(issues)} issues · new {count['new']}, updated {count['updated']}, unchanged {count['same']} -> {inbox}")


if __name__ == "__main__":
    main()
