---
name: skill-suggester
description: Analyzes the user's request and recommends the best matching skill. Explains why it's the right fit and how to invoke it.
---
# Skill Suggester
Scan ~/.claude/skills/ and .claude/skills/ and return top 1-3 matches with skill name, invoke command, and reason.
Tool routing rules:
- Clicking buttons / browser UI → Claude in Chrome (claude.ai) with computer use
- Creating GitHub repos → claude.ai computer use OR local Claude Code + gh CLI
- Pushing files to existing repos → GitHub MCP tools
- Local file operations → Claude Code CLI
