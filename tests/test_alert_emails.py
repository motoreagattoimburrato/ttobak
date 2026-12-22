"""Tests for scripts/alertmanager-emails-to-json.py and scripts/alert-inbox-to-notes.py (invented data)."""
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NOW = dt.datetime.now(dt.timezone.utc)


def email_md(when, job_suffix, firing=True):
    state = "Firing" if firing else "Resolved"
    return f"""# [FIRING:1] KubeJobFailed shop

- **Received:** {when:%Y-%m-%d %H:%M} UTC

## Body

[1] {state}
Labels
alertname = KubeJobFailed
namespace = shop
job_name = nightly-report-{job_suffix}
severity = warning
Annotations
description = Job shop/nightly-report-{job_suffix} failed to complete.
summary = Job failed to complete.
runbook_url = https://runbooks.example.com/kubejobfailed <https://runbooks.example.com/kubejobfailed>
"""


class AlertEmails(unittest.TestCase):
    def run_py(self, *args, env=None):
        return subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True, text=True, check=True,
                              env={**os.environ, **(env or {})})

    def test_cron_job_failing_every_hour_is_one_alert(self):
        with tempfile.TemporaryDirectory() as d:
            mails = Path(d, "mails"); mails.mkdir()
            for i, suffix in enumerate(("29412300", "29412360", "29412420")):
                (mails / f"m{i}.md").write_text(email_md(NOW - dt.timedelta(hours=3 - i), suffix), encoding="utf-8")
            (mails / "old.md").write_text(email_md(NOW - dt.timedelta(days=3), "29000000").replace("nightly", "weekly"),
                                          encoding="utf-8")
            out = Path(d, "alerts.json")
            self.run_py("scripts/alertmanager-emails-to-json.py", str(mails), "--hours", "24", "-o", str(out))
            alerts = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(len(alerts), 1)                      # 3 runs of the same cron job, old one dropped
            a = alerts[0]
            self.assertEqual(a["labels"]["job_name"], "nightly-report-29412420")   # latest labels shown
            self.assertEqual(a["annotations"]["runbook_url"], "https://runbooks.example.com/kubejobfailed")

            # collector -> inbox -> notes, then the alert stops: the note is closed
            inbox, notes = Path(d, "inbox"), Path(d, "notes")
            self.run_py("scripts/alertmanager-to-inbox.py", "--from-json", str(out), "--inbox", str(inbox))
            self.run_py("scripts/alert-inbox-to-notes.py", "--inbox", str(inbox), "--notes", str(notes))
            note = notes / "alert" / "KubeJobFailed-shop.md"
            self.assertIn('urgency: "warm"', note.read_text(encoding="utf-8"))
            out.write_text("[]", encoding="utf-8")
            self.run_py("scripts/alertmanager-to-inbox.py", "--from-json", str(out), "--inbox", str(inbox))
            self.run_py("scripts/alert-inbox-to-notes.py", "--inbox", str(inbox), "--notes", str(notes))
            self.assertIn('status: "done"', note.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
