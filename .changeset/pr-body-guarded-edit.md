---
"simonsteiner-skills": patch
---

`pr-body` updates an existing PR's description through a bundled `set-body.sh`, which refuses an empty file, a body it can't read and a body under half the current length, and reads the result back, so an edit built from a failed read can no longer erase a description.
