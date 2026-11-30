#!/usr/bin/env bash
# Wait for a PR's checks, then until it merges or closes.
#
# Usage: gh-pr-wait <pr-number> <owner>/<repo>
# Exit:  0 merged or closed; 2 still open after 10 min; 3 conflicts with its base;
#        4 bad arguments; otherwise `gh pr checks`' non-zero exit (a check failed).
#
# A script, not inline shell in a skill: a worktree-isolated session refuses loops and
# $(…) around gh/git, but runs a script file.
set -u

if [ $# -ne 2 ]; then
  echo "usage: gh-pr-wait <pr-number> <owner>/<repo>" >&2
  exit 4
fi
n=$1 repo=$2
case $n in '' | *[!0-9]*) echo "gh-pr-wait: pr number must be a number" >&2; exit 4;; esac
case $repo in */*) ;; *) echo "gh-pr-wait: repo must be <owner>/<repo>" >&2; exit 4;; esac

# macOS has no `timeout`; a stalled call must not hold the wait open.
t() { perl -e 'alarm shift; exec @ARGV' 60 "$@"; }

sleep 20 # after a push, let the new run register so --watch doesn't report the old one
gh pr checks "$n" -R "$repo" --watch --interval 30 --fail-fast
rc=$?
echo "checks exit $rc"
[ "$rc" -ne 0 ] && exit "$rc" # a failure ends the wait now, not after the merge loop

# --watch never reports a conflict, so check mergeable here
for _ in $(seq 20); do
  j=$(t gh pr view "$n" -R "$repo" --json state,mergeable --jq '.state+" "+.mergeable') || {
    sleep 30
    continue
  }
  case "$j" in
    "OPEN CONFLICTING") echo "conflict"; exit 3 ;;
    OPEN*) ;;
    *) echo "state $j"; exit 0 ;;
  esac
  sleep 30
done
echo "still open after 10 min"
exit 2
