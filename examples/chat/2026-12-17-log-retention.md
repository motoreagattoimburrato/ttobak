---
title: Shorten log retention from 25 to 20 days
source: chat
status: todo
created: 2026-12-17
due: 2026-12-18
owner: "?"
from: Sam (customer) · team chat · 17 Dec 12:26
ask: Lower the daily log clean-up on production from 25 to 20 days before the weekend.
why: The fullest logging disk is at 82% and grows ~4 points a day; at 95% the search cluster stops writing.
reply: Tell Sam whether the change can be done by Friday 18.
doodle: disk
---
Hi all, again, to close this point before Christmas...
The logging disks of production can fill up around Monday 21 Dec. Could you reduce the daily
clean-up of the logs from 25 to 20 days before the weekend? The job still keeps 25 days and,
after the manual removals of this month, it has nothing to delete before Tuesday evening.
Until then the disks grow by about 4 points a day. The fullest disk is at 82% now; I expect
about 91% on Saturday and 95% around Monday, when writing is blocked and new logs can be lost.
A normal day of logs is now about 150 GiB, against about 120 GiB at the end of November.
Another manual removal would only move the problem to Christmas.
Could you tell me if the change is possible by Friday 18 Dec?
