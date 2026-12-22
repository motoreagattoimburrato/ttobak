# Security policy

## ttobak is a local tool

ttobak is designed to run **on your own computer, for yourself**:

- `ttobak serve` listens on **127.0.0.1** only and has **no authentication**. Do not expose it on a
  network, behind a reverse proxy or on the internet. The `--host` option and the `TTOBAK_HOST`
  variable exist only for the container, where the port must still be published on `127.0.0.1`
  (`docker run -p 127.0.0.1:8888:8888 ...`).
- The board shows your notes as they are; anyone who can open the page can read them.
- The collectors in `scripts/` are **read-only**. They read credentials from environment variables;
  never store tokens in `ttobak.json`, in notes or in any file of the repository.
- Notes and inbox items often contain confidential information. `notes/` and `inbox/` are in
  `.gitignore`; keep them out of public repositories, issue trackers and screenshots.
- The page loads two fonts from Google Fonts; everything else is served locally.

Reports about exposing ttobak on a network (for example "the server has no login") are expected
behaviour, not vulnerabilities — please do not run it that way.

## Supported versions

Only the latest release and the default branch receive fixes.

## Reporting a vulnerability

Please **do not open a public issue**. Report it privately:

- on GitLab, open a **confidential issue** in the project;
- on GitHub, use **Security → Report a vulnerability** (private vulnerability reporting).

Include the version (`ttobak --version`), your operating system, how to reproduce it, and the impact
you see. Use invented data in the report. You will get an answer within 7 days; once a fix is
released, you will be credited in the release notes unless you prefer otherwise.

Examples of what we want to hear about: a note or inbox item that can run script in the page
(XSS), path traversal in the local server or in `ttobak inbox --done`, a collector that writes to
its source or leaks credentials, a release binary that does not match the pipeline's checksum.
