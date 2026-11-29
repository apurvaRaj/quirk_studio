# Decisions (ADR log)

One entry per design decision: what was decided, why, and its status. New entries
are appended with the next number; a decision is changed only by a later entry
that supersedes it. ADR-0001 to ADR-0024 are seeded from the Quirk Studio handover
(2026-11-29) and are **accepted; not to be reopened**.

| # | Date | Decision | Status |
|---|---|---|---|
| 0001 | 2026-11-29 | 2D and 2.5D only; no 3D | accepted |
| 0002 | 2026-11-29 | Optimisation priorities | accepted |
| 0003 | 2026-11-29 | LLM outputs are validated, approved, then frozen | accepted |
| 0004 | 2026-11-29 | Sheet-driven workflow with two human gates | accepted |
| 0005 | 2026-11-29 | Drawing tech: HTML/CSS/SVG only | accepted |
| 0006 | 2026-11-29 | Own codebase; techniques ported with provenance after a test | accepted |
| 0007 | 2026-11-29 | Host animated by cutout swaps from a data rig | accepted |
| 0008 | 2026-11-29 | User generates per-video images; budget 20 to 40 | accepted |
| 0009 | 2026-11-29 | 30 fps video, configurable motion step | accepted |
| 0010 | 2026-11-29 | Free, commercially licensed TTS chosen by a blind bake-off | accepted |
| 0011 | 2026-11-29 | Storage: Git LFS for host/theme images, local store for assets | accepted |
| 0012 | 2026-11-29 | Generated images are trusted; intake checks only readability | accepted |
| 0013 | 2026-11-29 | Final renders on Linux (WSL2 locally, Ubuntu in CI) | accepted |
| 0014 | 2026-11-29 | Render-time target: 10-min 1080p in about 60 min | accepted |
| 0015 | 2026-11-29 | Compiler decides everything; runtime only draws | accepted |
| 0016 | 2026-11-29 | Cues anchor to words; layout by named regions | accepted |
| 0017 | 2026-11-29 | Segments (scene bodies and seams) are the cache unit | accepted |
| 0018 | 2026-11-29 | Probe and lint before the user sees anything | accepted |
| 0019 | 2026-11-29 | Lossless segment intermediates, one final encode | accepted |
| 0020 | 2026-11-29 | CSS performance rules: bake blur, resize at intake | accepted |
| 0021 | 2026-11-29 | Pipeline is run by hand until M8 | accepted |
| 0022 | 2026-11-29 | Pilot: LEGO remake in a LEGO theme, generic bricks only | accepted |
| 0023 | 2026-11-29 | Out of scope for v1 | accepted |
| 0024 | 2026-11-29 | Repo conventions (M1) | accepted |

---

## ADR-0001 2D and 2.5D only; no 3D
**Decision.** Videos use 2D and 2.5D (layered parallax, perspective tilt) only.
**Why.** A test on a real script (LEGO, K-2026W49-04) showed code-built 3D worlds are
too slow and costly per video. videngine (Blender, Motion Canvas) is parked.

## ADR-0002 Optimisation priorities
**Decision.** In order: (1) least human rework, (2) fast iteration (a one-line change
re-renders seconds, not the video), (3) determinism across worker counts and re-runs,
(4) small build, (5) own the code.
**Why.** The user's time for generating assets and reviewing is the scarcest resource.

## ADR-0003 LLM outputs are validated, approved, then frozen
**Decision.** Every LLM output is a file that code validates, the user approves where
there is a gate, and it is then frozen (hashed). Re-runs never call the LLM. The one
exception is user FEEDBACK, where the LLM edits the spec and it is re-validated. LLM
calls use yt-engine's `claude_steps` mechanism; prompt, inputs and raw output are kept
under `videos/<id>/llm/`.
**Why.** Determinism and auditability after approval.

## ADR-0004 Sheet-driven workflow with two human gates
**Decision.** Ideas live in the existing Google Sheet. The user approves 2, Claude makes
a review package, the user reviews it and generates the assets, Claude renders, the user
reviews and marks FINAL. Statuses: APPROVED, PACKAGE_READY, ASSETS_READY (or
ASSETS_INVALID), RENDERING, RENDERED (or RENDER_FAILED), FEEDBACK, FINAL. The old
yt-engine scheduled task is switched off first, with the user's confirmation, so only
one pipeline edits the sheet.

## ADR-0005 Drawing tech: HTML/CSS/SVG only
**Decision.** No Motion Canvas, no canvas engine, no WebGL in v1. videngine's Motion
Canvas components and render scripts are not reused; its ideas are (hashed assets,
network blocking, font check, determinism tests).

## ADR-0006 Own codebase; techniques ported with provenance after a test
**Decision.** Capture and encode are written in this repo. Techniques from Hyperframes
(Apache-2.0) and videogenpro (MIT) are ported only after a test here proves them. No npm
dependency on `@hyperframes/engine` or Remotion. Everything ported is recorded in
`docs/provenance.md` (source, path, commit, licence); Apache-2.0 code keeps its header,
modified files say so, and `NOTICE` carries attributions. Copy a lean subset only.

## ADR-0007 Host animated by cutout swaps from a data rig
**Decision.** Claude writes 3 concept prompts; the user picks one; then a full prompt
pack (body poses, heads with blink variants, mouths rest/M, A, E, O, U, F/V, L). The rig
(`channel/host/rig.json`) is data: parts, anchors, z-order rules, allowed combinations.
`host@1` never hard-codes counts, so a simpler asset tier works without code changes.
Turns are out of v1 unless angle images are supplied.

## ADR-0008 User generates per-video images; budget 20 to 40
**Decision.** The user generates all images with an AI image tool from Claude's prompts.
Budget 20 to 40 per video, made reachable by reuse from the asset library. Code draws
only text, numbers, charts, motion and transitions.

## ADR-0009 30 fps video, configurable motion step
**Decision.** `video.fps` is fixed at 30. The theme sets a motion step (LEGO pilot: 12),
with per-element overrides. Element time is `t_eff = floor(t * step) / step`; every
animation is a pure function of `t_eff` (no clock, no `Math.random`, no frame counting;
the runtime provides a seeded RNG).

## ADR-0010 Free, commercially licensed TTS chosen by a blind bake-off
**Decision.** Candidates: Kokoro-82M (Apache-2.0), Qwen3-TTS (Apache-2.0), Chatterbox
(MIT). Excluded: XTTS-v2, F5, research-only models. Licences are re-checked at setup and
real-time factor is logged on this CPU. The user picks blind from an anonymous page.

## ADR-0011 Storage: Git LFS for host/theme images, local store for assets
**Decision.** Host images and theme reference images are in Git LFS in the private repo
(`.gitattributes`: `channel/host/parts/**`, `channel/themes/*/refs/**`). Per-video assets
and the reusable library live in a local content-addressed store at
`E:\quirk_studio_store\` (`QUIRK_STORE`), no cloud sync. Git commits only manifests
(asset id to sha256). **Accepted risk:** the store has no backup until the user adds one.

## ADR-0012 Generated images are trusted; intake checks only readability
**Decision.** Intake fails only on missing or unreadable files; no alpha, background,
size or consistency checks. It still hashes, resizes to the on-screen maximum, bakes
depth-of-field blur and measures host anchors.

## ADR-0013 Final renders on Linux (WSL2 locally, Ubuntu in CI)
**Decision.** Fast deterministic capture (`HeadlessExperimental.beginFrame` with
`chrome-headless-shell`) is Linux-only, so final renders run in WSL2 (Ubuntu) locally
and on Ubuntu in CI; golden hashes are Linux only. Native Windows does previews and
animatics with screenshot capture. `studio render <id>` calls
`wsl.exe -- quirk-render <job.json>`; the WSL side keeps its blob store and render cache
on its own filesystem (`~/.quirk`, `QUIRK_CACHE`), never `/mnt/e`. `.wslconfig` gives WSL
about 75% of RAM and all cores but one; allow 30 to 50 GB for the cache. If WSL2 does
not work, render on Windows in screenshot mode and re-check ADR-0014.

## ADR-0014 Render-time target
**Decision.** A full 10-minute 1080p video in about 60 minutes on the laptop. Also: one
changed scene to an updated MP4 in about 2 minutes; probe plus lint in about 2 minutes;
a 540p animatic in under 5 minutes. Measured in M2 and M8.

## ADR-0015 Compiler decides everything; runtime only draws
**Decision.** The Python compiler resolves cues to frames, regions to boxes and themes to
styles, emitting one content-hashed frame program per segment. The browser runtime draws
a resolved program at time `t` and never computes timings, layout or styles.

## ADR-0016 Cues anchor to words; layout by named regions
**Decision.** Cues reference words and sentences (`w:s04.3`, `s04.end+0.3`,
`el:title1.end`); plain seconds are allowed but discouraged. Elements name a theme region
(`title`, `main`, `main_left`, `main_right`, `host`, `caption`, `lower`) and an
alignment, never pixel coordinates. Reserved zones (YouTube end screen in the last 5 to
20 s, card teasers) and the safe margin are global. Specs are Pydantic-validated with
every problem listed; element types/versions are an enum from the library.

## ADR-0017 Segments are the cache unit
**Decision.** Scene bodies and seams (transition windows with both scenes mounted).
Cache keys are sha256 over the segment program, asset hashes, element versions, theme
hash and renderer identity (runtime version plus pinned browser build), plus neighbour
program hashes for seams; never absolute paths or machine values. The compiler emits a
unique-frame plan (hold, stepped, full-rate ranges); byte dedup is a safety net.

## ADR-0018 Probe and lint before the user sees anything
**Decision.** The runtime's probe mode returns keyframe stills and exact element
geometry; lint checks overflow, overlap, region and reserved-zone intrusion, contrast on
rendered pixels, pacing and expensive frames. Failures go back to Claude (at most 3
rounds); the rest goes into the review package.

## ADR-0019 Lossless segment intermediates, one final encode
**Decision.** Segments: x264 CRF about 10, `ultrafast`, yuv444p, closed GOP, IDR at the
start. Final: concat, one x264 encode CRF 16 to 18, `medium`, yuv420p, faststart, audio
mix muxed in. Loudness -14 LUFS, true peak -1 dBTP.

## ADR-0020 CSS performance rules
**Decision.** Depth-of-field blur is baked at intake; live `filter: blur()` only on small
elements or short transitions. Assets are resized at intake to max on-screen size x 1.5.
Lint flags more than N simultaneous filtered layers or full-frame blend modes; N comes
from the M2 measurements.

## ADR-0021 Pipeline is run by hand until M8
**Decision.** `studio tick` and `studio <step> <id>` are run by hand. After M8 a new
Windows scheduled task may run `studio tick`, only with the user's confirmation and only
once the old yt-engine task is confirmed off.

## ADR-0022 Pilot
**Decision.** Remake the LEGO script in a LEGO theme (step 12), with a 2.5D rewrite where
it assumed 3D moves. Generic bricks only: no LEGO logos or minifigure likenesses.

## ADR-0023 Out of scope for v1
True 3D, Blender, cloud rendering, automatic upload, paid TTS, paid image APIs, WebGL,
automatic backdrop layer splitting, host turns without supplied angle images.

## ADR-0024 Repo conventions (M1)
**Decision.**
- Python package `studio` in a flat layout (`studio/` at the repo root), built with
  `uv_build`, Python >= 3.12 (local 3.13). Renderer is a separate Node 22 TypeScript
  package in `renderer/` (`npm ci`, `tsc`, `node --test`).
- `studio doctor` reports `ok`, `missing` or `unknown`; `unknown` means there is nothing
  to check against yet (browser pin before M2, fonts before M2, voice before M5).
  Tool locations come from `PATH` or `QUIRK_*` variables, never hard-coded paths.
- CI runs on `windows-latest` and `ubuntu-latest`.
- Ports from other repos happen in the milestone that needs them, not up front; the
  planned port map is in `docs/provenance.md`.
**Why.** Lean build (ADR-0002); no dead copied code.
