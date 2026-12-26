#!/usr/bin/env bash
# SessionStart hook: check the state of branches.
# Delete local branches merged into main; report leftover branches and missing new ones.
# Delete local only. Deleting remotes would affect other people's working copies, so just report.
set -u

cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0
git rev-parse --git-dir >/dev/null 2>&1 || exit 0

# Do not fail without network. A stale origin/main only means the cleanup is skipped.
timeout 15 git fetch --prune --quiet origin >/dev/null 2>&1

current=$(git branch --show-current)
today=$(date +%Y-%m-%d)
lines=()

if git rev-parse --verify --quiet origin/main >/dev/null; then
  deleted=()
  while read -r b; do
    [ -n "$b" ] || continue
    [ "$b" = "main" ] && continue
    [ "$b" = "$current" ] && continue
    if git branch -d "$b" >/dev/null 2>&1; then
      deleted+=("$b")
    fi
  done < <(git branch --merged origin/main --format='%(refname:short)')
  [ ${#deleted[@]} -gt 0 ] && lines+=("Deleted merged local branches: ${deleted[*]}")

  # A branch just created today is identical to main, so do not treat it as a leftover.
  case "$current" in day/"$today"*) fresh=1 ;; *) fresh=0 ;; esac
  if [ "$current" != "main" ] && [ "$fresh" = 0 ] \
    && git merge-base --is-ancestor "$current" origin/main 2>/dev/null; then
    lines+=("The current branch $current is already merged into main. Before the next task, go back to main and create a new branch if needed.")
  fi

  # Only what delete-merged-branch.yml missed remains (e.g. PRs closed without merging).
  if command -v gh >/dev/null 2>&1; then
    stale=()
    while read -r ref; do
      b=${ref#refs/remotes/origin/}
      case "$b" in main|HEAD|dependabot/*) continue ;; esac
      git merge-base --is-ancestor "$ref" origin/main 2>/dev/null || continue
      stale+=("$b")
    done < <(git for-each-ref --format='%(refname)' refs/remotes/origin)
    if [ ${#stale[@]} -gt 0 ]; then
      open_prs=$(timeout 15 gh pr list --state open --json headRefName --jq '.[].headRefName' 2>/dev/null)
      orphan=()
      for b in "${stale[@]}"; do
        printf '%s\n' "$open_prs" | grep -qxF "$b" || orphan+=("$b")
      done
      [ ${#orphan[@]} -gt 0 ] && lines+=("Remote branches already in main still remain: ${orphan[*]} (delete with git push origin --delete; confirm with the user first)")
    fi
  fi
fi

case "$current" in
  day/"$today"*) ;;
  day/*)
    lines+=("The current branch $current is not the branch for today ($today). A day branch does not carry over to another day. For today, create day/$today from main.")
    ;;
  main)
    lines+=("You are on main. For a change with defined completion criteria, create a working branch; for doc upkeep or small fixes of the day, create day/$today.")
    ;;
esac

[ ${#lines[@]} -eq 0 ] && exit 0
printf 'Branch check:\n'
printf -- '- %s\n' "${lines[@]}"
