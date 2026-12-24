#!/usr/bin/env bash
set -euo pipefail

# List what a PR itself changed since the commit that was last reviewed, from git alone,
# so it works on every forge. Prints nothing when that is nothing:
#
#   changed-since.sh [-p] <reviewed-oid> <head-oid> <base-branch> [<stack-target>]
#
# <base-branch> is the PR's base on origin; in a stack, also give <stack-target>, the
# branch its bottom layer targets. Fetch the PR's head first.
#
# Reviewed commit still in the PR: each commit since, as "<sha> <subject>" and its
# --numstat lines, or its patch with -p. What a merge brought in from either branch is
# left out, and a merge shows only its conflict resolution.
#
# History rewritten since (a rebase, an amend, a force-push): `git range-diff` of the PR
# then against now, without the commits that stayed the same, and a note on stderr.
# "!" is a changed commit with the change below it, "<" a dropped one, ">" a new one.
#
# Exits 3 when the two can't be compared, so the whole PR needs a review: the reviewed
# commit is gone from origin too, or rewritten history holds merges, which range-diff
# skips. Needs git 2.36 or newer.

if [[ "${1:-}" == -h || "${1:-}" == --help ]]; then
  sed -n '/^# [A-Z]/,/^$/{/^$/q;s/^# \{0,1\}//p;}' "$0"  # the comment above
  exit 0
fi

show=--numstat
if [[ "${1:-}" == -p ]]; then show=-p; shift; fi
[[ $# -eq 3 || $# -eq 4 ]] || { echo "error: expected [-p] <reviewed-oid> <head-oid> <base-branch> [<stack-target>]" >&2; exit 1; }
reviewed="$1" head="$2" base="origin/$3" target="origin/${4:-$3}"

git fetch --quiet origin
for ref in "$head" "$base" "$target"; do
  git rev-parse --quiet --verify "$ref^{commit}" >/dev/null || { echo "error: no commit '$ref' here; fetch it first" >&2; exit 1; }
done
# A force-push drops the reviewed commit from the branch, but the forge often still serves it by SHA.
if ! git cat-file -e "$reviewed^{commit}" 2>/dev/null && ! git fetch --quiet origin "$reviewed" 2>/dev/null; then
  echo "error: the reviewed commit $reviewed is gone; review the whole PR" >&2; exit 3
fi

if git merge-base --is-ancestor "$reviewed" "$head"; then
  git --no-pager log --no-color --no-ext-diff --remerge-diff "$show" --format='%H %s' "$reviewed..$head" --not "$base" "$target"
  exit 0
fi

if [[ -n "$(git rev-list --merges "$reviewed" "$head" --not "$target")" ]]; then
  echo "error: history was rewritten since the review and holds merges; review the whole PR" >&2; exit 3
fi
echo "note: history was rewritten since the review; comparing the PR then and now" >&2
# A heading is "<n>: <sha> <mark> <n>: <sha> <subject>", with "-" for a missing side; "=" is unchanged.
git --no-pager range-diff --no-color --no-ext-diff "$target..$reviewed" "$target..$head" \
  | awk '/^ *([0-9]+|-): +([0-9a-f]+|-+) +[=!<>] / { keep = ($3 != "=") } keep'
