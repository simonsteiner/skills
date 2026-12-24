#!/usr/bin/env bash
set -euo pipefail

# Print the repos a PR of this checkout can live on, one "<repo><TAB><remote>" line each.
# <repo> is ready to use as GH_REPO or --repo (owner/repo on github.com, host/owner/repo
# elsewhere), <remote> to fetch its pull/<n>/head from:
#
#   pick-repo.sh
#   acme/web  upstream    gh's default repo: the upstream in a fork checkout
#   me/web    origin      origin's repo, when it differs
#
# Given PRs, print where each one lives instead, one "<n><TAB><repo><TAB><remote>" line per PR:
#
#   pick-repo.sh 12 15              PRs by number
#   pick-repo.sh --head feat/x      the open PR whose head is that branch, from origin's owner
#   pick-repo.sh --head feat/x 12   a number on both repos goes to the one whose head is feat/x
#
# A number found on one repo goes there. Found on both, it goes to the one whose head
# branch is --head (default: the checkout's branch); when that matches neither or both,
# the PR is ambiguous. Ambiguous and missing PRs go to stderr with their candidate URLs,
# after the resolved lines on stdout; the exit is then 3 (ambiguous) or 4 (not found).
#
# <remote> is the checkout's remote for that repo, origin first. With none, it's a URL: over
# SSH as origin's when origin is SSH on that host, since HTTPS may have no login, else HTTPS.
#
# With GH_HOST naming another host, a github.com repo is printed as github.com/owner/repo,
# since gh resolves a bare owner/repo on GH_HOST. A GH_REPO already set is the only repo:
# printed alone, or with each PR number unchecked. Origin's repo is read from
# `git remote get-url origin` without handing the raw URL to gh: an SSH host alias is
# resolved with `ssh -G`, GitHub's ssh.github.com maps to github.com, and a github.com
# origin needs no gh call. Another host is asked through `gh repo view`, with
# GH_ENTERPRISE_TOKEN kept only for GH_HOST, since gh sends that token to any host but
# github.com. --head counts only PRs whose head repo belongs to origin's owner, when
# origin is known: another fork's PR from a same-named branch isn't this checkout's.
# Exits 1 when neither repo can be read or a gh lookup fails for any reason but a missing
# PR, 2 on bad usage.

if [[ "${1:-}" == -h || "${1:-}" == --help ]]; then
  sed -n '/^# [A-Z]/,/^$/{/^$/q;s/^# \{0,1\}//p;}' "$0"  # the comment above
  exit 0
fi

head="" prs=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --head) [[ $# -ge 2 && -n "$2" ]] || { echo "error: --head needs a branch" >&2; exit 2; }; head="$2"; shift ;;
    *) [[ "$1" =~ ^[0-9]+$ ]] || { echo "error: expected a PR number or --head, got '$1'" >&2; exit 2; }; prs+=("$1") ;;
  esac
  shift
done
lookup=false
[[ ${#prs[@]} -eq 0 && -z "$head" ]] || lookup=true

lower() { local s="$1"; tr "[:upper:]" "[:lower:]" <<<"$s"; }
# owner/repo on github.com, host/owner/repo elsewhere, from a repo's web URL. A bare
# owner/repo resolves on GH_HOST, so github.com is spelled out when GH_HOST names another host.
from_url() {
  local url="$1" host repo
  [[ "$url" =~ ^https?://([^/]+)/([^/]+/[^/]+)$ ]] || return 1
  host="$(lower "${BASH_REMATCH[1]}")" repo="${BASH_REMATCH[2]}"
  if [[ "$host" == github.com && "$(lower "${GH_HOST:-github.com}")" == github.com ]]; then
    printf '%s\n' "$repo"
  else
    printf '%s/%s\n' "$host" "$repo"
  fi
}

# Split a remote's URL into scheme, host (an SSH alias resolved) and path (as written).
# Same parsing as review-prs' forge.sh: scheme://[user@]host[:port]/path, or scp-style [user@]host:path.
parse_url() {
  local url="$1" real
  host="" path="" scheme=""
  if [[ "$url" =~ ^([a-zA-Z][a-zA-Z0-9+.-]*)://([^/@]*@)?([^/:]+)(:[0-9]*)?(/.*)?$ ]]; then
    scheme="$(lower "${BASH_REMATCH[1]}")" host="${BASH_REMATCH[3]}" path="${BASH_REMATCH[5]#/}"
  elif [[ "$url" =~ ^([^/@:]*@)?([^/:]+):(.*)$ ]]; then
    scheme=ssh host="${BASH_REMATCH[2]}" path="${BASH_REMATCH[3]#/}"
  fi
  host="$(lower "$host")"
  if [[ "$scheme" == ssh ]] \
     && real="$(ssh -G "$host" 2>/dev/null | awk '$1 == "hostname" && !n++ { print $2 }')" \
     && [[ -n "$real" ]]; then
    host="$(lower "$real")"
  fi
  [[ "$host" != ssh.github.com && "$host" != www.github.com ]] || host=github.com
}
bare_path() { local p="${1%/}"; printf '%s\n' "${p%.git}"; }

# What git fetches a repo's PRs from: the remote for it, else a URL.
remote_for() {
  local repo="$1" want_host name r url host path
  if [[ -n "$origin" && "$(lower "$repo")" == "$(lower "$origin")" ]]; then echo origin; return; fi
  want_host="${GH_HOST:-github.com}" name="$repo"
  [[ "$repo" != */*/* ]] || want_host="${repo%%/*}" name="${repo#*/}"
  want_host="$(lower "$want_host")"
  while IFS= read -r r; do
    url="$(git remote get-url "$r" 2>/dev/null)" || continue
    parse_url "$url"
    if [[ "$host" == "$want_host" && "$(lower "$(bare_path "$path")")" == "$(lower "$name")" ]]; then
      printf '%s\n' "$r"; return
    fi
  done < <(echo origin; git remote)
  if url="$(git remote get-url origin 2>/dev/null)" && parse_url "$url" && [[ "$scheme" == ssh && "$host" == "$want_host" ]]; then
    printf '%s%s.git\n' "${url%"$path"}" "$name"
  else
    printf 'https://%s/%s.git\n' "$want_host" "$name"
  fi
}

# The repos a PR can live on: GH_REPO alone, else gh's default and origin's.
read_repos() {
  if [[ -n "${GH_REPO:-}" ]]; then repos=("$GH_REPO"); return; fi
  local default url host path probe
  default="$(gh repo view --json url --jq .url 2>/dev/null)" && default="$(from_url "$default")" || default=""

  if url="$(git remote get-url origin 2>/dev/null)"; then
    parse_url "$url"
    path="$(bare_path "$path")"
    if [[ "$host" == github.com && "$path" =~ ^[^/]+/[^/]+$ ]]; then
      origin="$(from_url "https://github.com/$path")"
    elif [[ -n "$host" && "$path" =~ ^[^/]+/[^/]+$ ]]; then
      probe=(-u GH_REPO)
      [[ "$host" == "$(lower "${GH_HOST:-}")" ]] || probe+=(-u GH_ENTERPRISE_TOKEN -u GITHUB_ENTERPRISE_TOKEN)
      origin="$(env "${probe[@]}" gh repo view "https://$host/$path" --json url --jq .url 2>/dev/null)" \
        && origin="$(from_url "$origin")" || origin=""
    fi
  fi

  [[ -n "$default" || -n "$origin" ]] || { echo "error: could not read gh's default repo or origin's" >&2; exit 1; }
  repos=()
  [[ -z "$default" ]] || repos+=("$default")
  [[ -z "$origin" || "$(lower "$origin")" == "$(lower "$default")" ]] || repos+=("$origin")
}

repos=() origin="" scheme=""  # scheme: set by parse_url
read_repos
remotes=()
for r in "${repos[@]}"; do remotes+=("$(remote_for "$r")"); done
# Print a PR's line, given its number and the index of its repo.
place() { printf '%s\t%s\t%s\n' "$1" "${repos[$2]}" "${remotes[$2]}"; }
if ! $lookup; then
  for i in "${!repos[@]}"; do printf '%s\t%s\n' "${repos[i]}" "${remotes[i]}"; done
  exit 0
fi

status=0
# Report a PR that couldn't be placed; an ambiguous one (3) outranks a missing one (4).
miss() { echo "$2" >&2; [[ $status -eq 3 ]] || status="$1"; }

errors="$(mktemp)"
trap 'rm -f "$errors"' EXIT

if [[ ${#prs[@]} -eq 0 ]]; then
  found=() owner=""
  [[ -z "$origin" ]] || owner="$(lower "$(awk -F/ '{ print $(NF-1) }' <<<"$origin")")"
  for i in "${!repos[@]}"; do
    r="${repos[i]}"
    if ! out="$(gh pr list --head "$head" --state open --repo "$r" --json number,url,headRepositoryOwner \
      --jq '.[] | [.number, .url, (.headRepositoryOwner.login // "")] | @tsv' 2>"$errors")"; then
      # gh's own exit code (4: auth required) would read as "no PR" (exit 4)
      echo "error: could not list PRs for $head on $r: $(cat "$errors")" >&2
      exit 1
    fi
    while IFS=$'\t' read -r n url o; do
      [[ -n "$n" ]] || continue
      [[ -z "$owner" || "$(lower "$o")" == "$owner" ]] || continue  # another fork's branch of that name
      found+=("$n"$'\t'"$i"$'\t'"$url")
    done <<<"$out"
  done
  case ${#found[@]} in
    0) miss 4 "error: no open PR for branch $head on ${repos[*]}" ;;
    1) IFS=$'\t' read -r n i _ <<<"${found[0]}"; place "$n" "$i" ;;
    *) miss 3 "error: several open PRs for branch $head: $(printf '%s\n' "${found[@]}" | cut -f3 | paste -sd ' ')" ;;
  esac
  exit "$status"
fi

if [[ ${#repos[@]} -eq 1 ]]; then
  for n in "${prs[@]}"; do place "$n" 0; done
  exit 0
fi

[[ -n "$head" ]] || head="$(git symbolic-ref --quiet --short HEAD 2>/dev/null || true)"
for n in "${prs[@]}"; do
  hits=() matches=()
  for i in "${!repos[@]}"; do
    r="${repos[i]}"
    if ! info="$(gh pr view "$n" --repo "$r" --json url,headRefName --jq '[.url, .headRefName] | @tsv' 2>"$errors")"; then
      # Only a missing PR means "not on this repo"; a network, auth or rate-limit failure
      # would otherwise send the PR to the other repo, or report it as not found.
      grep -q "Could not resolve to a PullRequest" "$errors" && continue
      echo "error: could not look up PR #$n on $r: $(cat "$errors")" >&2
      exit 1
    fi
    [[ -n "$info" ]] || continue
    hits+=("$i"$'\t'"$info")
    [[ -n "$head" && "${info#*$'\t'}" == "$head" ]] && matches+=("$i")
  done
  if [[ ${#hits[@]} -eq 1 ]]; then
    place "$n" "${hits[0]%%$'\t'*}"
  elif [[ ${#hits[@]} -eq 0 ]]; then
    miss 4 "error: PR #$n not found on ${repos[*]}"
  elif [[ ${#matches[@]} -eq 1 ]]; then
    place "$n" "${matches[0]}"
  else
    miss 3 "error: PR #$n is on both repos and its head branch doesn't single one out: $(printf '%s\n' "${hits[@]}" | cut -f2 | paste -sd ' ')"
  fi
done
exit "$status"
