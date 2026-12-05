# Handoff

**Branch:** main · **Updated:** 2026-12-05

## Status
- The app pipeline is **not implemented yet** (Gate 1 not started). The repo holds design docs and two prototype assets.
- `demo/make_demo.py`: renders the concept TikTok video (9:16, about 2:33, illustrative data, labelled on every frame). Verified: renders and plays. 1080×1920, 30 fps, H.264/AAC.
- `ui/components/anchor_mode/index.html`: standalone Anchor Mode prototype (teleprompter, cue legend, cue lane, live volume/pitch meters, run summary). Verified: JS syntax, parser output in Node, headless Chrome render. **Not verified:** live microphone behaviour, Streamlit embedding, Databricks Apps.
- `docs/anchor-mode.md`: plan, contracts and milestones. ADR-006 and ADR-007 are in `ARCHITECTURE.md`.

## Tests
- No pytest suite exists yet.

## Blockers
- No ElevenLabs or Databricks credentials have been verified yet.

## Next
- Gate 1 (foundation) per `ARCHITECTURE.md`.
- Then Anchor Mode milestone B.
