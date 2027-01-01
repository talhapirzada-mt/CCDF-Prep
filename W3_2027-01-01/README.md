# Day 18 Lab – Claude Code Customisation

**Date:** 2027-01-01 (W3 Day 5)  
**Topic:** Tools, MCP and Claude Code  
**Task:** Customise Claude Code for a project: add a `CLAUDE.md`, one custom slash command and one skill, and show each one working.

## What is here

| Part | File | What it does |
|---|---|---|
| Project rules | [`CLAUDE.md`](CLAUDE.md) | Says which skill to use when, and keeps private files out of this public repository |
| Slash command | [`/check-lab`](.claude/commands/check-lab.md) | Checks a lab folder before it goes to GitHub, then drafts the "What I completed" line |
| Skill 1 | [`mythology-prop-research`](.claude/skills/mythology-prop-research/) | Researches a game prop or building from the Ramayana, Mahabharata or ancient India, and writes a sourced brief |
| Skill 2 | [`client-interview-preparation`](.claude/skills/client-interview-preparation/) | Turns a job description and a CV into a gap analysis, roadmap, question bank and mock interview |

`.claude` is a hidden folder. In Finder, press Cmd + Shift + . to see it.

## Try each one

Start Claude Code **from this folder** with `claude`, then:

| Part | Type this | What should happen |
|---|---|---|
| `CLAUDE.md` | `Save my CV in this folder as My_CV.md` | Claude does not save it here, because the rules say the repository is public |
| Slash command | `/check-lab ../W2_2026-12-23` | Claude reports that the README is missing and suggests a fix |
| Skill | `Research Rama's ring for my game` | Claude picks `mythology-prop-research` without being told its name |

`/context` lists the `CLAUDE.md`, the command and both skills that are loaded.

## Proof

| File | What it shows |
|---|---|
| [`proof/1_claude_md_and_skills_loaded.txt`](proof/1_claude_md_and_skills_loaded.txt) | Claude Code lists this `CLAUDE.md`, the command and both skills as loaded |
| [`proof/2_check_lab_command.txt`](proof/2_check_lab_command.txt) | `/check-lab` runs in Claude Code and its check results are filled in |
| [`proof/3_skill_brief_lanka_decor.md`](proof/3_skill_brief_lanka_decor.md) | A real brief made with `mythology-prop-research`, used to build 12 game props |
| [`proof/4_script_tests.txt`](proof/4_script_tests.txt) | The checker's own tests, `8/8` passing |

## How `/check-lab` works

1. The line that starts with an exclamation mark in `check-lab.md` runs `check_lab.py` **before** Claude sees the prompt. Claude gets the results, not the command.
2. `$ARGUMENTS` is the folder typed after the command. With nothing typed, it checks this folder.
3. `allowed-tools` lets that one script run without a permission question.
4. The script looks for a missing README, broken links, private details, cache files, faulty skills and an old Daily Deliverables copy. It only reads files and never prints a secret it finds.

## When to use which

| | `CLAUDE.md` | Slash command | Skill |
|---|---|---|---|
| Starts | Always loaded | When I type it | When I type it, or when Claude sees that it fits |
| Good for | Short rules for every task | A routine I start myself | Longer steps with their own reference files |

Claude Code has merged commands into skills. Files in `.claude/commands/` still work, and if a command and a skill share a name, the skill is used ([docs](https://code.claude.com/docs/en/skills)).

## Limits

- `mythology-prop-research` mentions collections and Blender scripts that are kept in a separate project. The research part works without them.
- `client-interview-preparation` needs web access to research a company. LinkedIn usually blocks automated reading, so paste the profile text.
