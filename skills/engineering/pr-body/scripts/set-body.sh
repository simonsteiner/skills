#!/usr/bin/env bash
set -euo pipefail

# Replace an open PR's description with a file's text, and check that it landed:
#
#   set-body.sh <pr-number> <body-file> [--shrink]
#
# Refuses, before sending anything, an empty or blank file, a PR whose current body it
# can't read (no repo found, a login, the network), and a file under half the current
# body's length, which is what an edit built from a failed read looks like; pass --shrink
# when a much shorter body is meant. Sends the edit through REST, so GraphQL's rate limit
# doesn't apply, then reads the body back and fails unless it matches the file. Prints
# the PR's URL.
# Exit 1: refused, nothing sent. Exit 2: the body may have been sent but isn't confirmed
# (the send or the read-back failed, or it reads back different); check the PR before retrying.
# Set GH_REPO=[HOST/]owner/repo to target another repo, e.g. a fork with an upstream remote.
# Without GH_REPO, the checkout's repo and its host, GitHub Enterprise included.

if [[ "${1:-}" == -h || "${1:-}" == --help ]]; then
  sed -n '/^# [A-Z]/,/^$/{/^$/q;s/^# \{0,1\}//p;}' "$0"  # the comment above
  exit 0
fi

pr="${1:-}" file="${2:-}" shrink="${3:-}"
[[ "$pr" =~ ^[0-9]+$ ]] || { echo "error: expected a PR number, got '$pr'" >&2; exit 1; }
[[ -f "$file" ]] || { echo "error: no body file at '$file'" >&2; exit 1; }
[[ -z "$shrink" || "$shrink" == --shrink ]] || { echo "error: unknown option '$shrink'" >&2; exit 1; }
command -v jq >/dev/null || { echo "error: set-body.sh needs jq. Nothing sent" >&2; exit 1; }
new="$(<"$file")"
[[ -n "${new//[[:space:]]/}" ]] || { echo "error: $file is empty; nothing sent" >&2; exit 1; }

# gh api takes its host from GH_HOST, never from GH_REPO or the checkout, so pass the host on: a
# host-qualified GH_REPO's, else (no GH_REPO and no GH_HOST) the checkout's, or a GitHub Enterprise
# checkout would edit github.com. An explicit GH_HOST is preserved.
if [[ -n "${GH_REPO:-}" ]]; then
  if [[ "$GH_REPO" == */*/* ]]; then export GH_HOST="${GH_REPO%%/*}"; fi
elif [[ -z "${GH_HOST:-}" ]]; then
  repo_url="$(gh repo view --json url --jq .url)" \
    || { echo "error: no repo here; run from the checkout or set GH_REPO. Nothing sent" >&2; exit 1; }
  repo_url="${repo_url#*://}"
  export GH_HOST="${repo_url%%/*}"
fi

url="repos/{owner}/{repo}/pulls/$pr"
old="$(gh api "$url" --jq '.body // ""')" \
  || { echo "error: could not read PR $pr's current body; nothing sent" >&2; exit 1; }
if [[ -z "$shrink" ]] && (( ${#new} * 2 < ${#old} )); then
  echo "error: the new body is ${#new} characters, the current one ${#old}; pass --shrink if that's meant. Nothing sent" >&2
  exit 1
fi

pr_url="$(jq -n --arg b "$new" '{body: $b}' | gh api -X PATCH "$url" --input - --jq .html_url)" \
  || { echo "error: sending PR $pr's body failed; it may still have landed, so check the PR before retrying" >&2; exit 2; }
landed="$(gh api "$url" --jq '.body // ""')" \
  || { echo "error: sent, but couldn't read PR $pr's body back; check $pr_url" >&2; exit 2; }
[[ "$landed" == "$new" ]] \
  || { echo "error: PR $pr's body reads back different from $file; check $pr_url" >&2; exit 2; }
echo "$pr_url"
