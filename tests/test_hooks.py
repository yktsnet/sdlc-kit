"""Run the distributed hooks against throwaway repositories."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

UNITS = Path(__file__).resolve().parent.parent / "units"
NO_PUSH = UNITS / "guards/.claude/hooks/no-push-to-main.sh"
NO_SECRET = UNITS / "secret-guard/.claude/hooks/no-secret-commit.sh"
BRANCH_CHECK = UNITS / "branch-pr/.claude/hooks/branch-check.sh"

# Keep the developer's own git settings (signing, hooks, default branch) out of the tests
ENV = {
    **os.environ,
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_SYSTEM": os.devnull,
    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com",
}


def git(where, *args):
    return subprocess.run(["git", "-C", str(where), *args], env=ENV, check=True, capture_output=True, text=True).stdout


def commit(where, name, text="x\n"):
    (Path(where) / name).write_text(text)
    git(where, "add", name)
    git(where, "commit", "-qm", name)


class HookTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.main = self.root / "main"
        self.main.mkdir()
        git(self.main, "init", "-q", "-b", "main")
        commit(self.main, "a.txt")
        self.work = self.root / "work"
        git(self.main, "worktree", "add", "-q", str(self.work), "-b", "task/x")

    def denied(self, hook, command, cwd):
        # The hook process itself runs elsewhere, so only the cwd in the input can give the right branch
        done = subprocess.run([str(hook)], input=json.dumps({"tool_input": {"command": command}, "cwd": str(cwd)}),
                              env=ENV, cwd=self.root, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        if not done.stdout.strip():
            return False
        return json.loads(done.stdout)["hookSpecificOutput"]["permissionDecision"] == "deny"


class NoPushToMain(HookTest):
    def test_blocks_publishing(self):
        for command, cwd in [
            ("git push origin main", self.work),
            ("git push origin HEAD:main", self.work),
            ("git push origin HEAD:refs/heads/main", self.work),
            ("git push origin --delete main", self.work),
            ("git push", self.main),
            ("git push -u origin HEAD", self.main),
            ("git add . && git push", self.main),
            ("X=1 git push", self.main),
            (f"git -C {self.main} push", self.work),
            (f"cd {self.main} && git push", self.work),
            ("echo '# x' && git push origin main", self.work),
            ("# the user's note\ngit push origin main", self.work),
            ("git push --all origin", self.work),
            ("git push --force origin task/x", self.work),
            ("git push -uf origin task/x", self.work),
            ("git push --force-with-lease", self.work),
            ("git push origin +task/x", self.work),
            ("gh pr merge 3 --squash", self.work),
            ("gh -R o/r pr merge 3", self.work),
            ("true\ngh pr merge 3", self.work),
            ('git push origin "main', self.work),
            ('cd "$UNSET_DIR/none" && git push', self.work),
        ]:
            with self.subTest(command):
                self.assertTrue(self.denied(NO_PUSH, command, cwd))

    def test_passes_the_rest(self):
        for command, cwd in [
            ("git push", self.work),
            ("git push -u origin HEAD", self.work),
            ("git push -u origin task/x", self.main),
            ("git push -u origin task/x && gh pr create --base main", self.work),
            ("git push -u origin fix/main-menu", self.work),
            (f"cd {self.work} && git push", self.main),
            ("git commit -F - <<'EOF'\ngit push origin main isn't allowed\nEOF", self.work),
            ('git commit -m "stop git push origin main; gh pr merge"', self.work),
            ("git stash push -m main", self.main),
            ("gh pr view 3 --json mergeable", self.work),
            ("git fetch origin main", self.main),
            ("# push the user's branch\ngit push -u origin task/x", self.work),
            ("git push -u origin task/x  # don't merge", self.work),
        ]:
            with self.subTest(command):
                self.assertFalse(self.denied(NO_PUSH, command, cwd))

    def test_blocks_unreadable_input(self):
        done = subprocess.run([str(NO_PUSH)], input="not json", env=ENV, capture_output=True, text=True)
        self.assertEqual(done.returncode, 2)


class NoSecretCommit(HookTest):
    # Assembled here so that this file does not trip secret scanners
    KEY = "AKIA" + "ABCDEFGHIJKLMNOP"

    def test_blocks_a_staged_key(self):
        (self.work / "conf.txt").write_text(self.KEY + "\n")
        git(self.work, "add", "conf.txt")
        self.assertTrue(self.denied(NO_SECRET, "git commit -m x", self.work))

    def test_blocks_an_env_file_added_by_the_same_command(self):
        (self.work / ".env").write_text("A=1\n")
        self.assertTrue(self.denied(NO_SECRET, "git add . && git commit -m x", self.work))

    def test_follows_cd(self):
        (self.work / ".env").write_text("A=1\n")
        for command in (f"cd {self.work} && git add . && git commit -m x", f"cd '{self.work}'; git add . && git commit -m x",
                        "cd work && git add . && git commit -m x"):
            with self.subTest(command):
                self.assertTrue(self.denied(NO_SECRET, command, self.root))
        self.assertTrue(self.denied(NO_SECRET, "cd $UNKNOWN/dir && git add . && git commit -m x", self.work))
        self.assertFalse(self.denied(NO_SECRET, f"cd {self.main} && git add . && git commit -m x", self.work))

    def test_passes_clean_changes(self):
        (self.work / ".env.example").write_text("API_KEY=\n")
        self.assertFalse(self.denied(NO_SECRET, "git add . && git commit -m x", self.work))


class BranchCheck(HookTest):
    def setUp(self):
        super().setUp()
        git(self.main, "worktree", "remove", str(self.work))
        git(self.main, "branch", "-D", "task/x")
        origin = self.root / "origin.git"
        subprocess.run(["git", "init", "-q", "--bare", str(origin)], env=ENV, check=True)
        git(self.main, "remote", "add", "origin", str(origin))
        git(self.main, "push", "-q", "origin", "main")

    def squash_merge(self, branch):
        """Put the branch into main as one new commit and return the head the PR had."""
        git(self.main, "switch", "-qc", branch, "main")
        commit(self.main, branch.replace("/", "-"))
        head = git(self.main, "rev-parse", "HEAD").strip()
        git(self.main, "switch", "-q", "main")
        git(self.main, "merge", "-q", "--squash", branch)
        git(self.main, "commit", "-qm", f"{branch} (#1)")
        git(self.main, "push", "-q", "origin", "main")
        return head

    def run_hook(self, merged=""):
        bin_dir = self.root / "bin"
        bin_dir.mkdir(exist_ok=True)
        gh = bin_dir / "gh"
        gh.write_text(f'#!/bin/sh\ncase "$*" in *"--state merged"*) echo "{merged}" ;; esac\n')
        gh.chmod(0o755)
        env = {**ENV, "CLAUDE_PROJECT_DIR": str(self.main), "PATH": f"{bin_dir}:{ENV['PATH']}"}
        return subprocess.run([str(BRANCH_CHECK)], env=env, check=True, capture_output=True, text=True).stdout

    def branches(self):
        return git(self.main, "branch", "--format=%(refname:short)").split()

    def test_deletes_a_squash_merged_branch(self):
        head = self.squash_merge("task/a")
        self.assertIn("task/a", self.run_hook(f"task/a {head}"))
        self.assertEqual(self.branches(), ["main"])

    def test_keeps_commits_added_after_the_merge(self):
        head = self.squash_merge("task/a")
        git(self.main, "switch", "-q", "task/a")
        commit(self.main, "later")
        git(self.main, "switch", "-q", "main")
        self.run_hook(f"task/a {head}")
        self.assertIn("task/a", self.branches())

    def test_keeps_an_unmerged_branch(self):
        git(self.main, "switch", "-qc", "task/b")
        commit(self.main, "b.txt")
        git(self.main, "switch", "-q", "main")
        self.run_hook()
        self.assertIn("task/b", self.branches())

    def test_deletes_an_ordinarily_merged_branch(self):
        git(self.main, "branch", "task/c")
        self.run_hook()
        self.assertEqual(self.branches(), ["main"])

    def test_reports_being_on_a_squash_merged_branch(self):
        head = self.squash_merge("task/a")
        git(self.main, "switch", "-q", "task/a")
        self.assertIn("task/a is already merged", self.run_hook(f"task/a {head}"))


class Settings(unittest.TestCase):
    def test_snippets_point_at_executable_hooks(self):
        for snippet in UNITS.glob("*/.claude/settings.*.snippet.json"):
            for groups in json.loads(snippet.read_text()).get("hooks", {}).values():
                for hook in (h for g in groups for h in g["hooks"]):
                    path = snippet.parents[1] / hook["command"].replace("$CLAUDE_PROJECT_DIR/", "")
                    with self.subTest(str(path)):
                        self.assertTrue(os.access(path, os.X_OK))


if __name__ == "__main__":
    unittest.main()
