---
"simonsteiner-skills": patch
---

`pr-body` updates an existing PR's description through a bundled `set-body.sh`, which refuses an empty file, a body it can't read and a body under half the current length, and reads the result back (exit 1 means nothing was sent, exit 2 that it may have been), so an edit built from a failed read can no longer erase a description. `attach-media`'s recipe for placing a capture inside an existing body now checks the fetched body isn't empty before sending it.
