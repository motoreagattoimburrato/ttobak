# Legal note and intended use

This note explains how ttobak is meant to be used and what falls on you, the person running it.
It is information, **not legal advice**, and it does **not change the [MIT license](LICENSE)**:
the license still applies as written, including its disclaimer of warranty and liability.

## Intended use: on your own machine

ttobak is a personal tool. It is designed to run **locally**:

- the server listens on `127.0.0.1` only and refuses requests whose `Host` header is not local;
- it has no accounts, no telemetry, no analytics and no outgoing network calls;
- your notes are plain Markdown files in a folder you choose.

Please keep it that way. Do not put a board with real personal or confidential data on a public
web server, a public repository, a shared drive or a hosted service you do not control. The `.gitignore`,
the pre-commit hook and the "Keep your notes private" section of the README exist to help you
keep your data out of git; they are safeguards, not guarantees.

This is a statement of intent and a request. It is not a license condition, and it does not limit what
the MIT license allows you to do with the source code.

## Personal data (GDPR and similar laws)

Notes often contain personal data: names, email addresses, chat excerpts, ticket texts, dates.
If you use ttobak in the European Economic Area, or process data of people located there, the
GDPR (Regulation (EU) 2016/679) may apply to what you store, and **you** are the controller of it,
not the authors of ttobak. In practice:

- Store only what you need, and delete notes you no longer need (`status: done` notes are not a
  reason to keep data forever).
- Do not copy other people's data out of your employer's or customer's systems unless you are allowed to.
  Check your contract, your company policy and your data-protection officer first.
- Do not share a board, a screenshot or an export that contains other people's data without a legal basis.
- Keep the folder on an encrypted disk, and back it up only to places you trust.
- Do not use ttobak to profile or monitor other people.

The authors do not receive, store or have access to any of your data.

## AI assistants and the EU AI Act

ttobak itself does not contain an AI model. It does ship an example skill and example collectors so that an
AI assistant (for instance Claude Code) can read your mail, tickets or chats and write notes for you.
If you connect an AI system to ttobak:

- Check the terms and the data-handling settings of that service: your notes and the sources it reads
  may be sent to it. Do not let it read data you are not allowed to send there.
- Under Regulation (EU) 2024/1689 (the AI Act) you may be a "deployer" of an AI system and have your own
  duties, for example AI literacy and not using AI for prohibited practices. Using AI to evaluate,
  rank or monitor workers or other people can fall into regulated or prohibited categories. Do not
  use ttobak for that.
- A human should read what the assistant wrote before acting on it. Summaries, due dates and
  priorities can be wrong.
- Never give the assistant write access to mail, tickets or calendars unless you accept what it may do with it.
  The collectors in this repository are read-only on purpose.

## Third-party services and content

ttobak is not affiliated with or endorsed by any company or service it can read from
(for example Jira, Outlook, Teams or Docker). Their names are trademarks of their owners.
Drawings and images are under CC BY-NC 4.0 and fonts under their own licenses, see [NOTICE](NOTICE).

## No warranty

ttobak is provided "as is". Use it at your own risk and responsibility. If you are unsure whether your use is lawful,
ask a qualified lawyer or your data-protection officer.
