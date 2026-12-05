---
title: GitHub Actions schedules run in UTC
date: 2026-12-05
tags: [github, automation]
source: https://docs.github.com/en/actions/writing-workflows/choosing-when-your-workflow-runs/events-that-trigger-workflows#schedule
---
A `cron` schedule in a GitHub workflow always uses UTC time, not my local time.

India is UTC + 5:30, so **6:00 AM IST = 00:30 UTC**:

```yaml
schedule:
  - cron: "30 0 * * *"   # minute hour day month weekday
```

Scheduled runs can also start 5 to 30 minutes late when GitHub is busy.
