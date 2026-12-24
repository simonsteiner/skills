---
"simonsteiner-skills": patch
---

`address-review-findings` now says outright that "what's left on this PR?" only gets a report, that findings in a review's body count although they have no thread, and that findings `review-prs` posted get a reply. The way it and `review-prs` count command output no longer reports 1 for nothing. `test-review` looks for places where a property test, or a comparison of old and new output, would catch more than a few examples.
