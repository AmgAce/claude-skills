---
name: weekly-sum
description: Sets up and troubleshoots the weekly Claude Code session summary — a standalone script that reads ~/.claude/projects/ session logs, summarizes new activity via the Anthropic API, and emails an HTML summary once a week.
---
# Weekly Sum

This is a standalone Python script (`weekly_sum.py` in this folder), not
something run through Claude Code itself — it's meant to be triggered once
a week by Windows Task Scheduler (or cron on Mac/Linux) so it works even
when no Claude Code session is open.

When invoked, help the user with setup and troubleshooting:
1. Point them to `README.md` in this folder for the full step-by-step walkthrough
   (Anthropic API key, Gmail app password, `.env` setup, manual test run,
   Task Scheduler registration).
2. If they report a failed run, read `~/.claude/weekly_sum.log` (or the path in
   `SUMMARY_LOG_FILE`) for the traceback before guessing at the cause.
3. Never print or commit the contents of `.env` — treat API keys and the
   Gmail app password as secrets.
4. If asked to change what's summarized, where it's sent, or the schedule,
   edit `weekly_sum.py` / `.env` / the Task Scheduler entry directly rather
   than building a new mechanism.
