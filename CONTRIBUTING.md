# Contributing to ttobak

Thank you for wanting to help! ttobak is a small, local, dependency-free tool, and contributions that
keep it that way are the most welcome: bug fixes, new collectors, new doodles, translations, docs.

By taking part you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md).

## Ground rules

- **No real data, ever.** Issues, merge requests, screenshots, test fixtures and `examples/` must use
  invented names and content. Notes and inbox items usually hold customer or company information:
  remove it before sharing anything, including logs and error messages.
- **Standard library only** for `ttobak.py` and the Python collectors (Python 3.8+). The page is
  plain HTML, CSS and JavaScript: no frameworks, no bundlers. Fonts are the only thing loaded from
  the internet.
- **Local first.** The server binds to 127.0.0.1 and must stay that way by default. Collectors are
  read-only: they never write to Outlook, Jira, Alertmanager or any other source.
- **Small, focused changes.** One topic per merge request; open an issue first for bigger ideas.

## Getting started

```bash
git clone <your fork> ttobak && cd ttobak
python3 ttobak.py serve                      # http://127.0.0.1:8888/ with the examples
python3 -m unittest discover -s tests -v     # tests
python3 ttobak.py check                      # validate the example notes
```

## What to check before opening a merge request

- [ ] `python3 -m unittest discover -s tests` passes, and new behaviour has a test (fixtures in
      `tests/fixtures/`, invented data only).
- [ ] `python3 ttobak.py check` reports no problems for `examples/`.
- [ ] The board still looks right in a browser (light, no console errors), at desktop and phone width.
- [ ] User-facing texts exist in every language of `I18N` in `site/app.js` (English, Italian, French, Korean, Japanese, Chinese, German and Spanish today). Everything else in the repository (code, comments, documentation, examples, commit messages) is written in English.
- [ ] The README, the skill (`.claude/skills/ttobak/SKILL.md`) and `CHANGELOG`-worthy notes in the
      merge request description are updated if behaviour or the note format changed.
- [ ] PowerShell scripts run on Windows PowerShell 5.1 and contain only ASCII characters (5.1 reads
      files without a BOM as ANSI).

The GitLab pipeline (`.gitlab-ci.yml`) runs the tests and builds the binaries on every merge request.

## Adding things

**A collector** — put it in `scripts/<source>-to-inbox.<ext>`. It must be read-only, take secrets from
environment variables, write one file per item with `inbox_id`, `source`, `title` and a `signature`
that changes only when the item changes, and support an offline mode (`--from-json`) for tests.
`scripts/_inbox.py` does the "write only if changed" part. Document it in the README.

**A doodle** — a 48×48 SVG in `site/assets/doodles/`, drawn from scratch in the same style: ink
`#5a4636`, stroke width about 2.2 with round caps and joins, pastel fills. Never trace or copy
someone else's illustrations. Add it to the gallery in the README and, if it fits a topic, to the
keyword `RULES` in `site/app.js` and the list in the skill.

**A language** — add an entry to `I18N` in `site/app.js` and mention it in the README.

## Commit messages

Short imperative subject (`Add IMAP collector`, `Fix due date for overdue notes`), a blank line, and
the why in the body if it is not obvious.

## Releases

Maintainers tag `vX.Y.Z` on the default branch; the pipeline builds the binaries, uploads them to the
package registry and creates the release. Update `__version__` in `ttobak.py` before tagging.
