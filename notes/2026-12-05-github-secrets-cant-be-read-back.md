---
title: GitHub secrets can't be read back
date: 2026-12-05
tags: [github, security]
source: https://docs.github.com/en/actions/security-for-github-actions/security-guides/using-secrets-in-github-actions
---
Once a secret is saved in a GitHub repo, nobody can view its value again, not even the owner. You can only replace or delete it.

The safest way to save one from the terminal is to copy the value, then run:

```bash
pbpaste | gh secret set RESEND_API_KEY
```

Typing the value on the same line as the command is a mistake: GitHub treats it as the secret's *name*. Check `gh secret list` and look at the **time** it was updated, not just the name.
