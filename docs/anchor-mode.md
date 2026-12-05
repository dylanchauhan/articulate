# Anchor Mode: live teleprompter with delivery cues

**Status:** planned. A standalone browser prototype exists at `ui/components/anchor_mode/index.html`. It has not been embedded in Streamlit and has not been verified on Databricks Apps. See ADR-007 in `ARCHITECTURE.md`.

## Purpose
This is a rehearsal aid for reading a prepared script, much like a news anchor reading a teleprompter. It scrolls the script at a target pace and marks where to change **volume**, **tone** and **enunciation**. It also gives light, real-time feedback from the microphone. It complements the post-recording analysis and does not replace it. Scores, findings and progress still come only from the Practice → Analysis pipeline.

## Layout
```
┌ Anchor Mode ─ [Start mic] [Start reading] [Reset] [Edit script]  Pace ━━●━ 148 WPM  ☐ Mirror ┐
│ ┌──────────────── Teleprompter (scrolls) ───────────────┐ ┌ VOLUME (relative) ──────────┐ │
│ │   Good evening ↘ ||  TONIGHT, the city council         │ │ ░░░░[■■■■■■]░░░●░  ↑ louder  │ │
│ │ ── city council voted|| to REBUILD the ── reading line │ ├ TONE (semitones, last 4 s) ─┤ │
│ │   harbour bridge ↘                                     │ │  ~~~╲__/~~~   lift on "time" │ │
│ └────────────────────────────────────────────────────────┘ ├ STATUS / privacy note ──────┤ │
│ ┌ Cue lane (next 8 s) ─│ [fall][pause][LOUDER] [enun] ───┐ ├ RUN SUMMARY (after a run) ──┤ │
│ Next: LOUDER on "Tonight," in 0.4 s                         │ Louder 2/3 · Pauses 4/5 …  │ │
│ Legend: A louder · a softer · ↗ rise · ↘ fall · ⋯ enunciate · || pause · ▢ landed · ▢ missed │
└──────────────────────────────────────────────────────────────────────────────────────────┘
```

## Legend and cue markup
| Cue | Markup | On screen (colour **and** shape, so it doesn't rely on colour alone) | Measured live? |
|---|---|---|---|
| Louder | `^word` | amber, larger, heavy weight | Yes: mean relative dB inside the target band |
| Softer | `_word` | blue, smaller, light weight | Yes: same check, lower band |
| Rising tone | `word/` | ↗ after the word | Yes: pitch change ≥ +1 st across the word and the word before it |
| Falling tone | `word\` | ↘ after the word | Yes: pitch change ≤ −1 st |
| Pause | `\|\|` | `\|\|` marker | Yes: at least 60% of frames silent during the pause slot |
| Enunciate | `*word*` | dotted underline | **No.** Cue only. Clarity isn't inferred live, and transcription confidence is not a pronunciation score. |

Every threshold is a provisional heuristic and lives in config.

## Where cues come from (in order of trust)
1. **The user's own markup.** The user edits the script directly.
2. **Suggested cues (rules):** `?` → rise, `.`/`!` → fall + pause, numbers and long words → enunciate, a strong opening word → louder. Suggestions never overwrite an explicit cue.
3. **Findings from the last attempt** (planned). Align the script words to the attempt's transcript with normalized sequence alignment. Then turn validated findings into cues on the matched word IDs:
   - trailing off → louder on the final words
   - monotone stretch → rise/fall cues
   - fast section → added pauses
   - filler cluster → pause in its place
   - Unmatched findings stay global. Cues are never placed on guessed positions.
4. **Reference-informed defaults** (planned):
   - target WPM = the reference's measured pace
   - cue density follows the reference's pause rate, pitch range and loudness range
   - This keeps the reference comparison, which is what sets the product apart, without implying anyone should copy another person's voice.

## Real-time signal path (all in the browser)
`getUserMedia` (AGC, noise suppression and echo cancellation off) → Web Audio `AnalyserNode`, 2048-sample frames at roughly display rate. Then:
- **Noise floor:** median dB over a 1 s quiet calibration.
- **Voiced:** dB is more than 10 dB above the noise floor.
- **Relative volume:** dB minus the rolling median of voiced frames. Same rule as `signals.py`; never presented as calibrated loudness.
- **Pitch:** normalized autocorrelation over 75–500 Hz, rejected when correlation < 0.75. Converted to semitones against the rolling median F0. Unvoiced frames are gaps, not zeros.
- **Pace v1:** the prompter scrolls at the target WPM and the speaker follows the highlight. Evaluation windows are tied to the scroll timing, so misalignment means a cue can't be judged. It does not count as a fail.
- **Pace v2** (planned): voice-follow scrolling, using either a streaming speech-to-text adapter (verify whether ElevenLabs offers real-time STT and what it costs) or a local word-onset detector.

Audio never leaves the browser in live mode, which means no WebRTC/TURN, no server streaming and no per-second API cost. An explicit **"Analyze this read"** action can hand a `MediaRecorder` blob to the normal runner for a full analysis.

## Streamlit and Databricks Apps integration
- Package the prototype as a **bidirectional custom component**: `streamlit.components.v1.declare_component("anchor_mode", path="ui/components/anchor_mode/build")`, using the Streamlit component protocol (`streamlit-component-lib`, or a minimal postMessage shim). Static assets only, so nothing else needs to run on the server.
  - **Python → component:** `tokens[]` (parsed and suggested **in Python** in `pipeline/cues.py` so there's one source of truth), `target_wpm` and `bands`, taken from config.
  - **Component → Python:** a `LiveRunSummary` (cue hits and misses, unjudged counts) and, only after an explicit user action, the recorded audio.
- `ui/anchor_mode.py` renders the view. It does no signal processing.
- **Databricks Apps checks (unverified, required before claiming support):**
  - the mic permission prompt works inside the component iframe (the iframe `allow` policy must include `microphone`)
  - the app is served over HTTPS, which `getUserMedia` requires
  - the workspace auth proxy doesn't strip the iframe policy
  - Chrome and Safari both work
  - Test on the real app URL.
- Fallback if the iframe mic is blocked: `st.audio_input` recording + a non-live prompter that scrolls only, with cue analysis after the run.

## Contracts (to add to `pipeline/schemas.py`, versioned)
- `Cue`: `token_index`, `word_id | null`, `kind` (loud/soft/rise/fall/enun/pause), `source` (user/rule/finding/reference), `finding_id | null`.
- `CueScript`: `script_hash`, `tokens[]`, `cues[]`, `target_wpm`, `cue_version`.
- `LiveRunSummary`: `script_hash`, `cue_version`, per-kind `{hit, miss, unjudged}`, `duration_s`, `heuristic: true`. It is **not** a Session and **not** stored by default.

## Accessibility
- Space toggles reading.
- The next cue is announced through `aria-live`.
- Cues are shown by shape and size, not only by colour.
- Contrast meets WCAG AA.
- Mirror mode is available for beam-splitter glass.
- Plain text is rendered with `textContent` (script text is escaped).
- Planned: honour `prefers-reduced-motion` with line-step scrolling.

## Tests
- Python cue parser and suggestion rules: an unmarked script gets the expected cues, explicit cues are preserved, and the result is deterministic.
- JS pitch detector against synthetic 110/220/330 Hz tones (Node), plus silence/noise returning null.
- Cue evaluation with synthetic frame streams: loud in the band counts as a hit, mostly silent pause slots count as a hit, and missing voiced data stays *unjudged*, not a miss.
- Findings → cues: only validated word IDs, and unmatched findings stay global.
- Manual: Chrome and Safari, local and on the Databricks URL, with a headset and with a laptop mic.

## Milestones
| # | Deliverable | Gate |
|---|---|---|
| A | Standalone prototype (done, unverified with a real mic in this repo) | — |
| B | `pipeline/cues.py` + schemas + Streamlit component wrapper | After Gate 3 |
| C | Findings → cues from the last attempt; reference-derived target WPM | After B |
| D | Databricks Apps mic/iframe verification on the real URL | Gate 5 |
| E | Voice-follow scrolling (streaming STT or onset detector) | Gate 6 |
