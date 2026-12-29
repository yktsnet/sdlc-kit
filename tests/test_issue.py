"""Run the distributed issue.py against a throwaway repository and a fake gh."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "units/flow-team/.claude/scripts/issue.py"
GUARANTEES = SCRIPT.parents[3] / "phase-guarantee/.claude/scripts/guarantees.py"
FAKE_GH = """#!/usr/bin/env python3
import os, sys
root = os.environ["FAKE_GH"]
if sys.argv[1:3] == ["issue", "view"]:
    print(open(f"{root}/{sys.argv[3]}.json").read())
elif sys.argv[1:3] == ["pr", "create"]:
    open(f"{root}/created", "w").write(sys.stdin.read())
    print("https://example.com/pr/1")
"""
BODY = "\n".join([
    "slug: fix-loader",
    "対象: `app.py`, docs/使い方.md（新規、手順）",
    "目的: x",
    "対象外: other.py",
    "待ち: #3",
])
PR_BODY = "Closes #5\n\n## 変更内容\nx\n\n## 保証\nなし（理由）\n\n## 静的確認結果\nok\n\n## 確認者の判定\n合\n\n## レビューの指摘\nなし\n\n## 待ちと手戻り\nなし\n"


class IssueTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.repo, self.gh = self.root / "repo", self.root / "gh"
        self.repo.mkdir()
        self.gh.mkdir()
        (self.gh / "gh").write_text(FAKE_GH)
        (self.gh / "gh").chmod(0o755)
        self.env = {
            **os.environ, "PATH": f"{self.gh}:{os.environ['PATH']}", "FAKE_GH": str(self.gh),
            "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull,
            "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
            "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com",
        }
        subprocess.run(["git", "init", "-q", "--bare", str(self.root / "origin.git")], env=self.env, check=True)
        self.git("init", "-q", "-b", "main")
        self.git("remote", "add", "origin", str(self.root / "origin.git"))
        self.commit("app.py", "1\n")
        self.git("push", "-q", "origin", "main")
        self.git("switch", "-qc", "issue/5-fix-loader")
        self.issue(5, BODY)
        self.issue(3, "", state="CLOSED")

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.repo), *args], env=self.env, check=True, capture_output=True, text=True).stdout

    def commit(self, name, text):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        self.git("add", ".")
        self.git("commit", "-qm", name)

    def issue(self, number, body, state="OPEN", labels=()):
        (self.gh / f"{number}.json").write_text(json.dumps(
            {"title": "Fix it", "body": body, "state": state, "labels": [{"name": n} for n in labels]}))

    def run_script(self, *args, stdin="", script=SCRIPT):
        done = subprocess.run([sys.executable, str(script), *args], cwd=self.repo, env=self.env, input=stdin,
                              capture_output=True, text=True)
        return done.returncode, done.stdout + done.stderr

    def finish_work(self):
        self.commit("app.py", "2\n")
        self.commit("docs/使い方.md", "x\n")

    def test_start(self):
        self.assertEqual(self.run_script("start", "5"), (0, ""))
        self.issue(5, BODY, labels=["draft"])
        self.issue(3, "")
        (self.repo / "stray").write_text("x")
        self.git("switch", "-qc", "other")
        code, out = self.run_script("start", "5")
        self.assertEqual(code, 1)
        for line in ("still a draft", "waits for #3", "uncommitted", "not issue/5-"):
            self.assertIn(line, out)

    def test_start_ignores_numbers_in_the_reason_for_waiting_on_nothing(self):
        self.issue(3, "")
        self.issue(5, BODY.replace("待ち: #3", "待ち: なし（#3 は別の関数）"))
        self.assertEqual(self.run_script("start", "5"), (0, ""))

    def test_scope(self):
        self.finish_work()
        self.assertEqual(self.run_script("scope", "5"), (0, ""))
        (self.repo / "other.py").write_text("x")
        self.assertIn("changed but not listed: other.py", self.run_script("scope", "5")[1])

    def test_scope_reads_a_bullet_list(self):
        self.issue(5, "対象:\n- `app.py`\n- docs/使い方.md (新規)\n目的: x")
        self.finish_work()
        self.assertEqual(self.run_script("scope", "5"), (0, ""))

    def test_scope_keeps_parentheses_in_a_path(self):
        self.issue(5, "対象: `app/(auth)/page.tsx` (新規、画面), app.py(直す)")
        self.commit("app.py", "2\n")
        self.commit("app/(auth)/page.tsx", "x\n")
        self.assertEqual(self.run_script("scope", "5"), (0, ""))

    def test_scope_reports_what_is_missing(self):
        self.commit("app.py", "2\n")
        self.assertEqual(self.run_script("scope", "5"), (1, "- listed but not changed: docs/使い方.md\n"))

    def test_pr_opens_when_everything_holds(self):
        self.finish_work()
        code, out = self.run_script("pr", "5", stdin=PR_BODY)
        self.assertEqual((code, out), (0, "https://example.com/pr/1\n"))
        self.assertEqual((self.gh / "created").read_text(), PR_BODY)
        self.assertIn("issue/5-fix-loader", self.git("ls-remote", "origin"))

    def test_pr_refuses_and_pushes_nothing(self):
        self.finish_work()
        self.git("switch", "-q", "main")
        self.commit("moved.py", "x\n")
        self.git("push", "-q", "origin", "main")
        self.git("switch", "-q", "issue/5-fix-loader")
        code, out = self.run_script("pr", "5", stdin="## 変更内容\nx\n## 保証\n\n## 静的確認結果\nok\n")
        self.assertEqual(code, 1)
        for line in ("main has moved", "Closes #5", "empty: ## 保証", "no section: ## 待ちと手戻り"):
            self.assertIn(line, out)
        self.assertFalse((self.gh / "created").exists())
        self.assertNotIn("issue/5", self.git("ls-remote", "origin"))

    def test_pr_refuses_a_guarantee_changed_without_approval(self):
        scripts = self.root / "scripts"
        scripts.mkdir()
        script = Path(shutil.copy(SCRIPT, scripts))
        shutil.copy(GUARANTEES, scripts)
        marked = "# Guarantee: Totals include tax.\ndef test_total():\n    assert total(100) == {}\n"
        self.git("switch", "-q", "main")
        self.commit("test_app.py", marked.format(110))
        self.git("push", "-q", "origin", "main")
        self.git("switch", "-q", "issue/5-fix-loader")
        self.git("merge", "-q", "main")
        self.commit("test_app.py", marked.format(100))
        body = "対象: test_app.py\n待ち: なし\n"
        change = "- 変える保証:\n  - `Totals include tax.` → `Totals include tax.`\n"
        self.issue(5, body)
        for text in (PR_BODY, PR_BODY + change):
            code, out = self.run_script("pr", "5", stdin=text, script=script)
            self.assertEqual(code, 1)
            self.assertIn("changed without approval", out)
            self.assertIn("Totals include tax.", out)
        self.assertFalse((self.gh / "created").exists())
        self.issue(5, body + change)
        self.assertEqual(self.run_script("pr", "5", stdin=PR_BODY, script=script)[0], 0)

    def test_both_flows_distribute_the_same_reviewer(self):
        team = SCRIPT.parents[1] / "agents/code-reviewer.md"
        solo = SCRIPT.parents[3] / "flow-solo/.claude/agents/code-reviewer.md"
        self.assertEqual(team.read_text(), solo.read_text())


if __name__ == "__main__":
    unittest.main()
