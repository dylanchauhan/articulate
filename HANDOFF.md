# Articulate handoff

## Status

Initial implementation committed on `main`. Push to `origin` was attempted and rejected because GitHub HTTPS credentials are unavailable in this environment; the configured remote and local commit are unchanged. Repository began with architecture and agent instructions only.

## Implemented

- Streamlit Practice, Analysis, Speech Timeline and Progress views with a dark lavender interface.
- Bounded media validation, WAV handling, PyAV decoding and session-only original media playback.
- ElevenLabs Scribe batch adapter (Scribe v3 default, configurable), word timings, audio events and verbatim mode.
- Parselmouth pitch and librosa relative RMS extraction, with explicit partial-analysis states.
- Deterministic pace, filler, pause, pitch-range and relative loudness metrics; weighted reference comparison and evidence-based starter recommendations.
- Session-only profiles and attempts. No audio or transcript durable storage.
- Offline tests for timing metrics and scoring behavior.

## UI redesign (branch `feature/ui`)

- Light learning theme (`.streamlit/config.toml`, `ui/theme.py`), new Home page (`ui/home.py`), and shared components (`ui/components.py`).
- Sidebar redesigned: brand, Home, a numbered "Your path" with step status, a session summary (reference, takes, latest similarity) and a privacy note.
- Navigation uses `st.navigation` (hidden menu) with `st.Page` per view at `/`, `/practice`, `/analysis`, `/timeline`, `/progress`, so browser Back/Forward and direct links work. The sidebar uses `st.page_link`; CTAs call `st.switch_page` through `ui.components.goto`. Home's "How it works" is an in-page anchor.
- Each view has a stepper, a "next step" button and empty states that link back to Practice. The mic now falls back to the uploaded file when nothing has been recorded.
- Verified: `python -m pytest -q` (13 passed); Back/Forward, sidebar links and the How-it-works anchor tested in Chrome via DevTools; AppTest renders every view with and without a synthetic profile; Chrome screenshots of Home, Practice and empty Analysis at 1400 px. Not verified: a real analysed recording in the browser, and narrow/mobile widths.

## Speaker library (branch `feature/speaker-library`)

- Practice → "Choose your inspiration" offers **Speaker library** or **Upload your own**. Library cards show a monogram avatar, measured stats and a voice-shape chart, plus a "Use as my reference" button.
- First entry: Barack Obama, 2004 DNC keynote (`profiles/library.json`). **Not built yet:** it needs `ELEVENLABS_API_KEY` in `.env`, then `python scripts/build_profile.py "The Speech that Made Obama President.mp3" --id obama_2004_dnc` (local MP3, git-ignored; splits into 3 clips: 0–168 s, 168–329 s, 329–373 s).
- Verified: 19 tests pass, including aggregation, contour, loader and adapter, split points, and selection in AppTest. The built-card UI was checked with a synthetic demo profile on a temporary server. The real Obama build is unverified until the key exists.

## Known limitations

- Live Scribe transcription and full real-recording comparison need an API key and consented reference/attempt clips.
- Timeline has shared-axis pitch, relative loudness and rolling pace charts; timestamp click-to-seek, sentence-level metrics remain incomplete. Pause similarity now averages available rate and median-duration evidence.
- Databricks app configuration is a minimal placeholder and has not been validated in a workspace.
- Similarity weights and thresholds remain unvalidated heuristics. Session history clears when the browser session ends.

## Verification

- Python 3.14.7 environment installed successfully from `requirements.txt`.
- `python -m pytest -q`: 6 passed.
- `python -m compileall -q app.py pipeline storage.py`: passed.
- Streamlit `AppTest`: all four primary views rendered without exceptions.
- Streamlit server started at `http://localhost:8765`; `/_stcore/health` returned `ok`.
- Synthetic 210 Hz WAV passed ingest and Praat pitch extraction (median measured 210.1 Hz).
- Missing ElevenLabs key is reported explicitly. Live API behavior remains unverified.

## Next steps

1. Run an authorized reference and attempt through Scribe; validate filler retention and complete comparison.
2. Add playable timestamp jumps, pause subscore and sentence-level delivery analysis.
3. Verify microphone, video upload and retry UX with real browser recordings.
4. Add durable storage only when authenticated profiles and database access are available.
