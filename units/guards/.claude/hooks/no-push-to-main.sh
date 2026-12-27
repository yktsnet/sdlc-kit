#!/usr/bin/env bash
# PreToolUse hook (Bash): block the paths by which an implementer publishes their own changes.
#   - push to main / master
#   - force push
#   - merging a PR (gh pr merge)
# Each denial also returns the correct path (hand off to review; the user merges).
# The command is split into words, so a commit message or a PR option that only mentions main is not a push to it.
set -u

if ! command -v python3 >/dev/null 2>&1; then
  # Without python3 nothing can be judged. Stop what looks like publishing instead of letting it through.
  input=$(cat)
  case "$input" in
    *push*|*merge*)
      echo "no-push-to-main.sh: python3 is required. Push and merge commands are blocked until it is installed." >&2
      exit 2
      ;;
  esac
  exit 0
fi

# The script comes in on fd 3 because stdin carries the hook input
python3 /dev/fd/3 3<<'PY'
import json
import os
import re
import shlex
import subprocess
import sys

PROTECTED = {"main", "master"}
PREFIXES = {"sudo", "env", "command", "time", "nohup", "exec", "if", "then", "else", "do", "while", "until", "!", "{"}
GIT_VALUE_OPTIONS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}
PUSH_VALUE_OPTIONS = {"-o", "--push-option", "--repo", "--receive-pack", "--exec"}

TO_MAIN = (
    "Do not push directly to main / master. Put changes on a working branch; the user merges them through a PR. "
    "If you already worked on main, create a working branch and redo it from there."
)
FORCE = "Do not force push. To rewrite history, ask the user and give the reason."
MERGE = (
    "The user merges PRs. The implementer must stop after handing off to review "
    "(handoff steps: docs/ops/workflow.md)."
)


def deny(reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}}))
    sys.exit(0)


def drop_heredocs(command):
    """Remove heredoc bodies: they are data, not commands."""
    kept, pending = [], []
    for line in command.split("\n"):
        if pending:
            dash, word = pending[0]
            if (line.lstrip("\t") if dash else line) == word:
                pending.pop(0)
            continue
        kept.append(line)
        pending = re.findall(r"(?<!<)<<(-?)\s*[\"']?(\w+)[\"']?", line)
    return "\n".join(kept)


def drop_comments(command):
    """Remove shell comments: an apostrophe in one would look like an unclosed quote."""
    quoted_or_comment = r"""'[^']*'|"(?:\\.|[^"\\])*"|\\.|(?:(?<=[\s;&|()])|^)#[^\n]*"""
    return re.sub(quoted_or_comment, lambda m: "" if m[0].startswith("#") else m[0], command, flags=re.S)


def split_commands(command):
    lexer = shlex.shlex(command.replace("\\\n", " "), posix=True, punctuation_chars=";&|()\n")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    words = []
    for token in lexer:
        if token and set(token) <= set(";&|()\n"):
            yield words
            words = []
        else:
            words.append(token)
    yield words


def positionals(words, value_options):
    found, skip = [], False
    for word in words:
        if skip:
            skip = False
        elif word in value_options:
            skip = True
        elif not word.startswith("-"):
            found.append(word)
    return found


def resolve(base, path):
    return os.path.join(base, os.path.expandvars(os.path.expanduser(path)))


def current_branch(where):
    try:
        done = subprocess.run(["git", "-C", where, "branch", "--show-current"], capture_output=True, text=True)
    except OSError:
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def check_push(args, where):
    if any(re.match(r"--force(-with-lease)?(=|$)|-[a-zA-Z]*f", a) for a in args):
        deny(FORCE)
    if any(a in ("--all", "--branches", "--mirror") for a in args):
        deny("This push includes main / master. Name the working branch to push instead.")
    refs = positionals(args, PUSH_VALUE_OPTIONS)[1:]
    if any(r.startswith("+") for r in refs):
        deny(FORCE)
    targets = [r.split(":")[-1] for r in refs]
    if any(re.sub(r"^refs/heads/", "", t) in PROTECTED for t in targets):
        deny(TO_MAIN)
    # Only these forms take the destination from the checked-out branch
    if refs and not any(t in ("", "HEAD", "@") or "$" in t for t in targets):
        return
    branch = current_branch(where)
    if branch is None:
        deny("The branch this push would send cannot be determined. Name it: git push -u origin <branch>.")
    if branch in PROTECTED:
        deny(f"The current branch is {branch}. Do not push from main / master. "
             "Create a working branch; the user merges through a PR.")


def main():
    data = json.load(sys.stdin)
    command = (data.get("tool_input") or {}).get("command") or ""
    where = data.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or "."
    text = drop_comments(drop_heredocs(command))
    try:
        commands = list(split_commands(text))
    except ValueError:
        if re.search(r"\bgit\b.*\bpush\b|\bgh\b.*\bmerge\b", text, re.S):
            deny("The hook could not parse the command. Run the push or merge as a separate, simple command.")
        return
    for words in commands:
        while words and (words[0] in PREFIXES or re.match(r"\w+=", words[0])):
            words = words[1:]
        if not words:
            continue
        name, args = os.path.basename(words[0]), words[1:]
        if name == "cd" and args:
            where = resolve(where, args[-1])
        elif name == "gh" and positionals(args, {"-R", "--repo"})[:2] == ["pr", "merge"]:
            deny(MERGE)
        elif name == "git":
            repo = where
            while args and args[0].startswith("-"):
                if args[0] == "-C" and len(args) > 1:
                    repo = resolve(repo, args[1])
                args = args[2 if args[0] in GIT_VALUE_OPTIONS else 1:]
            if args[:1] == ["push"]:
                check_push(args[1:], repo)


main()
PY
status=$?
if [ $status -ne 0 ]; then
  echo "no-push-to-main.sh: the hook input could not be read, so the command is blocked." >&2
  exit 2
fi
exit 0
