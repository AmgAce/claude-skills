#!/usr/bin/env python3
"""Weekly Claude Code session summary.

Reads new activity from ~/.claude/projects/*/*.jsonl since the last run,
summarizes each session via the Anthropic API, and emails a combined
HTML summary grouped by project. Intended to be run once a week by a
scheduler (see README.md for Windows Task Scheduler setup).
"""

import json
import logging
import os
import smtplib
import sys
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from html import escape
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from anthropic import Anthropic  # noqa: E402  (import after load_dotenv on purpose)

CLAUDE_PROJECTS_DIR = Path(
    os.environ.get("CLAUDE_PROJECTS_DIR", Path.home() / ".claude" / "projects")
)
STATE_FILE = Path(
    os.environ.get("SUMMARY_STATE_FILE", Path.home() / ".claude" / "weekly_sum_state.json")
)
LOG_FILE = Path(
    os.environ.get("SUMMARY_LOG_FILE", Path.home() / ".claude" / "weekly_sum.log")
)
MODEL = os.environ.get("SUMMARY_MODEL", "claude-sonnet-5")
MAX_TRANSCRIPT_CHARS = 12000

ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY")
GMAIL_ADDRESS = os.environ.get("GMAIL_ADDRESS")
GMAIL_APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD")
SUMMARY_TO_EMAIL = os.environ.get("SUMMARY_TO_EMAIL", "304ocks@gmail.com")

LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
logger = logging.getLogger("weekly_sum")
logger.setLevel(logging.INFO)
_file_handler = logging.FileHandler(LOG_FILE)
_file_handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
logger.addHandler(_file_handler)
logger.addHandler(logging.StreamHandler(sys.stdout))


def load_state():
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text())
        except Exception:
            logger.warning("Could not parse state file %s, starting fresh", STATE_FILE)
    return {"processed": {}, "last_run_at": None}


def save_state(state):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2))


def extract_text(content):
    """Pull plain text out of a Claude Code message `content` field."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if not isinstance(block, dict):
                continue
            btype = block.get("type")
            if btype == "text":
                parts.append(block.get("text", ""))
            elif btype == "tool_use":
                parts.append(f"[used tool: {block.get('name', 'unknown')}]")
        return "\n".join(p for p in parts if p)
    return ""


def decode_project_dir(dirname):
    """Best-effort fallback label when a session log has no cwd field."""
    name = dirname.lstrip("-").replace("-", "/")
    return name.rstrip("/").split("/")[-1] or dirname


def parse_session_file(path, start_line):
    """Return (label, transcript, total_line_count) for content at/after start_line, or None."""
    lines = path.read_text(errors="ignore").splitlines()
    total_lines = len(lines)
    new_lines = lines[start_line:]
    if not new_lines:
        return None

    cwd = None
    turns = []
    for raw in new_lines:
        raw = raw.strip()
        if not raw:
            continue
        try:
            record = json.loads(raw)
        except json.JSONDecodeError:
            continue
        cwd = record.get("cwd", cwd)
        rtype = record.get("type")
        if rtype not in ("user", "assistant"):
            continue
        message = record.get("message") or {}
        role = message.get("role", rtype)
        text = extract_text(message.get("content"))
        if text.strip():
            turns.append(f"{role.upper()}: {text.strip()}")

    if not turns:
        return None

    label = Path(cwd).name if cwd else decode_project_dir(path.parent.name)
    transcript = "\n\n".join(turns)
    if len(transcript) > MAX_TRANSCRIPT_CHARS:
        half = MAX_TRANSCRIPT_CHARS // 2
        transcript = transcript[:half] + "\n\n...[truncated]...\n\n" + transcript[-half:]

    return label, transcript, total_lines


SUMMARY_PROMPT = """{context_note}

Project/folder: {label}

Transcript:
{transcript}

Respond with ONLY a JSON object (no markdown fences, no extra text) with this exact shape:
{{
  "summary": "2-4 sentence summary of what was discussed or done",
  "decisions": ["decision 1", "..."],
  "action_items": ["action item 1", "..."],
  "unfinished_tasks": ["unfinished task 1", "..."],
  "follow_ups": ["follow-up 1", "..."]
}}
Use an empty list [] for any category that does not apply. Only include items
that are actually supported by the transcript; do not invent content."""


def summarize_session(client, label, transcript, is_continuation):
    context_note = (
        "This is a continuation of a previous session (only new messages since "
        "the last weekly summary run are shown below)."
        if is_continuation
        else "This is the transcript of a Claude Code session."
    )
    prompt = SUMMARY_PROMPT.format(context_note=context_note, label=label, transcript=transcript)

    response = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = "".join(block.text for block in response.content if block.type == "text").strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        if "\n" in raw:
            raw = raw.split("\n", 1)[1]

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        logger.warning("Could not parse model output as JSON for %s; using raw text", label)
        return {
            "summary": raw[:1000],
            "decisions": [],
            "action_items": [],
            "unfinished_tasks": [],
            "follow_ups": [],
        }


def render_checklist_item(items, label):
    box = "&#9745;" if items else "&#9744;"  # checked / unchecked box
    bullets = ""
    if items:
        li = "".join(f"<li style='margin:2px 0;'>{escape(str(i))}</li>" for i in items)
        bullets = f"<ul style='margin:4px 0 8px 20px;padding:0;'>{li}</ul>"
    return f"<div style='margin:4px 0;'>{box} {escape(label)}{bullets}</div>"


def render_session_card(session):
    checklist_html = "".join(
        [
            render_checklist_item(session["decisions"], "Decisions made"),
            render_checklist_item(session["action_items"], "Action items created"),
            render_checklist_item(session["unfinished_tasks"], "Tasks left unfinished"),
            render_checklist_item(session["follow_ups"], "Follow-ups needed"),
        ]
    )
    return f"""
    <div style="border:1px solid #ddd;border-radius:8px;padding:14px 16px;margin-bottom:12px;background:#fafafa;">
      <div style="font-size:13px;color:#666;margin-bottom:6px;">{escape(session['time'])}</div>
      <p style="margin:0 0 10px 0;">{escape(session['summary'])}</p>
      {checklist_html}
    </div>
    """


def render_summary(sessions_by_label, period_label):
    if not sessions_by_label:
        return None
    sections = []
    for label in sorted(sessions_by_label):
        cards = "".join(render_session_card(s) for s in sessions_by_label[label])
        sections.append(
            f"""
        <h2 style="font-size:16px;border-bottom:2px solid #333;padding-bottom:4px;margin-top:24px;">{escape(label)}</h2>
        {cards}
        """
        )
    body = "".join(sections)
    return f"""<html><body style="font-family:Arial,Helvetica,sans-serif;color:#222;max-width:700px;margin:0 auto;">
    <h1 style="font-size:20px;">Weekly Claude Session Summary &mdash; {period_label}</h1>
    {body}
    </body></html>"""


def send_email(html_body, period_label):
    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"Weekly Claude Session Summary - {period_label}"
    msg["From"] = GMAIL_ADDRESS
    msg["To"] = SUMMARY_TO_EMAIL
    msg.attach(MIMEText(html_body, "html"))
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
        server.sendmail(GMAIL_ADDRESS, [SUMMARY_TO_EMAIL], msg.as_string())


def format_period(last_run_at, now):
    if not last_run_at:
        return f"through {now:%b %d, %Y}"
    try:
        start = datetime.fromisoformat(last_run_at)
    except ValueError:
        return f"through {now:%b %d, %Y}"
    return f"{start:%b %d} – {now:%b %d, %Y}"


def main():
    dry_run = "--dry-run" in sys.argv
    try:
        missing = [
            name
            for name, val in [
                ("ANTHROPIC_API_KEY", ANTHROPIC_API_KEY),
                ("GMAIL_ADDRESS", GMAIL_ADDRESS),
                ("GMAIL_APP_PASSWORD", GMAIL_APP_PASSWORD),
            ]
            if not val
        ]
        if missing:
            raise RuntimeError(f"Missing required environment variables: {', '.join(missing)}")

        state = load_state()
        processed = state.setdefault("processed", {})
        client = Anthropic(api_key=ANTHROPIC_API_KEY)

        session_files = sorted(CLAUDE_PROJECTS_DIR.glob("*/*.jsonl"))
        logger.info("Found %d session file(s) under %s", len(session_files), CLAUDE_PROJECTS_DIR)

        sessions_by_label = {}
        updates = {}

        for path in session_files:
            key = str(path)
            start_line = processed.get(key, 0)
            try:
                parsed = parse_session_file(path, start_line)
            except Exception:
                logger.exception("Failed to parse %s", path)
                continue
            if not parsed:
                continue
            label, transcript, total_lines = parsed

            try:
                result = summarize_session(client, label, transcript, is_continuation=start_line > 0)
            except Exception:
                logger.exception("Failed to summarize %s", path)
                continue

            sessions_by_label.setdefault(label, []).append(
                {
                    "time": datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d %H:%M"),
                    "summary": result.get("summary", ""),
                    "decisions": result.get("decisions", []) or [],
                    "action_items": result.get("action_items", []) or [],
                    "unfinished_tasks": result.get("unfinished_tasks", []) or [],
                    "follow_ups": result.get("follow_ups", []) or [],
                }
            )
            updates[key] = total_lines

        now = datetime.now()
        period_label = format_period(state.get("last_run_at"), now)
        html = render_summary(sessions_by_label, period_label)

        if not html:
            logger.info("No new session activity since last run; nothing to send")
            return

        if dry_run:
            preview_path = Path("weekly_sum_preview.html")
            preview_path.write_text(html)
            logger.info(
                "Dry run: wrote preview to %s (no email sent, state not saved)", preview_path
            )
            return

        send_email(html, period_label)
        processed.update(updates)
        state["last_run_at"] = now.isoformat()
        save_state(state)
        session_count = sum(len(v) for v in sessions_by_label.values())
        logger.info(
            "Weekly summary sent for %s: %d session(s) across %d project(s)",
            period_label,
            session_count,
            len(sessions_by_label),
        )

    except Exception:
        logger.exception("Weekly summary run failed")
        sys.exit(1)


if __name__ == "__main__":
    main()
