"""Tests for ttobak.py and the collectors. Standard library only: python3 -m unittest discover -s tests"""
import io
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
FIX = Path(__file__).resolve().parent / "fixtures"
sys.path.insert(0, str(REPO))
import ttobak  # noqa: E402


def run(*args, env=None):
    e = {**os.environ, **(env or {})}
    return subprocess.run([sys.executable, *args], cwd=REPO, env=e, capture_output=True, text=True, check=True).stdout


class FrontMatter(unittest.TestCase):
    def test_scalars_quotes_lists_blocks(self):
        meta, body = ttobak.parse_note(
            '---\ntitle: "Hotfix: what changed?"\nflag: true\ndue:\ntags: [a, b]\n'
            "why: |\n  line one\n  line two\n# a comment\nowner: 'it''s me'\n---\nOriginal text\n")
        self.assertEqual(meta["title"], "Hotfix: what changed?")
        self.assertIs(meta["flag"], True)
        self.assertIsNone(meta["due"])
        self.assertEqual(meta["tags"], ["a", "b"])
        self.assertEqual(meta["why"], "line one\nline two")
        self.assertEqual(meta["owner"], "it's me")
        self.assertEqual(body, "Original text")

    def test_unclosed_front_matter(self):
        with self.assertRaises(ValueError):
            ttobak.parse_note("---\ntitle: x\n")


class Notes(unittest.TestCase):
    def test_examples_are_valid(self):
        notes, problems = ttobak.load_notes(REPO / "examples")
        self.assertEqual(problems, [])
        self.assertGreaterEqual(len(notes), 5)
        self.assertTrue(all(n["source"] in {"chat", "ticket", "email", "alert"} for n in notes))

    def test_bad_values_are_reported(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "a.md").write_text("---\ntitle: A\nstatus: maybe\ndue: Friday\n---\n", encoding="utf-8")
            notes, problems = ttobak.load_notes(Path(d))
        self.assertEqual(notes[0]["status"], "todo")
        self.assertIsNone(notes[0]["due"])
        self.assertEqual(notes[0]["due_note"], "Friday")
        self.assertEqual(len(problems), 2)

    def test_build_to_folder(self):
        with tempfile.TemporaryDirectory() as d:
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                ttobak.main(["build", "--out", d])
            self.assertTrue(Path(d, "index.html").exists())
            self.assertIn("window.TTOBAK", Path(d, "data.js").read_text(encoding="utf-8"))


class Collectors(unittest.TestCase):
    def test_jira_writes_only_changes(self):
        with tempfile.TemporaryDirectory() as d:
            env = {"TTOBAK_INBOX": d}
            first = run("scripts/jira-to-inbox.py", "--from-json", str(FIX / "jira-search.json"), env=env)
            again = run("scripts/jira-to-inbox.py", "--from-json", str(FIX / "jira-search.json"), env=env)
            self.assertIn("new 2", first)
            self.assertIn("unchanged 2", again)
            text = Path(d, "ticket", "OPS-77.md").read_text(encoding="utf-8")
            self.assertIn("ADF description from Jira Cloud.", text)

    def test_alerts_group_and_resolve(self):
        with tempfile.TemporaryDirectory() as d:
            env = {"TTOBAK_INBOX": d}
            out = run("scripts/alertmanager-to-inbox.py", "--from-json", str(FIX / "alerts-1.json"), env=env)
            self.assertIn("3 alerts in 2 groups", out)
            run("ttobak.py", "inbox", "--done", "alert/KubeJobFailed-shop.md", env=env)
            out = run("scripts/alertmanager-to-inbox.py", "--from-json", str(FIX / "alerts-2.json"), env=env)
            self.assertIn("resolved 1", out)
            self.assertIn('state: "resolved"', Path(d, "alert", "KubeJobFailed-shop.md").read_text(encoding="utf-8"))
            self.assertFalse(Path(d, "_done", "alert", "KubeJobFailed-shop.md").exists())


class Prefs(unittest.TestCase):
    """Title, subtitle and language chosen on the page are kept next to the config."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = ttobak.CONFIG_FILE
        ttobak.CONFIG_FILE = Path(self.tmp.name) / "ttobak.json"
        ttobak.CONFIG_FILE.write_text('{"title": "Base", "subtitle": "Sub", "lang": "en"}', encoding="utf-8")

    def tearDown(self):
        ttobak.CONFIG_FILE = self.old
        self.tmp.cleanup()

    def test_saved_prefs_win_and_empty_resets(self):
        ttobak.save_prefs({"title": "  My   board ", "lang": "ja"})
        cfg = ttobak.load_config()
        self.assertEqual((cfg["title"], cfg["subtitle"], cfg["lang"]), ("My board", "Sub", "ja"))
        self.assertEqual(ttobak.load_config(with_prefs=False)["title"], "Base")
        ttobak.save_prefs({"title": "", "lang": ""})
        self.assertEqual(ttobak.load_config()["title"], "Base")
        self.assertFalse(ttobak.prefs_file().exists())          # nothing left to store

    def test_only_known_keys_and_languages(self):
        ttobak.save_prefs({"lang": "klingon", "notes_dir": "/etc", "title": "x" * 500, "subtitle": 5})
        prefs = ttobak.load_prefs()
        self.assertEqual(set(prefs), {"title"})
        self.assertEqual(len(prefs["title"]), ttobak.PREF_MAX)

    def test_every_language_has_texts_in_the_page(self):
        js = (REPO / "site" / "app.js").read_text(encoding="utf-8")
        for code in ttobak.LANGS:
            self.assertRegex(js, rf"\n    {code}: {{\n      native:", code)

    def test_language_can_be_the_default_in_the_data(self):
        ttobak.CONFIG_FILE.write_text('{"lang": "de", "notes_dir": "n"}', encoding="utf-8")
        ttobak.save_prefs({"title": "Mein Brett"})
        args = type("A", (), {"notes": str(Path(self.tmp.name) / "n")})()
        js = ttobak.make_data(args)[0]
        self.assertIn('"title": "Mein Brett"', js)
        self.assertIn('"defaults"', js)


if __name__ == "__main__":
    unittest.main()
