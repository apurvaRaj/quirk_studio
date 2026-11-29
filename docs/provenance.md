# Provenance

Everything in this repo that came from another repo or project: source, path, the
commit (or file sha256 when the source is not a git repo), licence, and what changed.
Apache-2.0 code keeps its licence header and is attributed in `NOTICE`; modified files
say so in their header (ADR-0006).

## Sources

| Source | Location | Licence |
|---|---|---|
| videngine | `E:\video_engine_v2` (github.com/apurvaRaj/video_engine_v2, private), branch `phase2/renderers` | same author's own code; no licence file |
| yt-engine | `E:\YT_Channel\yt-engine` (not a git repo; files identified by sha256) | same author's own code; no licence file |
| Hyperframes | (not used yet) | Apache-2.0 |
| videogenpro | (not used yet) | MIT |
| motion-graphics-skill | (not used yet) | to be checked when used |

## Ported so far

| Here | From | Commit / sha256 | Change |
|---|---|---|---|
| `studio/utils/hashing.py` | videngine `src/videngine/utils/hashing.py` | `173c3a6f5c49debb7c2f19880ce9f794dc597f60` | kept only `sha256_bytes` / `sha256_file`; canonical fingerprint deferred to M3 |
| `studio/doctor.py` (`_run`, `_cpu_model`) | videngine `benchmarks/env_probe.py` | `173c3a6f5c49debb7c2f19880ce9f794dc597f60` | `_run` returns (returncode, bytes); rest of the probe rewritten as doctor checks |
| `.github/workflows/ci.yml` | videngine `.github/workflows/ci.yml` | `173c3a6f5c49debb7c2f19880ce9f794dc597f60` | structure (uv pin, OS matrix, FFmpeg install) reused; steps rewritten |
| `.gitattributes` (eol rules) | videngine `.gitattributes` | `173c3a6f5c49debb7c2f19880ce9f794dc597f60` | idea reused (hashed inputs stored byte-exact); LFS rules added |

## Port map (planned; nothing below is copied yet)

Each item is ported in the milestone that needs it, after its test passes here.

| Milestone | What | From | Source id |
|---|---|---|---|
| M3 | canonical JSON fingerprint (cache keys) | videngine `src/videngine/utils/canonical_json.py`, `hashing.py` | `173c3a6` |
| M3 | cue syntax, sentence splitting | yt-engine `yt_engine/scene.py` | sha256 `d714b515eee96029b9a96d8731a58648928c84a81f392051be7655b0a097333a` |
| M3 | timeline planning (`plan`) | yt-engine `yt_engine/timeline.py` | sha256 `882211355889445b0666d14082d0056ad52217656620ec2eaa6dec4a77b75ec4` |
| M3/M4 | atomic writes, transient-error retry (cache, store) | videngine `src/videngine/utils/filesystem.py` | `173c3a6` |
| M4 | hashed-asset route, request audit, network blocking, font check | videngine `src/videngine/render/` (Motion Canvas adapter ideas only, ADR-0005) | `173c3a6` |
| M4 | BeginFrame capture, `--disable-partial-raster` | Hyperframes (Apache-2.0) | to record at port time |
| M4 | ffmpeg robustness (explicit input codec, early-exit detection, frame counts) | videogenpro (MIT) | to record at port time |
| M4 | end-screen / reserved regions | motion-graphics-skill `regions.py` | to record at port time |
| M5 | TTS interface and per-sentence cache | yt-engine `yt_engine/voice.py` | sha256 `511347d70ac2c2632e702da6a11aa2c2dccf301e0d619ca9a3dec5b3aa35edc3` |
| M5 | loudness envelope fallback (`envelope`) | yt-engine `yt_engine/produce.py` | sha256 `a1b03a074e758541c74bec290762317ca039690e172028342b56b2a28502c035` |
| M5 | synth music bed fallback | yt-engine `yt_engine/music.py` | sha256 `6bffd0314b89397534ae01af857ef13757e304cf7229274be6984da4c38c06e6` |
| M5 | captions (SRT) and chapters | yt-engine `yt_engine/render.py` (`captions`, `chapters`) | sha256 `b58f8114c1467dc6650548ebba72abb4392e18b251ad6d3763d62d6612a99ec8` |
| M7 | pipeline model | yt-engine `yt_engine/pipeline/model.py` | sha256 `038c9bb19f3ce31ae6a15ce3a422e8a5bfa10b71189cdf53f8efe69988a88b4d` |
| M7 | sheet access | yt-engine `yt_engine/pipeline/sheet.py` | sha256 `94a9da9923410049e4c93c2e5b1a9f136177f66ee712f265884e1964797e7ea4` |
| M7 | orchestrator | yt-engine `yt_engine/pipeline/orchestrator.py` | sha256 `95e2a79906348e6b424a157c8c12b994a7dcc332ca0498acccc94b567a436bd4` |
| M7 | LLM calls (as-is) | yt-engine `yt_engine/pipeline/claude_steps.py` | sha256 `0024341cb9c6a454523fe0572c7a1e5738c8d91d95cbe82ab2faab881b3aa872` |
| M7 | checks | yt-engine `yt_engine/pipeline/checks.py` | sha256 `d8966d40e6a43a75ca92548ad88025fe39e803ed41da94a9e6ae04577bec8f93` |
| M7 | channel prompt | yt-engine `yt_engine/pipeline/prompts/channel.md` | sha256 `3301407643668fcddb83a96a4db53b21a62873a7222a0a8a274eefd1109cc45a` |
| M7 | script craft prompt | yt-engine `yt_engine/pipeline/prompts/scriptcraft.md` | sha256 `9882ea85928d9dec08d675dbea400a24fd04f941e409dffd04f96eade98b4dcd` |
