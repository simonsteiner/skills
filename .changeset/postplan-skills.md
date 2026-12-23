---
"simonsteiner-skills": minor
---

Two new skills for [Postplan](https://postplan.dev), adapted from the ones in its npm package. `publish-postplan` publishes HTML plans, reports, comparisons and UI mocks, edits them later and shares them; `read-postplan` reads a postplan.dev URL. New drafts are private, unlike the CLI's own default: "share this" makes an expiring link to one version, and a page becomes public only when you explicitly ask for that. A plan still goes into the repo as a dated Markdown file first; the Postplan page is a copy with the same name. Both need the `postplan` CLI, logged in.
