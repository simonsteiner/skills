---
"simonsteiner-skills": patch
---

The notes on the curated `cloudflare` and `wrangler` skills in `third-party/skills.json` now say not to follow their advice to use the `cf` CLI in a Cloudflare Pages project: `cf` can't deploy or migrate one, and `cf deploy` can publish a Worker without the project's functions. `cf-cli` is recorded as considered and not curated.
