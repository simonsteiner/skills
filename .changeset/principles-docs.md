---
"simonsteiner-skills": minor
---

`docs-refactor` gives the owner's principles a home: `docs/PRODUCT.md`, `docs/DESIGN.md` and `docs/threat-model.md`, each only where the project needs it. It collects what the docs already say, keeps an existing doc that does the job, asks about gaps in one round, and never derives a principle from the code. `frontend-craft` reads the product and design docs, also from `docs/`. `review-prs` holds a change against all three, and reads every rule from the base branch, so a PR can't loosen the rules it's reviewed by.
