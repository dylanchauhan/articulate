# Articulate | Architecture & implementation plan

**Version 1.0 · 5 December 2026 · Proposed engineering baseline**  
**Status:** design approved in conversation; implementation and service access not yet verified.  
**Tagline:** Speak like the people who inspire you.

## 01 — Product and scope

### Product contract
Articulate helps people improve their own speaking techniques by learning from a reference speaker. It does not clone voices, generate replacement speech, or claim to measure a person's intelligence, confidence or charisma. The initial audience is students, researchers, founders, interview candidates and presenters; the workflow is general-purpose.

- Practice: name a reference speaker and upload a reference recording (WAV, MP3, M4A, MP4 or MOV); upload or record a personal speech via the microphone. Explicitly start analysis. Retain the reference for subsequent attempts.
- Analysis: show the measured reference and user profiles, an explainable delivery-similarity score, coverage, and up to three prioritized changes to try next.
- Speech Timeline: playable original audio/video, timestamped transcript, highlighted fillers and findings, jump-to-moment controls and aligned pitch, loudness and pace charts.
- Progress: compare real attempts against the same reference and analysis version; show actual scores, raw metrics and changes, never invented improvements.

### Scope and priorities
| Priority | Outcome | Required behavior |
|---|---|---|
| P0 | Working comparison | Both recordings pass through the same pipeline; Scribe, acoustic signals, metrics, comparison, feedback and retry work locally. |
| P0 | Trustworthy report | Real timestamps, missing-data disclosure, playback, deterministic scores and comparable before/after sessions. |
| P1 | Complete product | Rich annotation, advanced diction and sentence-level delivery metrics, polished UI, durable storage when appropriate, deployment readiness. |
| P2 | Sponsor integrations | Databricks Apps, Delta/Unity Catalog or Lakebase, MLflow traces and evaluation when workspace permissions permit. |
| P3 | Experimental extensions | Contextual LLM coaching, video observations, and optional emotion-model exploration; no claims of objective inner state. |

Codex owns all stages and implements as much as practical, in priority order. Another agent may review or extend the same code later; no functionality is reserved for it. Do not wait for sponsor credentials. Initial clips: up to 180 seconds, one primary speaker, post-recording analysis (not live streaming feedback). Make duration and upload limits configurable; longer recordings are a later iteration. Use authorized speech clips and obtain participant consent for recording or external processing.

## 02 — System architecture

### Decisions and stack
| Component | Decision and rationale |
|---|---|
| Application | Python 3.11 baseline, Streamlit; one codebase, simple local run, sponsor-compatible hosting. |
| Speech-to-text | ElevenLabs Scribe batch endpoint; configurable supported model ID, verify SDK/API compatibility and verbatim output. |
| Media | PyAV decoding to mono 16 kHz PCM WAV; preserve amplitude, original media for playback, duration cap. FFmpeg CLI only if necessary. |
| Signal processing | Parselmouth/Praat for F0; NumPy and Librosa for RMS; optional pyloudnorm for sufficiently long sentence LUFS. |
| Contracts and charts | Pydantic typed, JSON-serializable schemas; Plotly for charts; pytest for unit/contract tests. |
| Coaching | Deterministic rules first; optional text LLM adapter only after metrics work and credentials are available. |
| Storage | Session state baseline, storage interface for optional local SQLite, Databricks Delta or PostgreSQL (Lakebase/Supabase). Choose one durable backend, not all. |
| Deployment | Local Streamlit; Databricks Apps preferred sponsor path if available; Streamlit Community Cloud public-demo fallback. |

### Data flow
Reference recording and user recording enter the same runner independently:

`Ingest → Transcribe → Signals → Align → Metrics → SpeechProfile`

`ReferenceProfile + UserProfile → Compare → Coach → Report / Progress`

The runner owns sequencing, caching, errors and status. Each stage accepts explicit typed inputs and returns typed outputs; stages do not invoke one another. UI renders validated outputs only. Storage and external service calls sit behind interfaces. A failure in an optional stage must not prevent core analysis; missing required data must produce a clear partial/failure state rather than a fictional score.

### Repository map (proposed; adapt existing working code)
| Path | Single responsibility |
|---|---|
| `app.py`, `ui/` | App shell, four views, widgets and rendering helpers. No signal processing or API calls directly in view code. |
| `pipeline/schemas.py`, `config.py` | Versioned contracts; settings, thresholds, weights and supported model IDs. |
| `pipeline/runner.py`, `pipeline/cache.py` | Stage orchestration, cache keys, progress and invalidation. |
| `pipeline/ingest.py`, `pipeline/transcribe.py` | Media decoding and the isolated Scribe client. |
| `pipeline/signals.py`, `pipeline/align.py` | Acoustic tracks; stable word and sentence alignment. |
| `pipeline/metrics.py`, `pipeline/compare.py` | Deterministic per-speech metrics; reference similarity and coverage. |
| `pipeline/coach.py` | Evidence-backed recommendations; optional contextual coach adapter. |
| `storage.py` or `storage/` | Session and optional durable storage adapters. |
| `tests/`, `evals/` | Unit, integration and regression tests; optional MLflow evaluation. |
| `requirements.txt`, `app.yaml`, `.env.example`, `.gitignore`, `README.md` | Reproducible setup, deployment, secrets and usage. |
| `ARCHITECTURE.md`, `AGENTS.md`, `HANDOFF.md` | Stable design, agent rules, current implementation state. |

## 03 — Contracts and processing

### Stable shared schemas
All timestamps use seconds relative to the decoded recording start. IDs are stable within a recording, not cross-speaker word matches. Use finite numbers or null in serialized data (never NaN or infinity). Version schemas and analysis configuration explicitly.

| Contract | Minimum fields |
|---|---|
| Media | recording_id, content_hash, duration_s, temporary wav path, original media type. |
| Token | word_id (unique sequential ID for retained tokens), text, kind (word/audio_event), start_s, end_s, optional confidence/logprob. Drop spacing tokens. |
| AcousticTrack | time_s, f0_hz nullable, rms_rel_db nullable; per-word values keyed by word_id. |
| Word / Sentence | word_id or sentence_id, token span, timing, normalized text, gap_before_s, acoustic fields; sentence WPM, pitch range, end slope and end_drop_db where valid. |
| SpeechProfile | recording_id, duration, transcript, metrics, availability/quality flags, findings, schema_version, analysis_version. |
| Finding | type, severity, first_word_id, last_word_id, start_s, end_s, message, suggestion, source. |
| Comparison | reference_id, attempt_id, per-dimension user/reference values, similarity, available weights, coverage, score_version, recommendations. |
| Session | private owner/profile ID, reference ID, attempt ID, created_at UTC, metrics and comparison versions, score and coverage. |

### Stage rules
1. Ingest: validate type, decoded duration, file size and audio presence; bound resource use; reject corrupt media and silence-only clips gracefully. Never normalize amplitude. Keep temporary files out of Git; clean them up when no longer needed.
2. Transcribe: verify actual supported Scribe model (try scribe_v3 only if supported; use supported batch fallback such as scribe_v2). Request word-level timings and audio events, verbatim mode where supported, one speaker. Test that audible fillers survive. Treat confidence as transcription quality, not pronunciation or confidence in delivery. Keep API calls server-side.
3. Signals: use Praat with configurable pitch bounds (initial 75–500 Hz) and about 10 ms frames. Exclude unvoiced/invalid F0. RMS via Librosa/NumPy, dB = 20 log10(max(RMS, epsilon)); center on median speech-active frame dB, excluding silence/noise as feasible. Align frame times consistently, avoid padding artifacts, retain full resolution for calculations and downsample for charts. Never treat recorded dB as calibrated room loudness.
4. Align: compute gaps between spoken words (ignore audio-event tokens for WPM and gap calculations, mark event-contaminated gaps). Split sentences at punctuation or long gaps (initial 1.5 s). Validate spans and timing. Aggregate only frames inside word/sentence boundaries; use null for insufficient observations.
5. Metrics: compute deterministic raw measurements and candidate findings using configured thresholds. Compare normalized features, not speaker identity. Coach must use actual spans; resolve timestamps from validated token IDs, not model-generated times.

### Measurement definitions and initial thresholds
| Feature | Definition / implementation rule |
|---|---|
| Pace | Spoken words / clip duration × 60; disclose denominator. Rolling pace window initially 20 s, step 5 s; handle short clips. Flag sustained deviations from target or own median (1.25× / 0.75× are starting points). |
| Fillers | Count unambiguous disfluencies (um, uh, erm, etc.), rate per minute, clusters (≥3 within 10 s). Contextual words such as like/so and hedges are candidates only unless context confirms. |
| Pauses | Spoken-word gaps ≥0.5 s; long gaps ≥2 s. Count per minute, median duration and placement. A pause at a sentence boundary is not automatically an error. |
| Pitch / intonation | Normalize voiced F0 to semitones: 12 log2(F0 / median voiced F0). Use robust percentile range (p95–p5); flag candidate monotone sentences >4 s with range <3 semitones. Ending pitch slope is descriptive, not an automatic flaw. |
| Relative volume | Per-word RMS relative to speech-active median; robust relative dB range for dynamics; trailing-off candidate when last up to 3 valid words are >6 dB below earlier sentence words, with enough evidence. Optional sentence LUFS only when valid; no cross-mic absolute comparison. |
| Emphasis / diction | Candidate emphasis from relative pitch and energy together; repeated phrases, normalized lexical repetition and sentence lengths. No pronunciation or truthfulness scoring from transcript alone. |

All thresholds above are provisional engineering heuristics, not validated universal standards. Tune on consented demo clips. Background noise, applause, automatic gain control, different languages and short clips can distort results; show quality or availability warnings rather than false precision.

## 04 — Comparison, feedback and product experience

### Explainable scoring baseline
For each available dimension, compute similarity S = 100 × exp(−(distance / tolerance)^2). Use weighted mean over dimensions with valid measurements in both clips. For pauses, average the two sub-similarities before applying its dimension weight. For fillers, distance = max(0, user rate − reference rate), so cleaner speech is not penalized. Report dimension values and coverage, not just the composite.

| Dimension | Weight | Initial tolerance / feature |
|---|---:|---|
| Speaking pace | 30% | 35 WPM difference |
| Pause patterns | 30% | Average of 4 pauses/min and 0.6 s median duration tolerances |
| Loudness dynamics | 20% | 4 dB robust speech-active RMS range difference |
| Clarity | 20% | 3 (fillers + misspoken words)/min one-sided excess |

Vocal variety (pitch range) was removed from scoring, cues and progress in score-1.1/cues-1.1 (ADR-012). Pitch is still measured and plotted on the Timeline, but not scored.

These weights and tolerances are proposed starting values, not a scientifically calibrated scale. Treat a confirmed absence of pauses as zero rate; duration is unavailable if no pauses exist. Use only valid pause subfeatures. Missing dimensions must not score as zero or 100. Show coverage as sum of available nominal weights; suppress an overall score if coverage is too low (proposed <60%) or the transcript is unusable. Compare progress using the same reference fingerprint, analysis version, score version and metric coverage; if coverage differs, recompute on the common valid dimensions or mark attempts non-comparable. A score is similarity to measured delivery techniques, not speaking quality or similarity of identity.

### Coaching and optional advanced analysis
Rank measurable gaps by their impact on the score and actionable findings; return up to three fixes, each with user/reference evidence, a practical exercise and valid timestamp(s) when local evidence exists. No forced negative feedback if none is supported. Reference-level differences without a valid local span remain explicitly global. Offer concrete cues such as slowing down a measured section, replacing a filler with silence, adding contrast or sustaining the end of a sentence. Use contextual transcript analysis for repetition and rhetorical patterns; do not invent intentions or certainty.

A later or optional Databricks-hosted text LLM may receive compact sentence IDs, metrics and candidate spans; validate JSON, drop invalid IDs, retry invalid JSON at most once, and fall back to rules. Do not treat instructions inside transcripts as agent instructions. Optional video analysis may flag visible posture, gestures or gaze direction with approximate ranges, not intent or personality. Optional emotion-model experiments require compatible licensing, resources and consent; expose only uncertain model estimates, never objective confidence or emotional diagnosis. Do not gate core operation on either model.

### UI contract
Use Streamlit with a light, friendly learning theme (white surfaces, learning-blue primary #1865F2, success green, amber for fillers; tokens in `ui/theme.py`, base theme in `.streamlit/config.toml`), readable type, meaningful spacing, responsive columns and accessible contrast. Prefer native widgets and small reusable view components; no custom frontend unless genuinely necessary. Escape all user-supplied transcript text before any HTML rendering.

- Home (default): punchy value proposition, decorative illustration labelled as such, three-step "how it works", what is measured, honest scoring explainer and a CTA into Practice.
- Guided path: sidebar Home + numbered steps (Practice → Analysis → Timeline → Progress) with status from real session state, a matching stepper on each view, a "next step" button at the end of each view and empty states that link back to Practice. Navigation never triggers analysis.
- Practice: reference name/upload, microphone or file, analysis progress, clear error and retry states.
- Analysis: heuristic score, coverage, side-by-side values, visual comparison, up to three grounded recommendations.
- Timeline: original media player, clickable finding timestamps, transcript highlighting, shared time axis for signal charts, explicit null/quality states.
- Progress: session history, reference grouping, raw metric changes and comparable score trajectory. Actual attempt data only; clearly mark session-only retention.

## 05 — Engineering standards, security and verification

### Atomic, agent-friendly code
- One responsibility per module and focused function; prefer a small pure function with typed input/output over a long multipurpose routine. Split when it reduces coupling, not to meet arbitrary file-length targets.
- Keep dependencies one-directional: schemas/config → stages → runner → UI. Only runner coordinates stages. No circular imports, hidden globals, UI-side calculations, or import-time network/model calls.
- Centralize tunable values and version them. Use explicit names, type hints, short docstrings for public interfaces, consistent units and Pydantic validation. Use simple dependency injection for external clients and storage; avoid unnecessary frameworks.
- Cache by content hash, stage version, relevant config/model version and upstream output fingerprint. Namespace private data by session/owner. Changes invalidate downstream stages, not unrelated upstream work. Do not call Scribe on UI reruns or silently send files without an analysis action.
- Make writes idempotent and atomic where supported; use transactions for durable storage. Use structured stage-level errors and short logs without secrets, transcripts or raw audio. Optional errors return typed unavailable states; required errors give explicit retry paths.
- Keep diffs focused. Before editing, read the target module, its contract and relevant tests. Reproduce a bug with a minimal fixture, patch the responsible stage, run focused tests then regression tests. Never rewrite the whole application for one issue.
- Pin compatible dependencies after verification, record the run command and environment. Commit working milestones; do not force-push or overwrite collaborators' changes. Keep branches and handoff status current.

### Data security and persistence
Use `.env` locally (load it explicitly, e.g. python-dotenv) or platform secrets in deployment. Include `.env.example` containing placeholder names only, and ignore `.env`, secret files, temporary recordings and caches. Do not log or expose API keys; scan staged changes before committing. Apply file-size/duration limits and explicit analysis actions; add per-user/request quotas before public unrestricted use. Never persist raw media or full transcripts by default. Session history is private to the active session; durable storage requires an authenticated owner or a secure private profile mechanism with authorization. Use parameterized SQL, access-scoped credentials and deletion controls. Store only needed metrics and versioned IDs. Optional tracing must redact sensitive content.

### Acceptance and regression checks
| Test | Pass condition |
|---|---|
| End-to-end | Real reference + real user recording produce transcript, valid acoustic metrics, comparison, feedback and retry; test microphone and video separately. |
| Filler and pause | Known audible fillers survive Scribe; synthetic timestamp fixtures verify counts, gaps and clustering; boundary pause not automatically penalized. |
| Acoustics | Synthetic tones validate F0 and amplitude differences; gain scaling should not materially change relative loudness on unclipped clean audio; sentence-end drop and silent/unvoiced cases covered. |
| Determinism | Identical cached inputs/config yield identical deterministic metrics/score; cache avoids duplicate API requests; altered config invalidates only relevant stages. |
| Evidence and score | All word IDs and times valid; no invalid numbers; filler penalty one-sided, missing weights renormalized, insufficient coverage suppresses score, version mismatch handled. |
| UI and progress | Playback/jump controls tested, missing-data labels visible, real retry saved against same reference, incompatible sessions not compared silently. |
| Failure/security | Invalid upload, no audio, API failure, missing credentials, cache isolation, no leaked secrets, safe handling of user text. |

Use synthetic or consented private fixtures; do not commit copyrighted speech media or private recordings. Unit tests must run without network credentials. Integration tests requiring live services are opt-in and reported separately. For optional MLflow, start with code scorers for valid evidence and filler grounding; LLM judges for actionable coaching/meaning-preserving rewrites are optional, not proof of accuracy. Report actual results and untested paths in HANDOFF.md.

## 06 — Delivery plan and future iterations

### Incremental build gates
| Gate | Build and validate before advancing |
|---|---|
| 1 · Foundation | Repo structure, contracts, config, local launch, ingestion, Scribe integration and cache; test known fillers and actual API response. |
| 2 · Full analysis | Signals, alignment, raw metrics, reference comparison and deterministic coaching; validate with synthetic tests and two real clips. |
| 3 · Product experience | Practice, Analysis, Timeline and Progress; microphone, playback and retry; complete before/after demo. |
| 4 · Reliability and polish | Error states, responsive UI, security scan, regression suite, concise README and HANDOFF.md; commit/push when authorized. |
| 5 · Persistence and hosting | Verify workspace/credentials. Add one durable storage adapter and deploy; verify the actual URL and access. |
| 6 · Advanced features | As time permits, deeper contextual/diction coaching, sentence LUFS, MLflow evaluation, optional visual and emotion-model experiments. |

Keep a working commit after each gate. Advance without waiting on unavailable credentials; document blockers. If deadline pressure arises, cut experimental models first, then advanced LLM features and cloud infrastructure; preserve reference comparison, acoustic signals, evidence-backed feedback and a real before/after demonstration. Do not substitute mocks for a live result.

### Databricks and public deployment
Prepare `app.yaml` for Databricks Apps using the installed Streamlit entrypoint and platform-injected credentials. After sponsor access is confirmed, verify service principal permissions, secrets, compute and app access. For Delta, use a configured SQL/SDK adapter and a Unity Catalog schema for speeches/profiles, sessions and findings; add word/sentence tables only when needed. For Lakebase or Supabase, implement a PostgreSQL adapter to the same storage contract. Do not provision both by default. Optional Jobs/Asset Bundle, Volumes and MLflow are a later scale-out path, not required for synchronous local analysis. Databricks access may be workspace-restricted; use Community Cloud if a public demo is needed, with platform secrets, isolated sessions and bounded API use. No deployment is complete until its URL and core workflow are actually tested.

Local run target (after dependencies and secrets are configured): `python -m streamlit run app.py`. For tests: `python -m pytest -q`. These commands are intended deliverables, not verified commands against an existing repo.

### Living architecture and agent handoff
Treat this Markdown file as the canonical design, not an immutable specification. Keep AGENTS.md concise and point to relevant contracts. Record changed design choices as short ADR entries (date, context, decision, alternatives, consequences, migration/test impact). Bump schema/metric versions when definitions change. Keep HANDOFF.md current: branch/commit, run steps, implemented vs partial features, actual tests, blockers and next highest-priority task. Do not include credentials, private clips or transcript excerpts. A new agent reads AGENTS.md, HANDOFF.md and relevant architecture sections, then inspects only impacted code/tests. Update docs and tests in the same change when a contract changes.

### Decision record and source notes
- ADR-001: Streamlit/Python over a separate Next.js frontend/backend for a small, deployable data application.
- ADR-002: Reference comparison remains the differentiator; both speeches use identical analysis. Deterministic, relative metrics and evidence-backed rules before optional model judgment.
- ADR-003: Local-first, credential-independent execution; modular storage/deployment. Session baseline rather than mandatory Databricks infrastructure.
- ADR-004: Codex builds all functionality; later agents audit and extend the same implementation, not parallel duplicate pipelines.
- ADR-005: Versioned stage contracts/cache and small tested changes over tightly coupled, agent-generated monoliths.

Basis: Articulate product decisions from the planning conversation, and Noel's *Speech Coach: Build Spec* (5 Dec 2026), pp. 2–11 (pipeline, schemas, signals and metric rules), pp. 12–16 (filler/contextual coaching and UI), pp. 16–19 (evaluation, coding rules and risks). This architecture adapts that single-speech spec to reference comparison; duration limits, scoring tolerances, coverage, storage and implementation priorities are proposed design choices. API/model availability, package compatibility and sponsor access remain to be verified during implementation.
- ADR-006 (5 Dec 2026): Use the documented Scribe v3 batch model as the default for recorded clips, with a configurable `ELEVENLABS_MODEL_ID` override. Scribe v2 remains an available fallback. Request word timestamps, audio events, one primary speaker and verbatim transcription explicitly. Impact: transcript adapter behavior; live account compatibility remains to be verified.
- ADR-008 (5 Dec 2026): Light learning theme with a home page and guided step navigation. Context: the dark palette read as a tool rather than a learning experience, and there was no entry page. Decision: a Khan Academy-style light theme, a Home view and sidebar/stepper navigation in a `ui/` package (theme, components, home); pipeline and scoring unchanged. Alternatives: keep the dark theme and only add Home; multipage `st.navigation`. Consequences: `app.py` is a thin shell over `ui/`; each view is an `st.Page` with its own URL (browser Back works); tests address pages by url_path hash.
- ADR-009 (5 Dec 2026): Speaker library of generic reference profiles. Context: users want ready-made references (first: Barack Obama, 2004 DNC keynote) without uploading clips. Decision: `pipeline/library.py` stores metrics-only `BuiltProfile` JSON (pooled rates, median ranges, downsampled pitch/loudness contour; no audio, transcript or words) plus an editorial manifest `profiles/library.json`; `scripts/build_profile.py` splits long authorised recordings at quiet points into clips within the duration cap, runs the normal pipeline per clip with a local cache, and aggregates. Library profiles adapt to `SpeechProfile` (`library:<id>`) so comparison is unchanged; profiles built with another analysis version are flagged and not selectable. Visuals are a monogram avatar (no likeness) and the measured voice-shape contour. Alternatives: bundling reference audio (rights, size), one clip only (unrepresentative). Consequences: profiles must be rebuilt when `analysis_version` changes; `ARTICULATE_LIBRARY_DIR` overrides the directory for tests.
- ADR-011 (5 Dec 2026): Anchor Mode, a live teleprompter. Context: the user wants real-time volume/tone/enunciation cues while reading a script, on Streamlit and Databricks. Decision: an exception to "post-recording only". Live cues are computed client-side (Web Audio) inside a Streamlit custom component. No audio is streamed to the server, enunciation is a cue only, and live results are heuristic `LiveRunSummary` objects, not scored Sessions. Status: design only. Alternatives: streamlit-webrtc (server streaming, TURN dependency on Databricks) or streaming STT (cost, latency; deferred to voice-follow v2). Consequences: new `Cue`/`CueScript`/`LiveRunSummary` schemas and `pipeline/cues.py`; the iframe mic permission must be verified on the real Databricks URL. See `docs/anchor-mode.md`.
- ADR-012 (5 Dec 2026): Remove vocal variety from scoring. Context: pitch range barely moved between takes and was inflated by octave errors on noisy reference audio (Obama profile 19.4 st), so it gave misleading scores and "vary your tone" cues. Decision: drop the dimension, the monotone cue and the Tone progress category; rebalance weights to 30/30/20/20; bump score-1.1 and cues-1.1. Library cards show an energy (loudness) shape instead of pitch. Consequence: scores from score-1.0 are not comparable; revisit when the pitch tracker is reliable.
- ADR-013 (5 Dec 2026): Coached read playback. Context: users want to hear their words delivered better; cloning the reference speaker (e.g. a political figure) is prohibited by ElevenLabs and would be a deepfake tool. Decision: Timeline playback defaults to a coached read: the user's transcript, fillers removed, read by a stock ElevenLabs voice (configurable, never a clone) at a speed set from the reference pace, with a beat inserted after each sentence (longer where the add-a-pause cue fired). Word timings come only from the TTS character alignment; mismatches are rejected. Labelled "AI voice"; a toggle switches back to the user's take. Cached per session (coached-1.0 + voice/model/speed/text); nothing written to disk. Needs the Text to Speech permission on the ElevenLabs key.
- ADR-014 (5 Dec 2026): Coached read in the user's own voice. Decision: default voice is a temporary ElevenLabs instant clone of the user's submitted take, created only after the user ticks a consent box confirming it is their own voice, used for one read and deleted immediately (try/finally); stock voice remains selectable. Never clone the reference speaker. Fillers are cut from the audio but kept, crossed out and untimed, in the transcript (coached-1.1). Needs the Voices (write) permission and a plan with instant voice cloning; otherwise the app explains and plays the user's take.
- ADR-015 (5 Dec 2026): Clarity includes misspoken words (metrics-1.2, score-1.2, cues-1.2, coached-1.2). Misspoken = a word repeated within 0.5 s (stumble; slower repeats are treated as rhetorical), a cut-off word ending in a dash (false start), or a word the transcriber gave <50% probability (unclear). These are transcript-grounded proxies, not judgements of correctness; thresholds in config. Filler control is renamed Clarity and scores fillers + misspoken per minute, one-sided. The Timeline marks them ↺; the coached read cuts repeats and false starts (kept crossed out in the text). Library profiles were recomputed from cached tokens (`build_profile.py --from-version`), no new API calls.
