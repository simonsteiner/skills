---
name: attach-media
description: >
  Uploads local screenshots, images, GIFs, or screen recordings to GitHub and embeds them in a pull request, issue, or comment: the same attachment drag-and-drop makes in the web UI, no external hosting. Use when the user wants a screenshot or recording in a PR body, issue, or comment, asks to attach or embed an image on GitHub, or when a PR-body or review step has local before/after captures to show.
compatibility: Requires an authenticated gh CLI (2.99+ for --attach); the fallback script also needs jq.
---

# Attach media

Since gh 2.99, `gh pr create|edit|comment` and `gh issue create|edit|comment` take `--attach`, which uploads the file and puts its URL in the body. That's the default path. A bundled script covers what `--attach` can't reach. `gh` must be authenticated (`gh auth status`).

## 1. Collect the files

Take only local paths the user gave or that this session produced (a screenshot just taken, a recording just rendered). A URL is already hosted: use it as is. No file, no upload; don't guess a path.

Accepted: png, jpg, jpeg, gif, webp, svg, mov, mp4, webm. Anything else (pdf, zip, logs) is refused; say so and offer to put a log's relevant lines in a fenced block instead. GitHub caps images at 10 MB and videos at 10 MB on free plans, 100 MB on paid ones; downscale or trim a bigger capture first. Don't attach a capture that shows secrets, tokens, or personal data; crop or redact it: the upload can't be deleted, and it's public once a public body references it.

## 2. Write the body with local references

Reference each file by its local path where it explains something, and pass every file to `--attach`. gh uploads them, rewrites each `./path` to the uploaded URL, and appends any file the body doesn't reference.

```bash
shots="$(mktemp -d)" && cp before.png after.png flow.mp4 "$shots/"   # the body goes beside the captures, so ./before.png resolves
cat > "$shots/body.md" <<'EOF'
| Before | After |
|---|---|
| ![Settings page, text clipped](./before.png) | ![Settings page, text fits](./after.png) |

Walkthrough:

![](./flow.mp4)
EOF
gh pr edit 12 --body-file "$shots/body.md" \
  --attach "$shots/before.png" --attach "$shots/after.png" --attach "$shots/flow.mp4" \
  && rm -r "$shots"
```

- **One command:** run the block in one call. `$shots` doesn't survive into the next tool call, and an empty one writes the body to `/body.md`; split it up only with the path `mktemp -d` printed written in literally.

- **Paths** in a `--body-file` resolve from that file's folder, so either write the body next to the captures or reference them by absolute path. With `--body`, they resolve from the working directory.
- **Alt text:** write what the image shows, not the file name. For an appended file give it after `#`: `--attach './login.png#The login error state'`.
- **Video:** `![](./flow.mp4)` alone in its paragraph becomes the bare URL GitHub renders as a player; anywhere else it degrades to a link. A bare `./flow.mp4` line is not a reference and stays as written.
- **Not rewritten:** paths inside code spans or fences, and HTML `<img src>`. Use Markdown references.
- **Existing body:** `gh pr edit <n> --attach <file>` with no body flag keeps the body and appends the file. To place it inside the existing text, fetch the body into the captures' folder from the repo's checkout (or with `GH_REPO=<owner>/<repo>`), and go on only once it holds the description: `gh pr view <n> --json body --jq .body > "$shots/body.md" && grep -q '[^[:space:]]' "$shots/body.md"`. Outside the repo the fetch fails and leaves an empty file, and passing that as `--body-file` erases the description. Then add the reference and pass `--body-file`, in the same call as the fetch.
- **Partial failure:** what uploaded is still written, the command exits non-zero, and the error names the file. Fix that file and attach it with a second edit; don't rerun the whole command, which uploads every file again.

When this is a step in writing a PR body, hand the body back to that step with the `--attach` flags it needs, rather than posting it yourself.

## 3. Fall back to the script

`--attach` uploads to the PR's or issue's own repository and needs write access there, and only those six commands have it. Use the script when:

- gh is older than 2.99 (`gh --version`);
- the PR is from a fork into a repo you can't push to: upload to your fork with `--repo <you>/<fork>`, and the URL still renders in the upstream PR;
- the target has no `--attach`: `gh pr review`, a review-thread reply, or a body sent through `gh api`.

```bash
<skill-dir>/scripts/upload.sh [--repo OWNER/REPO] <file>...
```

It checks every file before uploading any, then prints one Markdown line per file in argument order: `![name](url)` for an image, a bare URL for a video. Swap in real alt text before placing the line. It refuses an image over 10 MB and a video over 100 MB; it can't see the plan, so on a free plan a video over 10 MB passes its check and GitHub rejects the upload. A 404 means no write access to that repo. On a failure, the lines already printed are good uploads: rerun with only the failed file.

## 4. Check it rendered

Fetch the body back (`gh pr view <n> --json body --jq .body`) and confirm no `./path` reference is left; one left over means its file wasn't passed to `--attach`.

See [CREDITS.md](CREDITS.md) for where this comes from.
