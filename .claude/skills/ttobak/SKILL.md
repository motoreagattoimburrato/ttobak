---
name: ttobak
description: Turn long or messy requests (pasted chats, emails, ticket exports, alert reports) into short sticky-note Markdown files for the ttobak board, and keep those notes up to date. Use when the user pastes messages that contain requests or to-dos, or asks to add, update, close, review or prioritise notes on the board.
---

# ttobak: write the notes for the board

ttobak shows one sticky note per Markdown file. Each note is a thing someone has to **do or answer**.
Your job is to read what the user gives you, split it into those things, and write or update the files.
The board only displays them: the quality of the board is the quality of your notes.

## 1. Find the notes folder

1. Read the config: `$TTOBAK_CONFIG` if set, else `ttobak.local.json` at the repository root (the
   user's private copy, ignored by git), else `ttobak.json`. `notes_dir` is the folder, relative to the
   config file, unless the environment variable `TTOBAK_NOTES` is set (it wins). `lang` is the language
   of the notes. Always run `ttobak.py` from the same folder as that config.
2. `sections` lists the sources the board shows (`key`, `name`). Use one of those keys as `source`.
   A new key is allowed (it gets its own section), but prefer the existing ones.
3. List the existing notes before writing anything (`python3 ttobak.py check` prints how many there are;
   search the folder for the same ticket key, sender, subject or topic). **Update a note instead of
   creating a duplicate.**

## 1b. Process the inbox (items from the collectors)

The scripts in `scripts/` (Outlook, Jira, Alertmanager, or any script of the user's) write raw items
into the inbox folder (`inbox_dir` in `ttobak.json`, or `TTOBAK_INBOX`): one Markdown file per email
thread, ticket or alert group, with `inbox_id`, `source`, `title`, a `signature` and the raw text.
An item appears there when it is new **or changed** (a new email in the thread, a ticket update, an
alert group that grew or was resolved).

1. `python3 ttobak.py inbox` lists the items waiting.
2. For each item, look for a note with the same `inbox_id` (search the notes folder). If there is one,
   update it with what changed; otherwise decide whether it needs a note at all (see section 2) and
   create it, copying `inbox_id` into the note so the next change finds it.
   - Email: `replied:` set means the user already answered; `flagged: true` → `flag: true`.
     `reminder:` set means the user put an event in the calendar to follow it up: they are covered.
     Write `status: waiting`, `due:` = the reminder date, and say it in `reply` ("calendar reminder
     on 07/01: <reminder_title>"), unless the email itself has an earlier deadline (then `todo` with
     that `due`). Only `last_reminder:` (the reminder is past) means the follow-up is due now: `todo`.
   - Ticket: copy `ref`, `url`, the due date; `meta` = status · priority · updated date.
   - Alert: `state: "resolved"` → set the note to `status: done`. Repeated alerts are one note.
3. When an item is handled, move it out of the way:
   `python3 ttobak.py inbox --done <source>/<file>.md ...` (it goes to `inbox/_done/`).
   Items that need no note are moved too, so they are not proposed again.

## 2. Split the input into notes

- One note per request, question or commitment. A long message with three asks is three notes.
- Leave out greetings, thanks, background with nothing to do, and FYI messages.
- Something already done in the conversation is `status: done`, not a new open note.
- A commitment the user made ("I'll confirm when it's done") is a note too, owned by the user.
- Repeated alerts or emails in the same thread are **one** note: say how many in `meta`.
- **Background by default for conversations.** Ideas, open questions, "to check one day" topics and
  side discussions found in a chat are `status: background`: kept, but out of the way. A note is
  `todo` only when someone explicitly asks for something, or there is a deadline or a promise.
  The user promotes a background note by saying so (set `status: todo`).
- **Keep the whole conversation.** If `ttobak.json` has a `chats_dir`, save the pasted conversation
  there once, verbatim (`<chats_dir>/<YYYY-MM-DD>-<topic>.md`, secrets redacted), and put its file
  name in each note's `from`, so the context of a note is never lost.

## 3. Write each note

File: `<notes_dir>/<folder>/<YYYY-MM-DD>-<short-slug>.md`, where the date is when the request arrived.
For tickets, the ticket key is a good file name (`PAY-142.md`). Folder names are free; `source` decides the section.

```markdown
---
title: Shorten log retention from 25 to 20 days
source: chat
status: todo
created: 2026-12-17
due: 2026-12-18
owner: "?"
from: Sam (customer) · team chat · 17 Dec 12:26
ask: Lower the daily log clean-up on production from 25 to 20 days before the weekend.
why: The fullest disk is at 82% and grows ~4 points a day; at 95% writing stops.
reply: Tell Sam whether the change can be done by Friday 18.
---
<the original text, verbatim>
```

| field | what to put |
|---|---|
| `title` | ≤ 60 characters, the thing itself, no ticket boilerplate. Quote it if it contains `:`. |
| `source` | a section key from `ttobak.json` (e.g. `chat`, `ticket`, `email`, `alert`). |
| `status` | `todo`, `waiting` (blocked on someone else or on an approval), `background` (low impact, kept for later: folded at the bottom of the board, never counted as open) or `done`. |
| `created` | date the request arrived, `YYYY-MM-DD`. |
| `due` | only a real deadline, as `YYYY-MM-DD`. Turn relative dates into absolute ones from the message date ("before the weekend" → that Friday, "by tomorrow" → the next day). |
| `due_note` | a vague time instead of `due` ("after the freeze", "Christmas period"). |
| `owner` | who does it: a name, `me` for the user, or `"?"` when the text does not say. **Never guess.** |
| `from` | who asked, where, when — short. |
| `ask` | one sentence, imperative: what has to be done. |
| `why` | one sentence: the impact or the reason, with the key number if there is one. |
| `reply` | what the user has to say or do next (the answer owed, the next step). |
| `reply_label` | optional heading for `reply` (default "to reply"; use "next step" for tickets). |
| `ref`, `url` | ticket key and link, when there is one. |
| `meta` | short status line: `In Review · High · updated 07/12`, `3 emails, last 10/11`. |
| `urgency` | optional override: `hot`, `warm`, `later`, `nodate`, `wait`. Normally leave it out: the board computes it from `due` (≤1 day hot, ≤4 days warm). Use it for alerts. |
| `label` | optional text for the coloured tag, replacing the date (e.g. `critical`). |
| `doodle` | optional sticker name (see below). Leave it out to let the board pick one from keywords. |
| `flag` | `true` if the user flagged it. |
| `inbox_id` | the `inbox_id` of the collector item this note comes from, if any. |

Body: the **original text, verbatim** — only the part this note is about, so the user never has to
reread the whole thread. Do not translate it. Remove secrets (passwords, tokens, keys) and replace
them with `[redacted]`.

Write `title`, `ask`, `why` and `reply` in the language of `lang` (from the config, or from
`ttobak.prefs.json` if the user picked another one on the page), in plain words. The default is English.
Separate facts from guesses: if something is your inference, say so ("probably", "to confirm").

### Stickers

`disk` storage, logs, retention · `bandage` hotfix, bug · `lock` security, tokens, certificates ·
`cloud` errors, outages · `snail` slow, performance, DNS · `alarm` jobs, restarts, schedules ·
`branch` git, builds, releases · `tree` holidays, on-call · `book` docs, courses · `plane` data flows,
integrations · `bell` alerts · `envelope` email · `chat` chat · `ticket` tickets · `star` anything else.
They live in `site/assets/doodles/`; any SVG added there can be used by name.

## 4. Update notes

- Progress or a new message on the same topic: edit the existing file (`status`, `reply`, `meta`,
  append the new original text below the old one with a `---` line and the date).
- Finished: set `status: done`. Do not delete files unless the user asks.
- Something the user decided (owner, priority, deadline): write it in the note.

## 5. Finish

1. Run `python3 ttobak.py build` (or `py ttobak.py build` on Windows) and fix every `!` problem it prints.
2. Tell the user in two or three lines: how many notes you added, updated or closed, and which ones are
   urgent (due today or tomorrow). If a board server is already running (`python3 ttobak.py serve`),
   the page picks the change up on reload.

## Privacy

Notes often contain customer names and internal details. Keep real notes out of public repositories:
`notes/` is in `.gitignore`, or point `TTOBAK_NOTES` to a private folder. Never put real data in `examples/`.
