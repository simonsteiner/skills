---
name: publish-postplan
description: >
  Publishes HTML plans, reports, comparisons and UI mocks to Postplan as private drafts, updates them later, and shares a single version through an expiring link. Use when the user wants something put on Postplan, asks for an HTML version of a plan, spec or report, or a comparison or mock, that they can open or send as a link, or wants an earlier Postplan draft found, edited, compared, shared, made public or taken down. Not for a plan or report asked for without a page or link (that is a Markdown file in the repo), for HTML that ships in the product, or for only reading a postplan.dev URL (read-postplan).
compatibility: Requires Node 20+ and the postplan CLI, logged in. Checked against postplan 0.0.15.
---

# Publish to Postplan

Postplan hosts static HTML drafts. **Every new draft is private.** The CLI's own default is public, where anyone with the link can read every version, and no setting changes that, so each command that creates a draft carries `--private`.

## Plans that live in a repo

A plan, report or research note the repo will keep belongs there as Markdown, named and placed as the repo does it (often `docs/plans/YYYY-MM-DD-<slug>.md`). Postplan shows a copy for reading or sending; it isn't in git, and other agents and reviewers don't see it.

- **Markdown first.** If the file doesn't exist yet, write it before the page, then build the page from it. Outside a repo, or when the user wants only the page, skip this.
- **Same name.** Start the page's `<title>` with the file name without `.md`: `2026-12-23-queue-design: Queue design`. `postplan list --search "2026-12-23-queue-design" --json` then finds the draft, so the repo needs no link to it.
- **Edit the Markdown, then the page.** Find the draft by that name, rebuild the page from the changed file and update the same draft (step 4). Before changing the Markdown, compare it with the draft and carry over anything that was added only on the page. Once you've edited it, the Markdown wins: a section it no longer has comes off the page too.
- **Don't commit the HTML**, unless the user asks: it would be a second copy to maintain.
- **Mocks and side-by-side options** go straight to Postplan, even when the user calls the page a report: they help make a decision, and the repo keeps the decision. Once the user picks one, write the choice and its reason into the plan in words; a link to a private draft opens only for its owner.

## 1. Check the CLI

`postplan check --json` reports sign-in, size limits and what the page sandbox blocks. If the command is missing, run it as `npx --yes --ignore-scripts postplan@0.0.15` and offer the global install.

If it isn't signed in, ask the user to run `postplan auth login` in their own terminal: it prompts for a key. Don't ask for the key in chat, print it, or read `~/.postplan/credentials.json`.

## 2. Write the page

Start from what the reader has to understand or decide, and say which numbers are measured and which are estimates. Then keep to what Postplan accepts:

- One HTML file, or a folder with an `index.html` and relative links between pages. Give each page a `<title>`; without one the draft is named after the file.
- Scripts inline only. Fetch, browser storage, forms, iframes and external scripts are blocked. CSS can be inline or an HTTPS stylesheet. Images, fonts and media load over HTTPS or as `data:` URLs.
- **No secrets, private URLs or local paths**, in private drafts too: a share link shows the page to whoever holds it. Read the finished HTML for them, comments and pasted logs included.

Save the page outside any git checkout unless the user wants it in the repo. The CLI sends Postplan more than the page, visible there only to the owner:

- for a file inside a checkout, the branch, commit hash, commit subject and whether there are uncommitted changes;
- wherever the file is, the repo's name when you run it from a checkout, a link to the T3 Code thread, and in CI the run URL and who started it.

If the page is visual or interactive, look at it at phone and desktop width before uploading.

## 3. Publish a new draft

```bash
postplan check <path> --json   # fix errors, read warnings
postplan upload <path> --new --private --json
```

`--new` matters: the CLI remembers which draft a path was last uploaded to, and without it a reused path becomes a new version of that older draft. Add `--harness "<agent>" --model "<model>"` when you know both names for certain; only the owner sees them.

Check the receipt before reporting: exit status 0, `ok: true` and `visibility: "private"`. If it says `public`, tell the user at once and offer `postplan private <draft-id>`, which closes it and keeps the draft. Offer `postplan disable <draft-id>` only if the content has to go altogether.

Report the `url`, **its visibility** ("private: opens only when you're signed in to Postplan") and the version. Cite `versionUrl` instead when recording a decision, because `url` follows later edits. Keep the draft ID and version for edits.

After a network failure, rerun the identical command on the unchanged file. The CLI resends the same operation, so it doesn't create a second draft.

**"Missing or inconsistent upload receipt" is not a network failure**, though the CLI reports `code: "network"` and says to retry. The page may already be published, and publicly. Don't retry: find it with `postplan list --search "<title>" --json` and look at its `visibility`. If it's `public`, tell the user and offer `postplan private <draft-id>` as above. If it's `private`, take the ID and URL from the list. If it isn't listed, then retry.

## 4. Edit a draft

An update keeps the draft's audience, and a visibility flag that contradicts it fails. **Don't add `--private` to an update yourself**; use the command the CLI gives you, which carries the flag only when the draft is private:

- **Published in this session:** edit the file, then run the last receipt's `updateCommand` with `--json`. It holds the file's absolute path.
- **Otherwise:** find it with `postplan list --search "<words>" --json` if you have no URL. In a fresh directory run `postplan download <url> --json`, edit the file at `path`, then run the receipt's `uploadCommand` with `--json`, putting the absolute `path` in place of its relative one, which only works from the download directory.
- **`owned: false`:** it's someone else's draft and can't be updated. Its `uploadCommand` would publish your copy **publicly**, so ignore it. If the user wants their own copy, publish the file as a new draft (step 3).

Neither command carries `--harness` or `--model`, and a new version starts without them, so add them again as in step 3.

If the draft being edited is public, say so before uploading, since the edit is public at once.

`version_conflict` means someone saved a newer version. Run the `diffCommand` from the error (a page with `hunks: null` whose status isn't `unchanged` was too big to compare: download both versions and compare them yourself), download the latest version, redo the edit there and upload that. Don't get past it with `--new`, which leaves two drafts.

## 5. Share a private draft

"Share this", "send it to them" or "give me a link for the team" means a share link to one version, not a public draft:

```bash
postplan share <draft-id> --version <n> --days 7 --json
```

Give the user the `url`, its expiry, and the warning that **anyone with that link can open that version** until then. Later versions stay private, so an edit needs a new share. The link is shown only once; put it in your reply to the user and nowhere else (no files, commits, PRs or logs).

`postplan shares <draft-id>` lists the active links and `postplan revoke <share-id>` ends one. On a public draft `share` returns 404: its normal URL already works for everyone.

## 6. Compare proposals

```bash
postplan compare create "<title>" <url-a> <url-b> --json
```

The comparison is visible only to its owner; check for `isPublic: false`. It takes only drafts on this account.

**A private comparison can't be shared**: `postplan share` takes drafts only. To send options to someone, share each proposal's version (step 5), or publish one page that holds all the options and share that.

- `postplan compare add <comparison-url> <version-url> --json` adds a proposal, or a new version of one, which keeps its letter.
- `postplan compare show <comparison-url> --json` lists the entries.
- `postplan compare pick <comparison-url> <letter> --version <n> --json` records the decision. Run it only for the choice the user made, with the version they looked at.

## Only on an explicit request

Each of these widens access or can't be undone:

- **Public:** only when the user explicitly asks for a public page, one anyone can open. Publish with `postplan upload <path> --new --public --json` and say that anyone with the link can read every version, later ones included. A private draft can't be made public; that takes a new draft. `compare create --public` accepts only public drafts.
- **`postplan private <draft-id>`** closes a public draft and its whole history for good.
- **`postplan disable <draft-id>`** ends all access to the draft for good: share links, and the owner's own access too. "Take it down" or "take it offline" means this one. Say that it can't be undone, offer to download the draft first (for a mock it may be the only copy), and run it once the user confirms.

See [CREDITS.md](CREDITS.md) for where this comes from.
