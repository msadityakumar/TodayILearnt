"""Tests for build.py.  Run: python -m unittest -v"""
import tempfile
import unittest
from datetime import date
from pathlib import Path

import build

GOOD = """---
title: My note
date: 2026-12-05
tags: [Python, GitHub Actions]
source: https://example.com/post
---
Some **bold** text and `code`.
"""


class TestParsing(unittest.TestCase):
    def test_reads_all_fields(self):
        n = build.parse_note(GOOD, "my-note")
        self.assertEqual(n.title, "My note")
        self.assertEqual(n.date, date(2026, 12, 5))
        self.assertEqual(n.tags, ["Python", "GitHub Actions"])
        self.assertEqual(n.tag_slugs, ["python", "github-actions"])
        self.assertEqual(n.source, "https://example.com/post")
        self.assertIn("<strong>bold</strong>", n.body_html)

    def test_source_is_optional(self):
        n = build.parse_note(GOOD.replace("source: https://example.com/post\n", ""), "x")
        self.assertEqual(n.source, "")

    def test_helpful_errors(self):
        cases = {
            "no header": "just text",
            "'title' is required": GOOD.replace("title: My note", "title:"),
            "'date' must look like": GOOD.replace("2026-12-05", "5 Dec"),
            "at least one tag": GOOD.replace("[Python, GitHub Actions]", "[]"),
            "must be a full link": GOOD.replace("https://example.com/post", "example.com"),
        }
        for expected, text in cases.items():
            with self.assertRaises(build.NoteError, msg=expected) as ctx:
                build.parse_note(text, "bad")
            if expected != "no header":
                self.assertIn(expected, str(ctx.exception))


class TestBuild(unittest.TestCase):
    def test_builds_pages_newest_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            notes_dir, out = Path(tmp, "notes"), Path(tmp, "_site")
            notes_dir.mkdir()
            Path(notes_dir, "old.md").write_text(GOOD.replace("2026-12-05", "2026-01-01").replace("My note", "Old one"))
            Path(notes_dir, "new.md").write_text(GOOD.replace("My note", "New one"))
            build.build(notes_dir, out)

            index = (out / "index.html").read_text()
            self.assertLess(index.index("New one"), index.index("Old one"))
            self.assertTrue((out / "notes" / "new.html").exists())
            self.assertTrue((out / "tags" / "github-actions.html").exists())
            self.assertTrue((out / "style.css").exists())
            self.assertIn("https://example.com/post", (out / "notes" / "new.html").read_text())

    def test_title_is_escaped(self):
        n = build.parse_note(GOOD.replace("My note", "<b>x</b>"), "x")
        self.assertNotIn("<b>x</b>", build.render_note(n).split("<div class=\"content\">")[0])


class TestServer(unittest.TestCase):
    def test_busy_port_moves_to_next(self):
        first = build.open_server(8765)
        try:
            second = build.open_server(8765)
            self.assertEqual(second.server_address[1], 8766)
            second.server_close()
        finally:
            first.server_close()


if __name__ == "__main__":
    unittest.main()
