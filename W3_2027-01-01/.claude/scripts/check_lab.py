"""Checks a lab folder before it goes to a public repository. It only reads files. Used by the /check-lab command.

Always exits with 0: Claude Code cancels a slash command when its shell line fails, and Claude needs to see the problems."""
import filecmp, re, subprocess, sys
from pathlib import Path

TEXT = {".md", ".txt", ".py", ".json", ".csv", ".js", ".ts", ".sh", ".yml", ".yaml", ".toml", ""}
PRIVATE = {
    "home folder path": re.compile(r"/(?:Users|home)/[\w.-]+/"),
    "e-mail address": re.compile(r"\b[\w.+-]+@(?!example\.(?:com|org|net)\b)[\w-]+\.[A-Za-z]{2,}\b"),  # example.com is reserved for samples
    "key or token": re.compile(r"sk-ant-[\w-]{8,}|AKIA[0-9A-Z]{16}|gh[pousr]_\w{20,}|-----BEGIN [A-Z ]*PRIVATE KEY"),
}
PERSONAL_NAME = re.compile(r"(?i)(?:^|[ _.-])(?:cv|resume|jd|job[ _-]?description|interview-prep)(?:[ _.-]|$)")
JUNK = {".DS_Store", "__pycache__"}
LINK = re.compile(r"\]\((?!https?:|#|mailto:)([^)\s]+)\)")


def ignored(files, folder):
    """Files that git would leave out anyway."""
    if not files: return set()
    r = subprocess.run(["git", "check-ignore", "--stdin"], cwd=folder, input="\n".join(map(str, files)), capture_output=True, text=True)
    return {Path(x) for x in r.stdout.splitlines()}


def check(folder):
    folder = Path(folder).resolve(); out = []; add = lambda level, text: out.append((level, text))
    if not folder.is_dir(): return [("FAIL", f"{folder.name}: no such folder")]
    files = sorted(p for p in folder.rglob("*") if p.is_file() and ".git" not in p.relative_to(folder).parts)
    skip = ignored(files, folder); files = [p for p in files if p not in skip]; rel = lambda p: p.relative_to(folder).as_posix()

    readme = folder / "README.md"
    add("PASS", "README.md found") if readme.is_file() else add("FAIL", "README.md is missing")

    broken = [f"{rel(p)} -> {t}" for p in files if p.suffix == ".md" and ".claude" not in p.relative_to(folder).parts
              for t in LINK.findall(p.read_text(errors="replace")) if not (p.parent / t.split("#")[0]).exists()]
    for b in broken: add("FAIL", "broken link: " + b)
    if not broken: add("PASS", "all links between files work")

    found = 0
    for p in files:
        if p.name.startswith(".env"): add("FAIL", f"{rel(p)}: settings file that may hold secrets"); found += 1
        if PERSONAL_NAME.search(p.name) and ".claude" not in p.relative_to(folder).parts: add("WARN", f"{rel(p)}: looks like a CV, job description or interview report"); found += 1
        if p.suffix not in TEXT: continue
        lines = p.read_text(errors="replace").splitlines()
        for what, pattern in PRIVATE.items():
            hits = [n for n, line in enumerate(lines, 1) if pattern.search(line)]
            if hits: add("FAIL", f"{rel(p)}:{hits[0]}: {what}" + (f", and on {len(hits) - 1} more line(s)" if hits[1:] else "")); found += 1  # the value itself is never printed
    if not found: add("PASS", f"no private details found in {len(files)} files")

    junk = [rel(p) for p in files if JUNK & set(p.parts)]; big = [rel(p) for p in files if p.stat().st_size > 10e6]
    for x in junk: add("WARN", f"{x}: system or cache file")
    for x in big: add("WARN", f"{x}: larger than 10 MB")
    if not junk + big: add("PASS", "no cache files or very large files")

    for s in sorted(folder.glob(".claude/skills/*/SKILL.md")):
        head = re.match(r"---\n(.*?)\n---", s.read_text(), re.S); fields = dict(re.findall(r"^([\w-]+):\s*(.+)$", head.group(1), re.M)) if head else {}
        ok = fields.get("name") == s.parent.name and fields.get("description")
        add("PASS" if ok else "FAIL", f"skill {s.parent.name}: " + ("name and description are fine" if ok else "name does not match its folder, or the description is missing"))

    index = folder.parent / "README.md"
    if re.match(r"W\d+_\d{4}-\d\d-\d\d$", folder.name) and index.is_file():
        listed = folder.name in index.read_text(); add("PASS" if listed else "WARN", "the main README " + ("lists" if listed else "does not list") + f" {folder.name}")
    copy = folder.parent.parent / "Daily Deliverables" / folder.name
    if copy.is_dir() and copy != folder:
        bad = [rel(p) for p in files if not (copy / rel(p)).is_file() or not filecmp.cmp(p, copy / rel(p), shallow=False)]
        add("WARN" if bad else "PASS", "Daily Deliverables copy " + (f"is missing or older for {len(bad)} file(s), first: {bad[0]}" if bad else "is the same"))
    return out


if __name__ == "__main__":
    target = " ".join(sys.argv[1:]).strip() or "."
    result = check(target); print(f"Folder: {Path(target).resolve().name}")
    for level, text in result: print(f"{level}  {text}")
    n = {k: sum(l == k for l, _ in result) for k in ("PASS", "WARN", "FAIL")}; print(f"Total: {n['PASS']} passed, {n['WARN']} warnings, {n['FAIL']} failed")
