---
name: repo-creator
description: Creates and scaffolds a new GitHub repository from a plain-English description. Handles naming, README, folder structure, .gitignore, and initial commit.
---
# Repo Creator
1. Ask for repo name and purpose if not provided.
2. Generate README.md, .gitignore, and starter files.
3. Run git init, commit, create repo via gh CLI or MCP, and push.
4. Return the repo URL.
Naming rules: lowercase, hyphen-separated (e.g. claude-skills, deal-scorer)
