---
"simonsteiner-skills": minor
---

`scripts/sync-skills.py` now installs each curated third-party skill at a commit pinned in `third-party/skills.json`, using a fixed version of the skills.sh CLI. Before, every sync took whatever was newest on both. `--check` reports a skill that isn't at its pinned commit, and still lists what changed upstream, now with a link to the diff to read before moving a pin. Run the sync once: until then, `--check` reports skills installed before the pins, because `npx skills update` can still move them.
