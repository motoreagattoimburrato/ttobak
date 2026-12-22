# ttobak

Sticky-note board built from Markdown files. `ttobak.py` (standard library only) turns the notes folder
into `site/data.js`; `site/` is a static page (`index.html`, `style.css`, `app.js`, SVG art in `site/assets/`).

- To create or update notes from pasted messages or from the inbox, use the `ttobak` skill in `.claude/skills/ttobak/`.
- Everything in the repository is written in English (code, comments, docs, examples, commit messages); the only exception is the page translations in `I18N` (`site/app.js`). Never write a customer, company or team name in the repository, not even in the page title: the heading is typed by the user on the page.
- Config: `$TTOBAK_CONFIG`, else `ttobak.local.json` (private), else `ttobak.json` (examples). Run `ttobak.py` from the config's folder.
- Collectors in `scripts/` write `inbox/<source>/<id>.md`; `alert-inbox-to-notes.py` writes alert notes without AI.
- `local/` holds the user's private scripts (for example `local/collect.sh`): never copy anything from it into tracked files.
- Real data is private: never commit `notes/`, `inbox/`, `chats/`, `local/`, `*.local.*`, `.env*`, and never put real data into `examples/`, tests or docs.
- After changing notes or code: `python3 ttobak.py check` and `python3 ttobak.py build`; after code: `python3 -m unittest discover -s tests`.
