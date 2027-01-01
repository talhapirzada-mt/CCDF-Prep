"""Run: python3 .claude/scripts/test_check_lab.py"""
import sys, tempfile, unittest
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).parent))
from check_lab import check


class CheckLab(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.dir = Path(self.tmp.name) / "lab"; self.dir.mkdir()
        self.write("README.md", "# Lab\nSee [notes](notes.md) and [docs](https://code.claude.com/docs).\n"); self.write("notes.md", "Plain notes.\n")

    def write(self, name, text): p = self.dir / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text)
    def problems(self): return [t for level, t in check(self.dir) if level != "PASS"]

    def test_clean_folder_passes(self): self.assertEqual(self.problems(), [])
    def test_missing_readme(self): (self.dir / "README.md").unlink(); self.assertIn("README.md is missing", self.problems())
    def test_broken_link(self): (self.dir / "notes.md").unlink(); self.assertEqual(self.problems(), ["broken link: README.md -> notes.md"])
    def test_missing_folder(self): self.assertEqual(check(self.dir / "nope")[0][0], "FAIL")
    def test_cv_by_file_name(self): self.write("My_CV.pdf", "x"); self.assertEqual(len(self.problems()), 1)

    def test_private_details_are_found_but_not_repeated(self):
        key = "sk-" + "ant-" + "abcdefgh12345678"; mail = "someone" + "@" + "company.test"; home = "/" + "Users/someone/file.txt"
        self.write("code.py", f"K = '{key}'\nM = '{mail}'\nP = '{home}'\n"); text = " | ".join(self.problems())
        for line in ("code.py:1: key or token", "code.py:2: e-mail address", "code.py:3: home folder path"): self.assertIn(line, text)
        for value in (key, mail, home): self.assertNotIn(value, text)

    def test_sample_addresses_are_allowed(self): self.write("data.txt", "buyer" + "@" + "example.com\n"); self.assertEqual(self.problems(), [])

    def test_skill_name_must_match_folder(self):
        self.write(".claude/skills/good/SKILL.md", "---\nname: good\ndescription: Does it.\n---\n"); self.assertEqual(self.problems(), [])
        self.write(".claude/skills/bad/SKILL.md", "---\nname: other\ndescription: Does it.\n---\n"); self.assertEqual(len(self.problems()), 1)


if __name__ == "__main__": unittest.main(verbosity=2)
