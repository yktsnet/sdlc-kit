#!/usr/bin/env bash
# PreToolUse hook (Bash): block the paths by which an implementer publishes their own changes.
#   - push to main / master
#   - merging a PR (gh pr merge)
#   - force push to a protected branch
# Each denial also returns the correct path (hand off to review; the user merges).
set -u

input=$(cat)

json_get() {
  if command -v jq >/dev/null 2>&1; then
    printf '%s' "$input" | jq -r "$1 // \"\""
  elif command -v python3 >/dev/null 2>&1; then
    printf '%s' "$input" | python3 -c '
import json,sys
d=json.load(sys.stdin)
for k in sys.argv[1].split("."):
    if not k: continue
    d = d.get(k, "") if isinstance(d, dict) else ""
print(d if isinstance(d, str) else "")
' "${1#.}"
  else
    # Without jq or python3 nothing can be judged. Stop instead of letting it through.
    printf 'NO_PARSER'
  fi
}

cmd=$(json_get '.tool_input.command')

if [ "$cmd" = "NO_PARSER" ]; then
  echo "no-push-to-main.sh: jq or python3 is required. Push commands are blocked until one is installed." >&2
  exit 2
fi

[ -n "$cmd" ] || exit 0

deny() {
  cat <<EOF
{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"$1"}}
EOF
  exit 0
}

# git push that names main / master, or a push while the current branch is main
if printf '%s' "$cmd" | grep -Eq '(^|[;&|]|&&)[[:space:]]*(sudo[[:space:]]+)?git[[:space:]]+([^;&|]*[[:space:]])?push'; then
  if printf '%s' "$cmd" | grep -Eq '(^|[[:space:]:])(main|master)([[:space:]]|$)'; then
    deny "Do not push directly to main / master. Put changes on a working branch; the user merges them through a PR. If you already worked on main, create a working branch and redo it from there."
  fi
  if printf '%s' "$cmd" | grep -Eq '(--force([^-]|$)|-f([[:space:]]|$)|--force-with-lease)'; then
    deny "Do not force push. To rewrite history, ask the user and give the reason."
  fi
  current=$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo "")
  case "$current" in
    main|master)
      deny "The current branch is ${current}. Do not push from main / master. Create a working branch; the user merges through a PR."
      ;;
  esac
fi

# Only the user merges PRs
if printf '%s' "$cmd" | grep -Eq '(^|[;&|]|&&)[[:space:]]*gh[[:space:]]+pr[[:space:]]+merge'; then
  deny "The user merges PRs. The implementer must stop after handing off to review (handoff steps: docs/ops/workflow.md)."
fi

exit 0
