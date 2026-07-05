---
name: nightly-session-digest
description: Sets up and troubleshoots the nightly Claude Code session digest — a standalone script that reads ~/.claude/projects/ session logs, summarizes new activity via the Anthropic API, and emails an HTML digest on a schedule.
---
# Nightly Session Digest

This is a standalone Python script (`digest.py` in this folder), not something
run through Claude Code itself — it's meant to be triggered nightly by
Windows Task Scheduler (or cron on Mac/Linux) so it works even when no
Claude Code session is open.

When invoked, help the user with setup and troubleshooting:
1. Point them to `README.md` in this folder for the full step-by-step walkthrough
   (Anthropic API key, Gmail app password, `.env` setup, manual test run,
   Task Scheduler registration).
2. If they report a failed run, read `~/.claude/digest.log` (or the path in
   `DIGEST_LOG_FILE`) for the traceback before guessing at the cause.
3. Never print or commit the contents of `.env` — treat API keys and the
   Gmail app password as secrets.
4. If asked to change what's summarized, where it's sent, or the schedule,
   edit `digest.py` / `.env` / the Task Scheduler entry directly rather than
   building a new mechanism.
