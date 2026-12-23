<p align="center">
  <img src="docs/logo.png" width="560" alt="ttobak 또박또박 — a smiling sticky note holding a pencil">
</p>

<h1 align="center">ttobak <sub><sup>또박또박</sup></sub></h1>

<p align="center">
  <strong>A tiny, 귀여운 (cute) issue tracker that works with Claude skills.</strong><br>
  <em>A cozy sticky-note board for the requests that reach you from everywhere —<br>
  and for the to-dos that shouldn't live in your ticket system.</em>
</p>

<p align="center">
  <img src="docs/screenshots/board.png" width="860" alt="the ttobak board: pastel sticky notes in sections, with washi tape and doodle stickers">
</p>

**ttobak** (또박또박, Korean for *neatly, one stroke at a time*) collects the requests that reach you
through chats, emails, tickets and alerts, has an AI assistant boil each one down to a few lines, and
shows them as pastel sticky notes ordered by what is due first. Every note is a small Markdown file,
so you own your data and can read it with any editor.

> [!IMPORTANT]
> **ttobak is a local, single-user tool.** It runs on your computer, listens only on
> `127.0.0.1`, has no login and no server side. Your notes never leave your machine (the only
> thing the page downloads from the internet are two fonts). Do not expose it on a network or
> publish your board: see [SECURITY.md](SECURITY.md).

- [Why ttobak](#why-ttobak)
- [What it helps you do](#what-it-helps-you-do) · [Screenshots](#screenshots)
- [How it works](#how-it-works)
- [Quick start](#quick-start): [from source](#from-source) · [launcher scripts](#launcher-scripts) · [single binary](#single-binary) · [Docker](#docker)
- [Configuration](#configuration)
- [Feeding the board](#feeding-the-board): [by hand](#1-by-hand) · [Claude skill](#2-paste-it-to-claude-the-ttobak-skill) · [collectors](#3-collectors-outlook-jira-alertmanager) · [MCP servers](#4-mcp-servers) · [your own script](#5-write-your-own-collector)
- [Run your own instance](#run-your-own-instance-how-the-author-uses-it) · [A day with ttobak](#a-day-with-ttobak)
- [Note format](#note-format)
- [Doodles](#doodles) · [Privacy](#keep-your-notes-private)
- [Development and releases](#development-and-releases) · [Contributing](#contributing) · [Credits](#credits)

## Why ttobak

ttobak was born in an operations and maintenance team that looks after a platform for a customer.
Requests arrived from everywhere at the same time:

- **chat** messages from the customer, often long and very detailed, with numbers, logs and three
  questions hidden in the fifth paragraph — and, with AI writing assistants, getting even longer;
- **emails**: threads with five people, advisories, holiday rotas, training reminders;
- **tickets** in a system that the customer can also see, so it cannot hold your private working list:
  opening a ticket there tells everybody what you are (not) doing;
- **alert emails**, by the hundreds, that are in fact a handful of real problems.

There was already a backlog of overdue tickets, and every new message took time just to understand.
The result was the feeling of being buried, without knowing what was really urgent.

What was needed was **one private place** where every request ends up, written short, with its
deadline and the original text one click away, and that feels **calm** to look at rather than another
red dashboard. ttobak is that place: the assistant does the reading and summarising, you decide and act.

## What it helps you do

- **Centralise**: chats, emails, tickets and alerts on one board, in sections you choose.
- **Understand fast**: each note says what is asked (`ask`), why it matters (`why`) and what you owe
  (`reply`), in one or two lines. The original message is kept in the note, untouched.
- **See what's urgent**: due today or tomorrow is red (and wiggles a little), within four days orange,
  later yellow, waiting on someone else blue, no date green.
- **Not forget your own promises**: "I'll confirm when it's done" becomes a note too.
- **Stay private**: nothing is written to the customer's systems. Notes are local files.
- **Feel lighter**: tick a note and it flies away; the board says *"Nothing here. Breathe ☕"* when a
  section is empty. It sounds silly; it helps.
- **Park ideas without guilt**: side topics from a chat go *in background* — kept, folded at the
  bottom, never counted as open work.

## Screenshots

The board with the invented notes of [`examples/`](examples/):

| | |
|---|---|
| <img src="docs/screenshots/board.png" alt="the whole board"> | <img src="docs/screenshots/note.png" alt="a note opened: what is asked, why, what to reply, and the original message"> |
| the board: red = due today or tomorrow, orange = this week, blue = waiting | a note opened: the original message is one click away |
| <img src="docs/screenshots/background.png" alt="the folded background and done boxes"> | <img src="docs/screenshots/mobile.png" width="260" alt="the board on a narrow window"> |
| background ideas and done notes, folded at the bottom | it also fits a narrow window |

<p align="center">
  <img src="docs/screenshots/japanese.png" width="760" alt="the same board in Japanese">
</p>
<p align="center"><em>The language selector (top right) switches the whole page: English, Italiano, Français, 한국어, 日本語, 中文, Deutsch, Español. Click the title or the subtitle to write your own.</em></p>

## How it works

```
 chats ─┐                                                        ┌──────────────────────┐
 emails ┤  scripts/ collectors   ┌─────────┐   Claude + skill    │ notes/*.md           │   ttobak.py build
tickets ┼──────────────────────► │ inbox/  │ ──────────────────► │ one file per request │ ─────────────────► board
 alerts ┘  (or paste, or MCP)    └─────────┘  split · summarise  └──────────────────────┘   site/index.html
                                               date · dedupe
```

1. **Collect**: scripts copy raw items (one per email thread, ticket or alert group) into `inbox/`.
   You can also paste a message straight into Claude, or let Claude read it through an MCP server.
2. **Write the notes**: the `ttobak` skill turns each item into a short note, or updates the note it
   already wrote, and moves the raw item to `inbox/_done/`.
3. **Show**: `ttobak.py` reads the notes and the page draws the board.

Everything is plain files and the Python standard library: no database, no build tools, no account.

## Quick start

Three ways to run it; all of them serve the board on <http://127.0.0.1:8888/>.

### From source

Requirements: Python 3.8+ (Linux, macOS, WSL, or Windows with `py`). Git and Claude Code are optional.

```bash
git clone https://github.com/motoreagattoimburrato/ttobak.git && cd ttobak
python3 ttobak.py serve            # Windows: py ttobak.py serve
```

Open <http://127.0.0.1:8888/>: you see the invented notes in `examples/`.

Then point ttobak to your own, private notes:

```bash
mkdir notes                        # notes/ and inbox/ are in .gitignore
# edit ttobak.json:  "notes_dir": "notes"   (the language is picked on the page, top right)
python3 ttobak.py new "Answer Sam about the log retention" --source chat --due 2026-12-18
```

Commands:

| command | what it does |
|---|---|
| `python3 ttobak.py serve [--port 8888]` | serves the board on 127.0.0.1 and rebuilds the data at every page load |
| `python3 ttobak.py build` | writes `site/data.js`; then `site/index.html` can be opened as a file |
| `python3 ttobak.py check` | validates the notes (dates, statuses, duplicates) without writing |
| `python3 ttobak.py new "Title" [--source chat] [--due YYYY-MM-DD]` | creates an empty note |
| `python3 ttobak.py inbox` | lists the raw items waiting in the inbox |
| `python3 ttobak.py inbox --done ticket/PAY-142.md` | moves processed items to `inbox/_done/` |

The page reloads itself every 10 minutes. "Done" clicks are remembered by the browser; setting
`status: done` in the file is the permanent way.

Global options, before the command: `--notes DIR`, `--inbox DIR`, `--config FILE`, `--version`.

### Launcher scripts

`ttobak.sh` (Linux, macOS, WSL) and `ttobak.ps1` (Windows PowerShell 5.1 or later) do the usual things
in one word. With no argument they run your collectors (`local/collect.sh` or `local\collect.ps1`, if you
wrote one), start the server and open the board in your browser.

```bash
./ttobak.sh                  # collect + serve + open http://127.0.0.1:8888/
./ttobak.sh serve            # serve only          (TTOBAK_PORT=8890 ./ttobak.sh to change the port)
./ttobak.sh collect          # run local/collect.sh only
./ttobak.sh check            # any ttobak.py command: build, check, new, inbox
./ttobak.sh docker up        # see Docker below
./ttobak.sh hooks            # install the pre-commit guard (see "Keep your notes private")
```

```powershell
powershell -ExecutionPolicy Bypass -File .\ttobak.ps1            # same commands: serve, collect, docker up, ...
```

On Windows without Python, `ttobak.ps1` runs everything through WSL (`ttobak.sh`) if WSL is installed.

### Single binary

No Python needed: download `ttobak-linux-amd64`, `ttobak-windows-amd64.exe` or `ttobak-macos-arm64`
from the project's **Releases** page (built by the pipeline, see below). The page, the styles and the
doodles are inside the executable; your notes and `ttobak.json` stay outside, in the folder where you
run it.

```bash
mkdir ~/ttobak && cd ~/ttobak
mv ~/Downloads/ttobak-linux-amd64 ./ttobak && chmod +x ttobak
mkdir notes && echo '{ "notes_dir": "notes", "lang": "en" }' > ttobak.json
./ttobak new "My first note" --due 2026-12-24
./ttobak serve                       # http://127.0.0.1:8888/
./ttobak build                       # or: a static copy in ./ttobak-site (--out DIR to change it)
```

On Windows: `ttobak.exe serve`. On macOS, the binary is not signed: allow it once with
`xattr -d com.apple.quarantine ttobak`. The skill and the collectors are not in the binary; take them
from the repository if you want them.

### Docker

If you prefer a container (still for local use only), use the
[`docker-compose.yml`](docker-compose.yml) through the launcher:

```bash
./ttobak.sh docker up        # build, start, copy your notes and config in; board on http://127.0.0.1:8888/
./ttobak.sh docker watch     # keep copying while you (or Claude) edit the notes; Ctrl+C to stop
./ttobak.sh docker sync      # copy once
./ttobak.sh docker logs | status | down
```

**No bind mounts.** The container keeps its data in a named volume (`ttobak-data`, mounted on
`/data`), and the launcher *copies* your local files into it: the notes folder goes in as a tar
stream through `docker compose exec`, and replaces `/data/notes` in one move, so the board never sees a
half-copied folder; the config goes to `/data/ttobak.json`. `watch` repeats the copy when something
changes (it checks every 3 seconds, `TTOBAK_WATCH_SECONDS` to change it). Your files on disk are never
written by the container, and the container cannot see anything else of your machine.

The copy goes one way only, from your folder to the volume. The container itself runs as a non-root
user, with a read-only file system, no Linux capabilities and the port published on `127.0.0.1` only:
inside the container ttobak has to listen on all interfaces, and the `127.0.0.1:` prefix is what keeps
it off your network. With an empty volume the image shows the examples.

Without the launcher: `docker compose up -d --build`, then
`tar -C notes -cf - . | docker compose exec -T ttobak sh -c 'rm -rf /data/notes.new && mkdir /data/notes.new && tar -C /data/notes.new -xf - && rm -rf /data/notes && mv /data/notes.new /data/notes'`.

## Configuration

ttobak reads, in this order: the file named by `TTOBAK_CONFIG`, else `ttobak.local.json` (your private
copy, ignored by git), else `ttobak.json` (the public one, pointing to the examples). Relative folders
are relative to the config file. Start your own with `cp ttobak.json ttobak.local.json`.

```json
{
  "title": "Things to do",
  "subtitle": "또박또박 할 일",
  "lang": "en",
  "notes_dir": "notes",
  "inbox_dir": "inbox",
  "sections": [
    { "key": "alert",  "name": "Alerts",     "icon": "bell",     "compact": true, "seen": true },
    { "key": "chat",   "name": "From chats", "icon": "chat" },
    { "key": "ticket", "name": "Tickets",    "icon": "ticket" },
    { "key": "email",  "name": "Emails",     "icon": "envelope", "compact": true }
  ]
}
```

| key | meaning |
|---|---|
| `title`, `subtitle` | the heading of the page |
| `lang` | the default language of the page: `en` (default), `it`, `fr`, `ko`, `ja`, `zh`, `de` or `es`. The skill also writes the notes in this language |
| `notes_dir` | the notes folder, relative to the repository or absolute |
| `inbox_dir` | where collectors drop raw items |
| `chats_dir` | optional: where the skill saves each pasted conversation, verbatim, so a note can always point back to its context |
| `sections` | one per source: `key` (the note's `source`), `name`, `icon` (a doodle name), `compact` (smaller notes), `seen` (the button says "seen" instead of "done") |

Environment variables `TTOBAK_NOTES` and `TTOBAK_INBOX` override the two folders, handy to keep your
data outside the repository (for example in a synced private folder). Notes with a `source` that has
no section get one automatically.

### Title, subtitle and language, from the page

- **Click the title or the subtitle** to rewrite it (Enter saves, Esc cancels, an empty text goes back
  to the config). Nothing about your work is written in the page itself: the heading is whatever you
  type, or the neutral default.
- **Language**: the selector at the top right switches the whole page between English, Italiano,
  Français, 한국어, 日本語, 中文, Deutsch and Español. The four standard sections (`alert`, `chat`,
  `ticket`, `email`) are translated too, unless you gave them a name of your own in the config. Notes
  keep the language they were written in.

Your choices are saved in `ttobak.prefs.json`, next to the config (ignored by git), when the board is
served by `ttobak.py serve`; in a static copy of the page they stay in the browser. Only these three
settings can be changed from the page, and the server answers only to requests addressed to
`127.0.0.1`, `localhost` or `::1` (set `TTOBAK_ALLOWED_HOSTS=name1,name2` to allow another name).

## Feeding the board

### 1. By hand

`python3 ttobak.py new "..."` creates the file; fill in `ask`, `reply`, `due` and paste the original
text below the front matter. Fine for a few notes, but the point of ttobak is the next options.

### 2. Paste it to Claude (the ttobak skill)

Open the repository with [Claude Code](https://claude.com/claude-code). The skill in
[`.claude/skills/ttobak/`](.claude/skills/ttobak/SKILL.md) is picked up automatically. Then just paste:

> *(a long customer message with three requests)*

and Claude will:

- write **one note per request**, skipping greetings and FYIs;
- keep the **original text** in each note, with passwords or tokens redacted;
- turn "before the weekend" into a real date, or keep vague times as `due_note`;
- **never guess** who owns a task (`owner: "?"` until you say);
- update an existing note instead of duplicating it;
- run `ttobak.py build` and tell you, in two lines, what is new and what is urgent.

Other things you can say: *"Sam answered about the DNS test, close it"*, *"Alex takes the gateway
cronjob"*, *"what is due this week?"*, *"process the inbox"*.

### 3. Collectors: Outlook, Jira, Alertmanager

Ready-made, read-only scripts in [`scripts/`](scripts/). Each writes one Markdown file per item into
`inbox/<source>/` and writes it **again only when it changes**, so the skill sees just the news.

**Outlook (Windows, classic Outlook, via COM)** — one file per email thread, with who wrote, how many
messages, whether you already replied (from Sent Items) and the text of each message. Nothing in
Outlook is moved or marked as read.

```powershell
# drag the emails you care about into a folder called "ttobak", then:
powershell -ExecutionPolicy Bypass -File scripts\outlook-to-inbox.ps1 -Folder ttobak
# a subfolder, the last two weeks only
powershell -ExecutionPolicy Bypass -File scripts\outlook-to-inbox.ps1 -Folder "Inbox/Customers" -Days 14
# a folder filled by an Outlook rule with alert emails: "[FIRING:18] X" and "[FIRING:3] X" become one thread
powershell -ExecutionPolicy Bypass -File scripts\outlook-to-inbox.ps1 -Folder Alerts -Source alert
# also look in your calendar for reminders about each thread
powershell -ExecutionPolicy Bypass -File scripts\outlook-to-inbox.ps1 -Folder ttobak -Calendar
```

With `-Calendar`, an event that mentions the same ticket key, CVE or subject words as a thread (for
example *"chase Sam about the certificates"* on 7 January) becomes the thread's `reminder`: the note
waits, blue, until that date and then comes back as something to do. Handy for emails you keep only
because you are waiting for someone.

**Jira (Server, Data Center or Cloud)** — one file per issue with status, priority, due date,
description and the last comments.

```bash
export JIRA_URL=https://jira.example.com JIRA_TOKEN=...            # Server/DC: personal access token
# Cloud: JIRA_URL=https://you.atlassian.net JIRA_USER=you@example.com JIRA_TOKEN=<API token>
python3 scripts/jira-to-inbox.py                                    # default: my open issues
python3 scripts/jira-to-inbox.py --jql 'project = OPS AND statusCategory != Done'
```

Behind a corporate TLS proxy, set `JIRA_CA_BUNDLE` to the proxy's CA file.

**Prometheus Alertmanager** — active alerts grouped by `alertname` and `namespace`, so 500 firing
instances become a few items; a group that stops firing is rewritten as `state: resolved` and the
skill closes its note.

```bash
export ALERTMANAGER_URL=https://alertmanager.example.com            # ALERTMANAGER_TOKEN if needed
python3 scripts/alertmanager-to-inbox.py --group-by alertname,namespace
```

**Alert emails instead of an API** — if you only receive Alertmanager *emails* (no access to the
API), export them as text files (one per email, `.md`, `.txt` or `.eml`), then:

```bash
python3 scripts/alertmanager-emails-to-json.py exports/alerts --hours 24 -o alerts.json
python3 scripts/alertmanager-to-inbox.py --from-json alerts.json
```

The first script reads the `Labels` and `Annotations` blocks of each email and rebuilds the API
answer; runs of the same cron job (`job_name=backup-29412300`, `backup-29412360`, …) count as one alert.

**Alerts without an AI** — alerts are mechanical, so they do not need Claude:
`python3 scripts/alert-inbox-to-notes.py` turns the alert items of the inbox into notes directly
(colour from the severity, instances in `meta`, closed when resolved, `info` skipped). Whatever you
add to a note by hand (owner, reply, doodle) is kept at the next update. Run it after the collector
and spend no tokens on alerts.

**Files another tool already writes** — if a script of yours already exports one file per ticket,
email or report, put them in the inbox as they are:

```bash
python3 scripts/files-to-inbox.py exports/tickets --source ticket --signature '^- \*\*Updated:\*\*\s*(.+)$'
```

A file goes in again only when the `--signature` match changes (or, without it, the file content).

All of them accept `--inbox DIR`; the API ones also accept `--from-json FILE` to try them on a saved
API response. Run them on a schedule (Windows Task Scheduler, cron, or a scheduled Claude Code task)
and the inbox fills by itself; then ask Claude to *"process the ttobak inbox"* — or put that sentence
in the same scheduled task.

### 4. MCP servers

If Claude Code is connected to your tools through [MCP](https://modelcontextprotocol.io) servers
(chat, mail, issue trackers…), no script is needed: Claude reads the source and the skill writes
the notes. For example:

> *Read the messages in the #customer channel since Monday and add notes for every request.*
> *Check my Jira issues updated today and update the board.*
> *Look at my flagged emails and make sure each one has a note.*

Use read-only access where you can: ttobak never needs to write to the source.

### 5. Write your own collector

Any script can feed ttobak: write `inbox/<source>/<id>.md` with a front matter that has at least
`inbox_id`, `source`, `title` and a `signature` that changes when the item changes, and the raw text
below. [`scripts/_inbox.py`](scripts/_inbox.py) does the "write only if changed" part for Python
scripts. If you already have reports produced by other tools, a collector can also just copy their
relevant sections into the inbox.

## Run your own instance (how the author uses it)

The repository is the *tool*. Your board is an *instance*: the tool plus your notes, your private
config, your collectors and their credentials. Keep the two apart.

> [!WARNING]
> **Copy the repository without its `.git` folder** (or delete `.git` in your copy) before you put real
> data in it. An instance with a `.git` that still points to the public remote is one `git add .` and
> one `git push` away from publishing your notes, emails and tickets. `.gitignore` and the pre-commit
> hook are a safety net, not a reason to keep the risk. If you want history for your instance, run
> `git init` in it and give it **no remote**, or point it to a private repository of your own.

```bash
rsync -a --exclude .git --exclude __pycache__ ttobak/ ~/work/TASK/     # or: cp -r ttobak ~/work/TASK && rm -rf ~/work/TASK/.git
cd ~/work/TASK
cp ttobak.json ttobak.local.json        # your config: notes_dir "notes", lang, sections, chats_dir "chats"
mkdir -p notes inbox chats local
```

The author's instance is a folder next to the rest of their work, laid out like this:

```
TASK/
├── ttobak.py, site/, scripts/, .claude/skills/ttobak/   ← the tool, copied from this repository
├── ttobak.local.json                                    ← private config
├── notes/ inbox/ chats/                                 ← the data
└── local/                                               ← everything else that is private
    ├── collect.sh                                       ← chains the collectors (see below)
    ├── alerts/       fetch script for the alert emails + its output
    ├── tickets/      fetch script for the ticket tracker + its output + .env with the token
    ├── mail/         export of one mail folder ("important")
    └── reports/      reports written by the scheduled tasks
```

Everything under `local/` is ignored by git, and so are `notes/`, `inbox/`, `chats/` and
`*.local.*`. When the tool improves, copy the new `ttobak.py`, `site/`, `scripts/` and the skill over
the old ones: your data and `local/` are untouched.

**`local/collect.sh`** — one script that runs the collectors in order and never contacts a system by
itself unless asked:

```bash
#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
alerts()  { python3 scripts/alertmanager-emails-to-json.py local/alerts/output --hours 24 -o /tmp/alerts.json
            python3 scripts/alertmanager-to-inbox.py --from-json /tmp/alerts.json
            python3 scripts/alert-inbox-to-notes.py; }                     # no AI, no tokens
tickets() { python3 scripts/files-to-inbox.py local/tickets/output --source ticket; }
emails()  { powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$(wslpath -w scripts/outlook-to-inbox.ps1)" \
              -Folder important -Source email -Inbox "$(wslpath -w inbox)"; }   # read-only, from WSL
build()   { python3 ttobak.py build; }
[[ $# -gt 0 ]] || set -- alerts tickets build
for step in "$@"; do "$step"; done
```

`./ttobak.sh` (or `ttobak.ps1`) runs it before opening the board, so in the morning one command gives a
fresh board.

**Scheduled Claude Code tasks** do the rest, each with a short prompt that names the folders it may
write and forbids any change in the source systems:

| when | task | what it runs |
|---|---|---|
| every 30 min | alerts | the alert-email fetch script, then `local/collect.sh alerts build`: alert notes with no AI at all, then a short report of what is new |
| twice a day | tickets | the ticket fetch script (read-only token), then `local/collect.sh tickets`: changed tickets land in the inbox |
| twice a day | inbox | `local/collect.sh emails tickets`, then *"follow `.claude/skills/ttobak/SKILL.md` and process the inbox"*: the skill writes or updates ticket and email notes, then `collect.sh build` |
| by hand | chats | paste a long chat to Claude: requests become notes, side topics go *in background*, the whole chat is saved in `chats/` |

The board itself is just `./ttobak.sh serve` on `127.0.0.1`: open the page, and things happen.

## A day with ttobak

- **08:00** — the collectors run (scheduled). The inbox gets the night's alerts, two new emails and
  a ticket update.
- **08:05** — *"Process the ttobak inbox."* Claude adds three notes, updates the ticket note and closes
  an alert that resolved. The board shows one red note: *"Shorten log retention — tomorrow!"*.
- **10:30** — a customer sends a 40-line message. You paste it: three notes, one with a deadline on
  Friday, one waiting on a colleague, one that is just a question to answer.
- **17:00** — you tick off what you did. Two sections say *"Nothing here. Breathe ☕"*.

## Note format

```markdown
---
title: Shorten log retention from 25 to 20 days
source: chat
status: todo
created: 2026-12-17
due: 2026-12-18
owner: "?"
from: Sam (customer) · team chat · 17 Dec 12:26
ask: Lower the daily log clean-up from 25 to 20 days before the weekend.
why: The fullest disk is at 82% and grows ~4 points a day.
reply: Tell Sam whether the change can be done by Friday 18.
---
The original message, verbatim.
```

| field | |
|---|---|
| `title` | short; quote it if it contains `:` |
| `source` | section key |
| `status` | `todo`, `waiting`, `background` (an idea or side topic: folded at the bottom, not counted) or `done` |
| `due` / `due_note` | a real deadline `YYYY-MM-DD` / a vague time ("after the freeze") |
| `owner` | a name, `me`, or `"?"` |
| `from`, `meta` | who asked and where; a short status line (`In Review · High · updated 07/12`) |
| `ask`, `why`, `reply` | what is asked, why it matters, what you owe next |
| `reply_label` | heading of the reply box (default "to reply"; e.g. "next step") |
| `ref`, `url` | ticket key and link |
| `urgency`, `label` | override the colour (`hot`, `warm`, `later`, `nodate`, `wait`) and the tag text |
| `doodle`, `flag`, `id`, `inbox_id`, `created` | sticker name, 🚩, custom id, link to the collector item, creation date |

Comments are allowed on their own line. `python3 ttobak.py check` tells you what's wrong.

## Doodles

<p>
  <img src="site/assets/doodles/disk.svg" width="40" title="disk">
  <img src="site/assets/doodles/bandage.svg" width="40" title="bandage">
  <img src="site/assets/doodles/lock.svg" width="40" title="lock">
  <img src="site/assets/doodles/cloud.svg" width="40" title="cloud">
  <img src="site/assets/doodles/snail.svg" width="40" title="snail">
  <img src="site/assets/doodles/alarm.svg" width="40" title="alarm">
  <img src="site/assets/doodles/branch.svg" width="40" title="branch">
  <img src="site/assets/doodles/tree.svg" width="40" title="tree">
  <img src="site/assets/doodles/book.svg" width="40" title="book">
  <img src="site/assets/doodles/plane.svg" width="40" title="plane">
  <img src="site/assets/doodles/bell.svg" width="40" title="bell">
  <img src="site/assets/doodles/envelope.svg" width="40" title="envelope">
  <img src="site/assets/doodles/chat.svg" width="40" title="chat">
  <img src="site/assets/doodles/ticket.svg" width="40" title="ticket">
  <img src="site/assets/doodles/star.svg" width="40" title="star">
  <img src="site/assets/doodles/cup.svg" width="40" title="cup">
  <img src="site/assets/doodles/heart.svg" width="40" title="heart">
  <img src="site/assets/doodles/sparkle.svg" width="40" title="sparkle">
  <img src="site/assets/doodles/check.svg" width="40" title="check">
</p>

The board picks a sticker from keywords (storage → disk, hotfix → band-aid, slow → snail, security →
lock, errors → storm cloud, jobs → alarm clock, holidays → little tree…) unless the note sets
`doodle:`. Drop any 48×48 SVG into `site/assets/doodles/` and use its file name.

## Keep your notes private

Notes and inbox items contain names, customer details and internal information. Keep the board on
your own machine: do not host it, not even the static `build` output, unless it contains the examples
only. The collectors are read-only and keep tokens in environment variables or in `.env` files under
`local/`, never in tracked files. More in [SECURITY.md](SECURITY.md).

Three layers keep real data out of git — use all of them, and still prefer an instance without
`.git` (see [Run your own instance](#run-your-own-instance-how-the-author-uses-it)):

1. **`.gitignore`** ignores the data (`notes/`, `inbox/`, `chats/`), everything private (`local/`,
   `private/`, `*.local.*`, `.env*`, keys and certificates) and every Claude skill except `ttobak`
   (`.claude/*` with an exception for `.claude/skills/ttobak/`), so your own skills and settings stay
   out too. `examples/` must only hold invented data.
2. **The pre-commit hook** (`./ttobak.sh hooks` or `.\ttobak.ps1 hooks`) refuses a commit that stages a
   file from those folders, even when added with `git add -f`.
3. **Your denylist**: put words that must never be published, one per line (customer names, internal
   host names, colleagues), in `.git/info/denylist`. It lives inside `.git`, so it is never committed
   itself, and the hook refuses any staged line that contains one of them.

## Development and releases

```bash
python3 -m unittest discover -s tests -v     # unit tests (fixtures in tests/fixtures/, invented data)
python3 ttobak.py check                      # the example notes are valid
```

The GitHub Actions pipeline in [`.github/workflows/pipeline.yml`](.github/workflows/pipeline.yml)
runs on pull requests, pushes to `main` and tags. It produces no build artifacts.

| job | what it does |
|---|---|
| `tests` | unit tests and `check` on Python 3.8 and 3.13 |
| `lint` | ruff, `node --check`, shellcheck, PSScriptAnalyzer, hadolint, actionlint |
| `security` | bandit on the Python code, gitleaks on the whole history |
| `codeql` | CodeQL analysis of Python, JavaScript and the workflow |
| `release` | tags `vX.Y.Z` only, when the other jobs pass: a GitHub Release with generated notes |

To release: set `__version__` in `ttobak.py`, then `git tag v0.1.0 && git push --tags`.

Building a binary by hand:

```bash
pip install pyinstaller
pyinstaller --onefile --name ttobak --add-data "site:site" ttobak.py   # Windows: --add-data "site;site"
./dist/ttobak --version
```

## Ideas for later

- More collectors (IMAP, Slack export, GitLab issues).
- Drag and drop between sections; a "today" focus view.

## Contributing

Bug fixes, collectors, doodles and translations are welcome: read [CONTRIBUTING.md](CONTRIBUTING.md)
and the [Code of Conduct](CODE_OF_CONDUCT.md). Security problems: please report them privately as
described in [SECURITY.md](SECURITY.md).

## Legal note

ttobak is meant to run **locally, on your own machine**, with data you are allowed to handle.
If you use it in Europe, the GDPR (and, when you connect an AI assistant, the EU AI Act) applies to
you as the person running it. Read [LEGAL.md](LEGAL.md) before putting other people's data in it.

## Credits

Inspired by the handwriting of 또딴 (Ddoddan) — see [NOTICE](NOTICE) for her books and channel and
for the fonts used. All drawings and images are original and licensed under
[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/): you may use them for non-commercial
purposes only, and you must always credit the author (motoreagattoimburrato).
Code under the [MIT license](LICENSE),
© 2026 motoreagattoimburrato (Luca Capanna).
