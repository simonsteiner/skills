# Own the Postplan skills, with private as the default

## Context

[Postplan](https://postplan.dev) hosts static HTML drafts that agents upload with its CLI. The npm package `postplan` (0.0.15, MIT) ships two skills for it: `html-communication` publishes, `postplan-read` reads. Two things keep them from being curated under [ADR 0002](./0002-curate-third-party-skills-instead-of-vendoring.md):

- **There is no source to pin.** In December 2026 the package named no repository and no public GitHub repo for it could be found. [ADR 0013](./0013-pin-curated-skills-and-the-skills-cli.md) requires a GitHub `owner/repo` and a commit.
- **The upstream skill publishes publicly.** New drafts are public unless the command carries `--private`: anyone with the link can read every version. The CLI has no config setting or environment variable for this, and the skill follows the CLI. The wanted default is the opposite.

Options:

1. **Curate from npm.** Needs a second kind of source in the manifest, the sync and the lint, for one package, and still leaves the public default.
2. **Copy the upstream skills in.** That's the vendoring ADR 0002 rejects, with the same default.
3. **Own adapted skills.** Meets the bar of [ADR 0004](./0004-own-arch-review-instead-of-curating-two-review-skills.md): the workflow needs the upstream skill changed, not called.

## Decision

**Option 3: own `publish-postplan` and `read-postplan` in `skills/productivity/`, both model-invoked.** They're written for this repo, and each `CREDITS.md` carries the MIT notice. The names differ from upstream's, so an install of the package's own skills can't collide with them.

- **Every command that creates a draft carries `--new --private`.** `--new` because the CLI maps a path to the draft it was last uploaded to, and would otherwise add a version to that one.
- **An update takes the CLI's own command**, which repeats `--private` only for a private draft. An update can't change the audience, and a flag that contradicts it fails.
- **One exception to following the CLI:** for someone else's public draft, `postplan download` suggests an upload command without `--private`. The skill says to ignore it.
- **"Share this" means an expiring share link** to one version of the private draft. `--public`, `postplan private` and `postplan disable` need an explicit request.
- **The Markdown in the repo stays the source.** A plan is written to its dated file first and the page is built from it, titled with the file's name so a search finds the draft. The HTML isn't committed. A draft alone would be out of git, PR review and other agents' reach.
- **No bundled script.** Publishing is one command, and with `--private` the CLI already fails when the server's receipt isn't private. A wrapper would add only the flag. `tests/skills/test_postplan_private_default.py` fails if the skill shows a creating command without it, shows `--public` outside the section for explicit requests, or no longer says to ignore that suggested command.

## Consequences

- **The default is an instruction, not a lock.** An agent that calls the CLI without loading the skill still publishes publicly. A harness hook or permission rule on `postplan upload` could enforce it; that is machine setup, outside this repo.
- **Upstream changes don't arrive on their own.** The skills name the CLI version they were checked against; re-read the package's skills and `bin/postplan.js` when moving to a newer one.
- **Look again** when the package gets a public repository or the CLI gets a visibility setting. A setting would make the private default hold without the skill, and curating could then be enough.
