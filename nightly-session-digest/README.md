# Nightly Claude Session Digest

Every night, this script scans your `~/.claude/projects/` session logs for
anything new since the last run, asks the Anthropic API to summarize each
session, and emails you one combined HTML digest grouped by project.

It's a plain Python script, not a Claude Code skill invocation — it needs to
run on its own at 2am whether or not you have Claude Code open, so it's
driven by Windows Task Scheduler.

## What it does

- Reads every `*.jsonl` file under `~/.claude/projects/`
- Tracks how many lines of each file it already processed (`digest_state.json`),
  so re-runs only summarize *new* content, not the whole history again
- For each new chunk of conversation, calls the Anthropic API for:
  - a short summary
  - a checklist: Decisions made / Action items created / Tasks left unfinished / Follow-ups needed
- Groups everything by project (the session's working directory) into one HTML email
- Sends it via Gmail SMTP using an app password
- Logs every run, including full tracebacks on failure, to `~/.claude/digest.log`

## A heads-up on the model name

You asked for `claude-sonnet-4-6` — that isn't a real Anthropic model ID.
The script defaults to `claude-sonnet-5` via the `DIGEST_MODEL` env var.
Check https://console.anthropic.com for the current list of model IDs if you
want to point it at something else; just change `DIGEST_MODEL` in `.env`,
no code changes needed.

---

## Step 1 — Get an Anthropic API key

1. Go to https://console.anthropic.com/settings/keys
2. Create a new API key, copy it (you won't see it again)
3. You'll need billing set up on the account — the digest calls the API once
   per new session chunk, which is normal pay-as-you-go usage, not a Claude
   subscription feature

## Step 2 — Create a Gmail app password (for sending)

App passwords only work if 2-Step Verification is on for the **sending**
Gmail account (this can be a different account than the recipient).

1. Turn on 2-Step Verification: https://myaccount.google.com/signinoptions/two-step-verification
2. Then go to https://myaccount.google.com/apppasswords
3. Create an app password (name it e.g. "claude-digest"), copy the 16-character password
4. This is the *sending* account's credential — the digest goes **to**
   `304ocks@gmail.com` regardless of which Gmail account sends it

## Step 3 — Install the script locally

This needs to run on the machine where `~/.claude/projects/` actually lives
(your Windows PC), not in a cloud sandbox.

```powershell
# Copy/clone this folder somewhere permanent, e.g.:
mkdir C:\Users\<you>\claude-digest
# copy nightly-session-digest\* into it

cd C:\Users\<you>\claude-digest
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## Step 4 — Configure secrets

```powershell
copy .env.example .env
notepad .env
```

Fill in:
```
ANTHROPIC_API_KEY=sk-ant-...
GMAIL_ADDRESS=your-sending-account@gmail.com
GMAIL_APP_PASSWORD=<the 16-char app password from Step 2>
DIGEST_TO_EMAIL=304ocks@gmail.com
DIGEST_MODEL=claude-sonnet-5
```

`.env` is already in `.gitignore` — never commit it.

## Step 5 — Test one manual run before scheduling anything

First, a dry run — no email sent, no state saved, so you can re-run it freely:

```powershell
venv\Scripts\activate
python digest.py --dry-run
```

This writes `digest_preview.html`. Open it in a browser and check the
summaries look right and are grouped sensibly by project.

Once that looks good, do a real run:

```powershell
python digest.py
```

Check:
- The email actually arrives at `304ocks@gmail.com`
- `%USERPROFILE%\.claude\digest.log` has an `INFO` line like
  `Digest sent: N session(s) across M project(s)`
- Run it again immediately — it should log `No new session activity since
  last run; nothing to send` and NOT send a duplicate email (this confirms
  state tracking works)

If something fails, the traceback is in `digest.log` — read that before
re-running.

## Step 6 — Schedule it with Windows Task Scheduler

**Option A — GUI:**
1. Open Task Scheduler → Create Task (not "Basic Task", so you get more options)
2. General tab: name it `ClaudeSessionDigest`, select "Run whether user is
   logged on or not"
3. Triggers tab: New → Daily → start time `2:00:00 AM`
4. Actions tab: New → Program/script: full path to `run_digest.bat`
   (e.g. `C:\Users\<you>\claude-digest\run_digest.bat`) → Start in: the same
   folder
5. Conditions tab: uncheck "Start the task only if the computer is on AC
   power" if this is a laptop that might be on battery at 2am
6. Save, entering your Windows password if prompted (required for "run
   whether logged on or not")

**Option B — command line (run as yourself, elevated if needed):**
```powershell
schtasks /create /tn "ClaudeSessionDigest" ^
  /tr "\"C:\Users\<you>\claude-digest\run_digest.bat\"" ^
  /sc daily /st 02:00 /rl highest
```

**Verify it's wired up correctly without waiting for 2am:**
```powershell
schtasks /run /tn "ClaudeSessionDigest"
```
Then check `digest.log` and your inbox, same as the manual test in Step 5.

## Ongoing maintenance

- **Errors don't vanish**: every run logs to `~/.claude/digest.log`
  (append-only). If a nightly run fails, check that file — state is only
  saved after a *successful* email send, so a failed run's content will be
  retried on the next run rather than lost.
- **Rotating the log**: this is a plain append-only file; delete or archive
  it occasionally if it grows large.
- **Changing the recipient/model/schedule**: edit `.env` for recipient/model,
  or edit the Task Scheduler trigger for timing — no code changes needed.
- **Resetting history**: delete `~/.claude/digest_state.json` if you ever
  want the next run to re-summarize everything from scratch.
