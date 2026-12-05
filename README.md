# Today I Learnt

Small things I learn, one note at a time. Live at
**https://msadityakumar.github.io/TodayILearnt/**

## Add a note
Create a file in `notes/`, e.g. `notes/2026-12-06-my-new-thing.md`:

```markdown
---
title: What I learnt
date: 2026-12-06
tags: [python, tips]
source: https://example.com/where-i-learnt-it   (optional, delete if none)
---
The note, written in Markdown.
```

Then push it: the site updates itself in about a minute.

```bash
git add notes && git commit -m "TIL: what I learnt" && git push
```

## Preview locally
One-time setup:

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

Build and open the preview at http://localhost:8000 (Ctrl+C to stop):

```bash
.venv/bin/python build.py --serve
```

Run the tests:

```bash
.venv/bin/python -m unittest -v
```
