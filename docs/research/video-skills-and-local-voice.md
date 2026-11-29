# Video skills: Remotion, promo-video and a local voice

What [remotion-dev/skills](https://github.com/remotion-dev/skills) (at `30d4553`, 2026-10-26), [AKCodez/promo-video-skill](https://github.com/AKCodez/promo-video-skill) (at `e0f8d78`, 2026-04-05) and [Vanilagy/mediabunny](https://github.com/Vanilagy/mediabunny) offer this repo, assessed 2026-10-27, with a trial run on 2026-10-30. GitHub detects no license on either skills repo.

> **Research notes, 2026-11-29.** Done: a local voice service (Chatterbox behind an OpenAI-style `POST /v1/audio/speech`, in a private repo) and a trial promo for one of my own sites. Not done: no `video` kit in `third-party/skills.json` and no owned `voiceover` skill.

## Quick summary

- **Video skills are for one-off projects, so they stay out of the global install.** Install them per project when a video project needs them (see [Loading them per project](#loading-them-per-project)).
- **remotion-dev/skills is the one to use.** `remotion-dev/remotion/.agents/skills` is mostly Remotion's own contributor tooling; its public skills are mirrored in `remotion-dev/skills`.
- **promo-video works, but it is built around ElevenLabs and is going stale.** The trial replaced its voice step with the local voice service.
- **mediabunny has no skills.** It is a browser media library; point an agent at [mediabunny.dev/llms.txt](https://mediabunny.dev/llms.txt) instead.

## The sources

| Source | Verdict | Why |
|---|---|---|
| `remotion-dev/skills` | **Kit** | 12 skills behind a router (14 by `a3f4098`, 2026-11-24, which adds `remotion-elements` and `remotion-license`), `remotion-best-practices`, which loads the others' `REFERENCE.md` on demand. Version-tagged and active. Its lint caught real pitfalls in the trial (`background-image`, `objectFit` in `style`). |
| `remotion-dev/remotion/.agents/skills` | Skip | About 60 internal skills (`release`, `pr`, `studio-perf`, `upgrade-mediabunny`…). Its own `skill-locations` skill says public skills live in `packages/skills`, mirrored to `remotion-dev/skills`. |
| `AKCodez/promo-video-skill` | **Kit, with the voice step replaced** | One long workflow: brand discovery, scenes, voiceover, Whisper timing, landscape and portrait renders. No license, so it can never be vendored. Needs `remotion-best-practices`. |
| `Vanilagy/mediabunny` | Nothing to curate | Only a contributor `CLAUDE.md`. Its `llms.txt` is enough. |

## Loading them per project

- **Project-level install, both agents:** `npx skills add remotion-dev/skills -a claude-code -a codex -y` in the project. Without `-g` the skills land in the project only. Passing `-a` avoids the single-agent install this repo's `sync-*.py` warn about.
- **Claude Code only:** a kit folder loaded per session with `claude --add-dir ~/kits/video`, which loads that folder's `.claude/skills/`. T3 Code starts sessions without a shell, so a shell alias never reaches them; the project-level install does.
- In the trial, the project-level install worked. Exclude the skill folders and `skills-lock.json` in `.git/info/exclude` so nothing upstream is committed into the project.

## Prerequisites

On the WSL box nothing extra was needed for Remotion: Node 24, the Chrome shared libraries and fonts were present, and Remotion brings its own headless Chrome and ffmpeg. promo-video also wants `ELEVENLABS_API_KEY` (replaced by the local voice service) and `openai-whisper`; faster-whisper from the voice service's environment worked instead.

## Where promo-video doesn't fit

From the trial:

- **Its preflight** fails without `ELEVENLABS_API_KEY`, wants `openai-whisper` on the PATH, and looks for its prerequisite in `~/.agents/skills/`, so a project-level install reads as missing.
- **The voice step is ElevenLabs throughout:** voice IDs, emotion presets as `stability`/`style` numbers, `generate-voiceover.ts` and `discover-voices.ts`. Remotion's own `voiceover.md` also defaults to ElevenLabs.
- **It is stale:** two of its five voice IDs (Rachel, Josh) now resolve to paid library voices; it defaults to `eleven_multilingual_v2`, which ElevenLabs calls previous generation; `style` doesn't exist on `eleven_v4`; its Whisper step calls `python` and skips silently when it's missing.
- **It deletes the section clips after mixing,** so re-timing one line means paying for the whole script again.
- **Brand discovery** missed a logo drawn in code and colours in `tokens.css`.
- **Its interactive questions** don't suit a briefed run, and it wants a separate ffmpeg step for audio that `<Audio>` in the composition does more simply.

## The local voice against ElevenLabs

Same 38 s script, scenes and music, rendered both ways. Measured, not heard.

| | local voice service (Chatterbox Multilingual V3, built-in voice) | ElevenLabs (`multilingual_v2`, promo-video's defaults) |
|---|---|---|
| Time for 7 lines | 31 s, after a 43 s model load on the first request | 11.6 s |
| Accuracy (Whisper) | dropped the "H" at the start of a sentence-initial product name; repeated a phrase on 2 of 4 seeds | word-perfect, first take |
| Pace | fits with room to spare | about a third slower; one line had to move |
| Emotions | no effect: six emotions, same seed, identical files | small shifts in pace and pitch; "whisper" doesn't whisper |
| Cost | free | about 1,400 of 10,000 free credits |

`eleven_v4` with audio tags (`[whispers]`, `[shouting]`) is the only engine where emotion really changed delivery, at 50 to 75% slower speech. In the local voice service an emotion only picks a reference clip, so it does nothing until a voice has one clip per emotion.

## Next

1. **A `video` kit in `third-party/skills.json`:** `remotion-dev/skills` and `AKCodez/promo-video-skill`, installed per project on demand and skipped by the global sync. Needs a `kits` section, a small install script, and an ADR alongside 0002 and 0003.
2. **An owned, model-invoked `voiceover` skill** with a bundled script that calls the local voice service. It should:
   - check `/health`, start `serve.sh` when it's down, warn about the ~40 s first load, and treat a long wait as queued, not failed (Node's `fetch` gives up after 300 s without response headers);
   - take sections (text, emotion, start time, optional seed) and keep one trimmed clip per section, a normalised mix and a durations file, so re-timing costs a remix, not a regeneration;
   - check overlaps from measured durations, then run faster-whisper per clip and flag missing words and repeats (compare letters, not words: Whisper runs a multi-word product name together into one word);
   - redo one line with a new seed (`--only <id>`);
   - rewrite speech before generating: no sentence-initial "H", numbers and URLs spelled out;
   - say plainly that emotions need a clip per emotion, and hand Remotion files to play as `<Audio>`.
   A video project's `AGENTS.md` then says to use `voiceover` instead of promo-video's ElevenLabs step.
