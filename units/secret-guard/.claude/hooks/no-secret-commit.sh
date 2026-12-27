#!/usr/bin/env bash
# PreToolUse hook (Bash): stop Claude from committing or pushing secrets.
# What it looks for, and why it needs only git and python3: docs/ops/secret-guard.md.
set -u

input=$(cat)

if ! command -v python3 >/dev/null 2>&1; then
  # Letting things through unjudged would defeat the guard, so block only commit and push
  case "$input" in
    *"git commit"*|*"git push"*|*"git -C"*)
      printf '%s\n' '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"no-secret-commit.sh: python3 is required. commit and push are blocked until it is installed."}}'
      ;;
  esac
  exit 0
fi

deny() {
  python3 -c 'import json, sys; print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": sys.argv[1]}}, ensure_ascii=False))' "$1"
  exit 0
}

verdict=$(printf '%s' "$input" | python3 -c '
import json, os, re, subprocess, sys
d = json.load(sys.stdin)
cmd = d.get("tool_input", {}).get("command", "")
cwd = d.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or "."

# Drop heredoc bodies: they are data, not commands. Writing git push in a commit message must not trigger this
lines, delim, strip = [], None, False
for line in cmd.split("\n"):
    if delim is not None:
        if (line.lstrip("\t") if strip else line) == delim:
            delim = None
        continue
    lines.append(line)
    for m in re.finditer(r"(?<!<)<<(-?)[ \t]*[\"\x27]?([A-Za-z_][A-Za-z0-9_]*)[\"\x27]?", line):
        strip, delim = m.group(1) == "-", m.group(2)

head = r"^[({\s]*(\w+=\S*\s+)*git(\s+-C\s+(\S+))?\s+"
commit, push, add = (re.compile(head + v + r"(\s|$)") for v in ("commit", "push", "add"))
segs = re.split(r"&&|\|\||[;|\n]", "\n".join(lines))
targets = []
def resolve(base, path):
    return os.path.join(base, os.path.expandvars(os.path.expanduser(path.strip("\"\x27"))))

where = cwd
for s in segs:
    m = re.match(r"^[({\s]*cd\s+(\"[^\"]+\"|\x27[^\x27]+\x27|[^\s)]+)", s)
    # If a directory cannot be resolved here, keep the previous one so that something is still scanned
    if m and os.path.isdir(resolve(where, m.group(1))):
        where = resolve(where, m.group(1))
    for kind, rx in (("commit", commit), ("push", push)):
        m = rx.match(s)
        if m:
            targets.append((kind, resolve(where, m.group(3)) if m.group(3) else where))
if not targets:
    sys.exit(0)
# When one command runs git add and then commits, nothing is staged yet when the hook runs.
# In that case only, assume untracked files may be committed too
adds = any(add.match(s) for s in segs)

def git(where, *args):
    r = subprocess.run(["git", "-C", where, *args], capture_output=True)
    return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else None

# Allow files such as .env.example: they are committed to show key names without values
bad_name = re.compile(r"(^|/)(\.env(\.(?!example$|sample$|template$)[^/]+)?|id_(rsa|dsa|ecdsa|ed25519)|[^/]+\.(pem|key|p12|pfx|jks|keystore))$")
rules = [
    ("Private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("AWS access key", re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{22,})")),
    ("Slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}")),
    ("API key (sk-)", re.compile(r"\bsk-(ant-|proj-)?[A-Za-z0-9_-]{32,}")),
    ("Stripe key", re.compile(r"\b[sr]k_live_[0-9A-Za-z]{24,}")),
    # Catch only assignments with a literal value. ${...}, <...>, and environment reads are not values
    ("Hardcoded password or token", re.compile(r"(?i)(password|passwd|secret|api[_-]?key|access[_-]?key|auth[_-]?token)[\"\x27]?\s*[:=]\s*[\"\x27][^\"\x27\s$<{]{8,}[\"\x27]")),
]

found = []
def scan_text(path, lineno, text):
    if "gitleaks:allow" in text:
        return
    for name, rx in rules:
        if rx.search(text):
            found.append(f"{path}:{lineno} {name}")

def scan_patch(patch):
    path, n = None, 0
    for line in patch.split("\n"):
        if line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else None
        elif line.startswith("@@"):
            m = re.search(r"\+(\d+)", line)
            n = int(m.group(1)) if m else 0
        elif path and line.startswith("+"):
            scan_text(path, n, line[1:])
            n += 1
        elif path and not line.startswith("-"):
            n += 1

for kind, where in dict.fromkeys(targets):
    if git(where, "rev-parse", "--git-dir") is None:
        continue
    names = []
    if kind == "commit":
        has_head = git(where, "rev-parse", "--verify", "-q", "HEAD") is not None
        if has_head:
            scan_patch(git(where, "diff", "--no-color", "--no-ext-diff", "HEAD") or "")
            names += (git(where, "diff", "--name-only", "--diff-filter=AMR", "HEAD") or "").split("\n")
        else:
            scan_patch(git(where, "diff", "--no-color", "--no-ext-diff", "--cached") or "")
            names += (git(where, "diff", "--name-only", "--cached") or "").split("\n")
        if adds:
            root = git(where, "rev-parse", "--show-toplevel").strip()
            for f in (git(where, "ls-files", "--others", "--exclude-standard", "--full-name") or "").split("\n"):
                if not f:
                    continue
                names.append(f)
                p = os.path.join(root, f)
                try:
                    if os.path.getsize(p) > 1_000_000:
                        continue
                    data = open(p, "rb").read()
                except OSError:
                    continue
                if b"\0" in data:
                    continue
                for i, t in enumerate(data.decode("utf-8", "replace").split("\n"), 1):
                    scan_text(f, i, t)
    else:
        # The arguments naming the pushed branch take many forms, so scan every commit not yet on a remote
        scan_patch(git(where, "log", "-p", "--no-color", "--no-ext-diff", "--format=", "--branches", "--not", "--remotes") or "")
        names += (git(where, "log", "--name-only", "--diff-filter=AMR", "--format=", "--branches", "--not", "--remotes") or "").split("\n")
    for f in dict.fromkeys(names):
        if f and bad_name.search(f):
            found.append(f"{f} has a file name used for secrets")

if found:
    print("D")
    for f in list(dict.fromkeys(found))[:20]:
        print(f"  {f}")
' 2>/dev/null)
status=$?

# Block when the input cannot be read. Letting it through unjudged would defeat the guard.
if [ $status -ne 0 ]; then
  case "$input" in
    *"git commit"*|*"git push"*|*"git -C"*) deny "The hook could not parse the input. Blocked because it cannot tell whether secrets are included." ;;
    *) exit 0 ;;
  esac
fi
[ -z "$verdict" ] && exit 0

deny "The changes to be committed or pushed contain what looks like a secret. Values are not shown.
${verdict#D
}
If it is a secret, add the file to .gitignore or move the value to an environment variable. If the value was already used, revoke it and create a new one.
If it is a false positive, add gitleaks:allow to that line, or let a person decide and commit it (docs/ops/secret-guard.md)."
