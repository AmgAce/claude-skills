---
name: shared-memory
description: Persists notes, context, and facts across Claude Code sessions by reading and writing to a MEMORY.md file in the home directory.
---
# Shared Memory
Read from and write to ~/MEMORY.md to keep context across sessions.
On session start: read ~/MEMORY.md and load all facts into context.
When saving: append new facts, never overwrite unless correcting.
