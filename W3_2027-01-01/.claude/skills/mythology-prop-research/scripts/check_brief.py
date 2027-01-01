#!/usr/bin/env python3
"""Checks prop briefs for missing sections, ungraded decisions and dangling sources.

Usage: python3 check_brief.py brief.md [more.md ...]
Exit code 0 when every brief passes, 1 otherwise. Needs only the standard library.
It checks that citations exist, not that they are true: someone still has to read them.
"""
import re, sys
from pathlib import Path

SECTIONS = ["In the text", "Not in the text", "Physical evidence", "Design decisions", "Animation",
            "Respect and rights", "Build", "Not confirmed", "Sources"]
REF = re.compile(r"\[(S\d+)\]")


def rows(body):
    """Table rows as lists of cells, without the header and divider."""
    lines = [l.strip() for l in body.splitlines() if l.strip().startswith("|")]
    return [[c.strip() for c in l.strip("|").split("|")] for l in lines[2:]]


def check(path):
    text, bad = path.read_text(encoding="utf-8"), []
    parts = re.split(r"^## +(.+?)\s*$", text, flags=re.M)
    sec = {parts[i]: parts[i + 1] for i in range(1, len(parts) - 1, 2)}
    for s in SECTIONS:
        if s not in sec: bad.append(f"missing section: {s}")
        elif not sec[s].strip(): bad.append(f"empty section: {s}")
    for label in ("Epic", "Game role", "One idea"):
        if not re.search(rf"\*\*{label}:\*\* *\S", text): bad.append(f"missing line: {label}")
    left = sorted(set(re.findall(r"<[A-Za-z][^<>\n]{2,}>", text)))
    if left: bad.append(f"template text left in: {', '.join(left[:4])}")

    defined = {}
    for line in sec.get("Sources", "").splitlines():
        m = re.match(r"\s*- \[(S\d+)\]\s*(.*)", line)
        if m: defined[m[1]] = m[2]
    for k, v in defined.items():
        if not re.search(r"https?://\S+", v): bad.append(f"{k} has no link")
    used = set(REF.findall("".join(b for s, b in sec.items() if s != "Sources")))
    for k in sorted(used - set(defined)): bad.append(f"{k} is used but not listed under Sources")
    for k in sorted(set(defined) - used): bad.append(f"{k} is listed but never used")

    grades = []
    for r in rows(sec.get("Design decisions", "")):
        g = r[1].strip("* ") if len(r) > 2 else ""
        if g not in ("T", "M", "L", "D"): bad.append(f"decision without a valid grade: {r[0][:50]}"); continue
        grades.append(g)
        if g in "TM" and not REF.search(r[2]): bad.append(f"grade {g} without a source: {r[0][:50]}")
        if not r[2]: bad.append(f"no basis given: {r[0][:50]}")
    if grades and not set(grades) & {"T", "M"}: bad.append("no decision rests on the text or on a real object")
    for s in ("In the text", "Physical evidence"):
        for r in rows(sec.get(s, "")):
            if not REF.search(r[-1]): bad.append(f"{s}: row without a source: {r[0][:50]}")

    clips = rows(sec.get("Animation", ""))
    if not clips: bad.append("no animation clips")
    for r in clips:
        name = r[0].strip("` ")
        if len(r) < 5: bad.append(f"clip row needs five columns: {name}"); continue
        if not re.fullmatch(r"A_[A-Za-z0-9_]+", name): bad.append(f"clip name should look like A_Prop_Clip: {name}")
        if not r[1].isdigit(): bad.append(f"clip length should be a number of frames: {name}")
        if r[2] not in ("Yes", "No"): bad.append(f"Loop should be Yes or No: {name}")
        if not r[4]: bad.append(f"clip has no story reason: {name}")
    if clips and not any(r[0].strip('` ').endswith("_Idle") for r in clips): bad.append("no Idle clip")
    return bad, grades, len(clips), len(defined)


def main():
    files = [Path(a) for a in sys.argv[1:]]
    if not files: sys.exit(__doc__)
    failed = False
    for f in files:
        if not f.is_file(): print(f"{f}: not found"); failed = True; continue
        bad, grades, clips, sources = check(f)
        if bad: failed = True; print(f"{f.name}: {len(bad)} problem(s)"); [print(f"  - {b}") for b in bad]
        else: print(f"{f.name}: OK ({', '.join(f'{grades.count(g)} {g}' for g in 'TMLD')}; {clips} clips; {sources} sources)")
    sys.exit(failed)


if __name__ == "__main__":
    main()
