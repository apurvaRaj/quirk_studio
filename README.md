# Quirk Studio

A repeatable workflow for 2D explainer videos with one recurring host: ideas in a
Google Sheet, two human review gates, a component library that grows over time,
and a deterministic HTML/CSS/SVG renderer with our own capture and encode.

It replaces videngine (`E:\video_engine_v2`, parked) and the yt-engine pipeline.
The design, decisions and build plan are in [docs/decisions.md](docs/decisions.md);
everything taken from other repos is in [docs/provenance.md](docs/provenance.md).

**Status:** M1 (skeleton, CI, `studio doctor`). Nothing renders yet.

## Quick start (Windows, PowerShell)

```powershell
uv sync
uv run pytest
uv run studio doctor
cd renderer; npm ci; npm run build; npm test
```

`studio doctor` reports each requirement as `ok`, `missing` or `unknown`
(`unknown` = nothing to check against yet, such as the browser pin before M2).
`--strict` exits 1 if a required check is not ok; `--json` prints JSON.

## Environment variables

| Variable | Meaning | Default |
|---|---|---|
| `QUIRK_FFMPEG`, `QUIRK_FFPROBE` | ffmpeg / ffprobe executables | found on `PATH` |
| `QUIRK_NODE` | Node 22 executable | found on `PATH` |
| `QUIRK_CHROME` | the pinned `chrome-headless-shell` binary (from M2) | none |
| `QUIRK_TTS_MODELS` | folder with the chosen TTS model files (from M5) | none |
| `QUIRK_STORE` | content-addressed asset store (Windows) | `<repo parent>\quirk_studio_store` |
| `QUIRK_CACHE` | render cache (Linux / WSL2 filesystem) | `~/.quirk` |

## Layout

```
studio/          Python: pipeline, spec, lint, assets, voice, audio, render, assemble, review, qc, doctor
renderer/        TypeScript on Node 22: runtime, capture, elements/<type>@<ver>/
channel/host/    host rig, parts (Git LFS), prompt pack
channel/themes/  <name>/theme.json and reference images (Git LFS)
library/         asset manifest only (asset id -> sha256); blobs live in the local store
videos/<id>/     script.yaml, shots.yaml, alignment/, assets_in/
docs/            decisions.md (ADR log), provenance.md
NOTICE           attributions for ported Apache-2.0 code
```

Secrets never go in this repo.
