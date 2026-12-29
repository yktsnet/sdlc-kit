#!/usr/bin/env python3
"""Check the mechanical conditions of issue-work, so that no one has to check them by reading.

  issue.py start N    the issue is approved, nothing it waits for is open, and its branch is checked out and clean
  issue.py scope N    the changed files are exactly the ones the issue lists under 対象
  issue.py pr N       push the branch and open the PR, with the body on stdin

`pr` refuses unless main is merged in, everything is committed, the scope matches, the body is complete and,
where guarantees.py is installed, every existing guarantee the branch touched is accounted for.
Exit status: 0 the conditions hold, 1 they do not, 2 the command could not run.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

SECTIONS = ("変更内容", "保証", "静的確認結果", "確認者の判定", "レビューの指摘", "待ちと手戻り")
GUARANTEES = Path(__file__).with_name("guarantees.py")


def run(*args, stdin=None):
    try:
        done = subprocess.run(args, input=stdin, capture_output=True, text=True)
    except FileNotFoundError:
        done = subprocess.CompletedProcess(args, 127, "", "command not found")
    if done.returncode != 0:
        print(f"{' '.join(args[:3])} failed: {done.stderr.strip()}", file=sys.stderr)
        sys.exit(2)
    return done.stdout


def issue(number):
    return json.loads(run("gh", "issue", "view", str(number), "--json", "title,body,state,labels"))


def field(body, name):
    """The value of `name:` including the bullets or indented lines that follow it."""
    lines, taking = [], False
    for line in body.replace("\r", "").splitlines():
        if line.startswith(f"{name}:"):
            taking = True
            line = line.split(":", 1)[1]
        elif taking and not re.match(r"\s+\S|\s*[-*] ", line):
            break
        if taking:
            lines.append(line)
    return "\n".join(lines)


def declared_files(body):
    # Drop the notes such as （新規） but keep parentheses inside a path, as in app/(auth)/page.tsx
    text = re.sub(r"（[^）]*）|\s\([^)]*\)", "", field(body, "対象"))
    parts = (re.sub(r"^\s*[-*] ", "", p) for p in re.split(r"[,、\n]", text))
    parts = (re.sub(r"\([^()/]*\)$", "", p.strip()).strip(" \t`") for p in parts)
    return {p for p in parts if p}


def changed_files():
    base = run("git", "merge-base", "origin/main", "HEAD").strip()
    # core.quotePath would escape Japanese file names
    listed = run("git", "-c", "core.quotePath=false", "diff", "--no-renames", "--name-only", base)
    new = run("git", "-c", "core.quotePath=false", "ls-files", "--full-name", "--others", "--exclude-standard", ":/")
    return set(listed.splitlines()) | set(new.splitlines())


def scope_problems(body):
    declared, changed = declared_files(body), changed_files()
    if not declared:
        return ["the issue lists no files under 対象"]
    return [f"listed but not changed: {p}" for p in sorted(declared - changed)] + \
           [f"changed but not listed: {p}" for p in sorted(changed - declared)]


def branch_problems(number):
    branch = run("git", "branch", "--show-current").strip()
    problems = [] if branch.startswith(f"issue/{number}-") else [f"the branch is {branch or 'detached'}, not issue/{number}-<slug>"]
    if run("git", "status", "--porcelain").strip():
        problems.append("the working tree has uncommitted changes")
    return problems


def start(args):
    data = issue(args.number)
    problems = branch_problems(args.number)
    if data["state"] != "OPEN":
        problems.append(f"the issue is {data['state'].lower()}")
    if any(label["name"] == "draft" for label in data["labels"]):
        problems.append("the issue is still a draft: the user has not approved it")
    waits = field(data["body"], "待ち")
    # "なし（#1 は別の関数）" explains why there is nothing to wait for
    numbers = [] if waits.strip().startswith("なし") else re.findall(r"#?(\d+)", waits)
    for waiting in sorted(set(numbers), key=int):
        if issue(waiting)["state"] == "OPEN":
            problems.append(f"it waits for #{waiting}, which is still open")
    return problems


def scope(args):
    return scope_problems(issue(args.number)["body"])


def guarantee_problems(issue_body, pr_text):
    if not GUARANTEES.is_file():
        return []
    # Only the issue can approve a change; the PR can only say what was touched without changing
    said = issue_body + "\n" + re.sub(r"(変える|廃止(する)?)(?=保証)", "", pr_text)
    done = subprocess.run([sys.executable, str(GUARANTEES), "changed", "--approved"], input=said,
                          capture_output=True, text=True)
    if done.returncode > 1:
        print(done.stderr.strip(), file=sys.stderr)
        sys.exit(2)
    return [f"existing guarantees changed without approval:\n{done.stdout.strip()}"] if done.returncode else []


def pr(args):
    text = sys.stdin.read().replace("\r", "")
    run("git", "fetch", "--quiet", "origin")
    data = issue(args.number)
    problems = branch_problems(args.number)
    if run("git", "rev-list", "--count", "HEAD..origin/main").strip() != "0":
        problems.append("main has moved: merge origin/main and check again")
    problems += scope_problems(data["body"])
    problems += guarantee_problems(data["body"], text)
    first = next((line for line in text.splitlines() if line.strip()), "")
    if first.strip() != f"Closes #{args.number}":
        problems.append(f"the body must begin with: Closes #{args.number}")
    for name in SECTIONS:
        found = re.search(rf"^## {name}[ \t]*\n(.*?)(?=^## |\Z)", text + "\n", re.S | re.M)
        if not found:
            problems.append(f"the body has no section: ## {name}")
        elif not found[1].strip():
            problems.append(f"the section is empty: ## {name}")
    if problems:
        return problems
    branch = run("git", "branch", "--show-current").strip()
    run("git", "push", "--quiet", "-u", "origin", branch)
    print(run("gh", "pr", "create", "--base", "main", "--head", branch, "--title", args.title or data["title"],
              "--body-file", "-", stdin=text).strip())
    return []


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, action in (("start", start), ("scope", scope), ("pr", pr)):
        p = sub.add_parser(name)
        p.add_argument("number", type=int)
        if name == "pr":
            p.add_argument("--title", help="default: the issue title")
        p.set_defaults(action=action)
    args = parser.parse_args()
    problems = args.action(args)
    for problem in problems:
        print(f"- {problem}")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
