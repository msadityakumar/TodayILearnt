#!/usr/bin/env python3
"""Today I Learnt - turns Markdown notes into a small static website.

Notes live in notes/*.md and start with a header ("front matter"):

    ---
    title: GitHub secrets can't be read back
    date: 2026-12-05
    tags: [github, security]
    source: https://docs.github.com/...      (optional)
    ---
    The note itself, written in Markdown.

Build:            python build.py
Build + preview:  python build.py --serve     (opens http://localhost:8000)
Test:             python -m unittest -v
"""
from __future__ import annotations

import argparse
import functools
import html
import re
import shutil
import sys
import webbrowser
from dataclasses import dataclass, field
from datetime import date
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent
NOTES_DIR = ROOT / "notes"
STATIC_DIR = ROOT / "static"
SITE_DIR = ROOT / "_site"
SITE_TITLE = "Today I Learnt"
SITE_TAGLINE = "Small things I learn, one note at a time."


class NoteError(ValueError):
    """A note file is missing something or has a typo."""


@dataclass
class Note:
    slug: str
    title: str
    date: date
    tags: list[str]
    body_html: str
    source: str = ""
    tag_slugs: list[str] = field(default_factory=list)

    def __post_init__(self):
        self.tag_slugs = [tag_slug(t) for t in self.tags]


# ---------------------------------------------------------------- parsing
def tag_slug(tag: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", tag.lower()).strip("-")


def parse_front_matter(text: str, name: str) -> tuple[dict, str]:
    """Split '---' header from the body and read its 'key: value' lines."""
    match = re.match(r"\A---\s*\n(.*?)\n---\s*\n?(.*)\Z", text, re.S)
    if not match:
        raise NoteError(f"{name}: must start with a '---' header block")
    meta = {}
    for line in match.group(1).splitlines():
        if not line.strip():
            continue
        if ":" not in line:
            raise NoteError(f"{name}: can't read header line {line!r} (expected 'key: value')")
        key, value = line.split(":", 1)
        meta[key.strip().lower()] = value.strip()
    return meta, match.group(2)


def parse_note(text: str, slug: str) -> Note:
    name = f"{slug}.md"
    meta, body = parse_front_matter(text, name)

    title = meta.get("title", "").strip("\"'")
    if not title:
        raise NoteError(f"{name}: 'title' is required")
    try:
        when = date.fromisoformat(meta.get("date", ""))
    except ValueError:
        raise NoteError(f"{name}: 'date' must look like 2026-12-05") from None

    raw_tags = meta.get("tags", "").strip("[]")
    tags = [t.strip().strip("\"'") for t in raw_tags.split(",") if t.strip()]
    if not tags:
        raise NoteError(f"{name}: add at least one tag, e.g. tags: [python]")

    source = meta.get("source", "")
    if source and not source.startswith(("http://", "https://")):
        raise NoteError(f"{name}: 'source' must be a full link starting with https://")

    body_html = markdown.markdown(body, extensions=["fenced_code", "tables"])
    return Note(slug, title, when, tags, body_html, source)


def load_notes(notes_dir: Path = NOTES_DIR) -> list[Note]:
    notes = [parse_note(p.read_text(encoding="utf-8"), p.stem)
             for p in sorted(notes_dir.glob("*.md"))]
    return sorted(notes, key=lambda n: (n.date, n.slug), reverse=True)


# ---------------------------------------------------------------- rendering
e = html.escape


def nice_date(d: date) -> str:
    return f"{d.day} {d:%b %Y}"


def page(title: str, body: str, root: str) -> str:
    """Shared layout. `root` is the relative path back to the site's top."""
    full_title = SITE_TITLE if title == SITE_TITLE else f"{title} · {SITE_TITLE}"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(full_title)}</title>
<link rel="stylesheet" href="{root}style.css">
</head>
<body>
<header class="site-header"><a href="{root}index.html" class="site-name">{SITE_TITLE}</a></header>
<main>
{body}
</main>
<footer class="site-footer">Built from Markdown notes · <a href="{root}index.html">All notes</a></footer>
</body>
</html>
"""


def tag_links(note: Note, root: str) -> str:
    return " ".join(f'<a class="tag" href="{root}tags/{s}.html">#{e(t)}</a>'
                    for t, s in zip(note.tags, note.tag_slugs))


def note_list(notes: list[Note], root: str) -> str:
    items = "\n".join(f"""  <li>
    <time datetime="{n.date.isoformat()}">{nice_date(n.date)}</time>
    <a class="note-link" href="{root}notes/{n.slug}.html">{e(n.title)}</a>
    <span class="tags">{tag_links(n, root)}</span>
  </li>""" for n in notes)
    return f'<ul class="note-list">\n{items}\n</ul>'


def render_index(notes: list[Note], tags: dict[str, list[Note]]) -> str:
    cloud = " ".join(
        f'<a class="tag" href="tags/{s}.html">#{e(ns[0].tags[ns[0].tag_slugs.index(s)])}'
        f' <span class="count">{len(ns)}</span></a>'
        for s, ns in sorted(tags.items()))
    body = f"""<h1>{SITE_TITLE}</h1>
<p class="tagline">{SITE_TAGLINE} <span class="muted">{len(notes)} notes so far.</span></p>
<nav class="tag-cloud">{cloud}</nav>
{note_list(notes, "") if notes else '<p class="muted">No notes yet. Add one to the notes folder.</p>'}"""
    return page(SITE_TITLE, body, "")


def render_note(note: Note) -> str:
    source = (f'<p class="source">Source: <a href="{e(note.source)}" rel="noopener">'
              f'{e(note.source)}</a></p>') if note.source else ""
    body = f"""<article>
<p class="meta"><time datetime="{note.date.isoformat()}">{nice_date(note.date)}</time> {tag_links(note, "../")}</p>
<h1>{e(note.title)}</h1>
<div class="content">
{note.body_html}
</div>
{source}
</article>
<p><a href="../index.html">← All notes</a></p>"""
    return page(note.title, body, "../")


def render_tag(name: str, notes: list[Note]) -> str:
    body = f"""<h1>#{e(name)}</h1>
<p class="tagline muted">{len(notes)} note{'s' if len(notes) != 1 else ''} tagged #{e(name)}</p>
{note_list(notes, "../")}
<p><a href="../index.html">← All notes</a></p>"""
    return page(f"#{name}", body, "../")


# ---------------------------------------------------------------- build
def build(notes_dir: Path = NOTES_DIR, out: Path = SITE_DIR) -> list[Note]:
    notes = load_notes(notes_dir)
    tags: dict[str, list[Note]] = {}
    for n in notes:
        for s in n.tag_slugs:
            tags.setdefault(s, []).append(n)

    if out.exists():
        shutil.rmtree(out)
    (out / "notes").mkdir(parents=True)
    (out / "tags").mkdir()
    shutil.copytree(STATIC_DIR, out, dirs_exist_ok=True)

    (out / "index.html").write_text(render_index(notes, tags), encoding="utf-8")
    for n in notes:
        (out / "notes" / f"{n.slug}.html").write_text(render_note(n), encoding="utf-8")
    for s, ns in tags.items():
        name = ns[0].tags[ns[0].tag_slugs.index(s)]
        (out / "tags" / f"{s}.html").write_text(render_tag(name, ns), encoding="utf-8")
    (out / ".nojekyll").write_text("")   # tell GitHub Pages not to run Jekyll
    return notes


def open_server(port: int, tries: int = 10) -> ThreadingHTTPServer:
    """Start on `port`; if it's busy (e.g. another preview), try the next ones."""
    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(SITE_DIR))
    for p in range(port, port + tries):
        try:
            return ThreadingHTTPServer(("127.0.0.1", p), handler)
        except OSError:
            print(f"Port {p} is busy, trying {p + 1}…")
    raise SystemExit(f"ERROR: ports {port}-{port + tries - 1} are all busy. "
                     f"Try: python build.py --serve --port 9000")


def serve(port: int) -> None:
    server = open_server(port)
    url = f"http://localhost:{server.server_address[1]}/"
    with server:
        print(f"Preview running at {url}  (press Ctrl+C to stop)")
        webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")


def main() -> int:
    ap = argparse.ArgumentParser(description="Build the Today I Learnt site.")
    ap.add_argument("--serve", action="store_true", help="preview at http://localhost:8000")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()
    try:
        notes = build()
    except NoteError as exc:
        print(f"ERROR in notes/{exc}", file=sys.stderr)
        return 1
    print(f"Built {len(notes)} notes into {SITE_DIR.relative_to(ROOT)}/")
    if args.serve:
        serve(args.port)
    return 0


if __name__ == "__main__":
    sys.exit(main())
