---
"simonsteiner-skills": patch
---

The notes on the curated `cloudflare` and `wrangler` skills now say not to follow their advice to use the `cf` CLI in a Cloudflare Pages project: `cf` doesn't support Pages, `cf migrate` refuses such a project, and `cf deploy` can publish it without its functions. `cf-cli` is recorded as considered and not curated.
