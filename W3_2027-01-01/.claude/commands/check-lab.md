---
description: Check a daily lab folder before it goes to the public repository, then draft the "What I completed" line
argument-hint: "[lab folder, default: this project]"
allowed-tools: Bash(python3 .claude/scripts/check_lab.py:*), Read, Glob, Grep
---

# Check a lab folder

Result of the automatic checks:

!`python3 .claude/scripts/check_lab.py "$ARGUMENTS"`

Using that result:

1. Say in one line whether the folder is ready to push.
2. For every FAIL and WARN, give the file, the problem and the smallest fix. Do not change anything yet.
3. Read the folder's `README.md`, then draft the "What I completed" line for the daily plan: one sentence, at most 50 words, only things that are really in the folder.

Never commit or push from this command.
