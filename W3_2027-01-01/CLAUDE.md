# Claude Code customisation lab

This folder holds one slash command and two skills I made, and the project rules that go with them.

## Which skill to use

| The request is about | Skill |
|---|---|
| A game prop, weapon, building or set from the Ramayana, Mahabharata or ancient India | `mythology-prop-research` |
| A job description, a CV, an upcoming client interview or a mock interview | `client-interview-preparation` |

If a request fits neither, answer normally. Do not force a skill onto it.

## Rules

- **This repository is public.** Never save a CV, job description, client or interviewer name, or finished interview report here. Write those files outside the repository and say where they are.
- Never commit passwords, API keys or `.env` files.
- Do not invent sources. Both skills label how sure each claim is (`T` `M` `L` `D` for props, `[Verified]` `[Inferred]` `[Unknown]` for interviews). Keep those labels in everything you write.
- If a web page cannot be opened, say so. A search summary does not count as having read the page.
- Commit or push only when asked.

## Checks

Before a lab folder goes to GitHub, the user runs `/check-lab <folder>`. Its checks are in `.claude/scripts/check_lab.py`. After changing that file, run `python3 .claude/scripts/test_check_lab.py`.

After writing or changing a prop brief, run this from this folder and fix what it reports:

```bash
python3 .claude/skills/mythology-prop-research/scripts/check_brief.py <brief.md>
```

## Changing a skill

- Keep `SKILL.md` short and put detail in `references/`, so it is only read when needed.
- The `description` line decides when Claude picks the skill. Write what it does and when to use it, in the words a person would type.
- Keep the folder name and the `name` in `SKILL.md` the same.
