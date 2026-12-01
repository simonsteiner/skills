---
"simonsteiner-skills": minor
---

`review-prs` reviews for performance at scale: a new **Perf** finding names the input that grows, its cost per unit, the size where it breaks and why real data gets there, so N+1 queries, unbounded loads, payloads held in memory, ever-growing caches and calls with no timeout get flagged without guesses about production. Its Correctness lens now follows the failure path too: half-written state, retries of what can't be repeated, check-then-act races, leaks on the error path and drifting units.
