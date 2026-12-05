# Demo video: design outline and plan

**Status:** design only. Nothing is recorded or rendered yet. The product isn't built, so every number below is a `[placeholder]` to fill in from real attempts once Gates 1–3 pass. See `ARCHITECTURE.md` §06.

## 1. Goal and audience
- **Goal:** within 2–3 minutes, show that Articulate turns one recording into concrete, evidence-backed changes, and that a second attempt measurably improves against the same reference.
- **Primary audience:** TikTok viewers (students, interview candidates, founders).
- **Secondary audience:** hackathon judges and sponsors (16:9 cut).
- **One-line takeaway:** *"Pick a speaker who inspires you, record yourself, and see exactly what to change."*

## 2. Format
| Spec | Value |
|---|---|
| Aspect / resolution | 9:16, 1080×1920, 30 fps (master); 16:9 1920×1080 re-cut for judges |
| Length | 2:15–2:45 target (hard cap 3:00) |
| Pacing | A visual change every 2–4 s; the hook lands in the first 2 s |
| Captions | Burned in, 5–7 words per card, high contrast, kept above the bottom 20% of the frame |
| Safe zones | Keep key UI out of the bottom ~20% and the right ~110 px (TikTok's buttons) |
| Audio | Your own voiceover (preferred) or recorded live; music at −20 dB under the voice; real app audio during playback moments |
| Style | Dark, restrained lavender palette matching the app UI (§04 UI contract) |

## 3. Story arc
**Hook → Problem → Try it → Insight → Fix → Retry → Proof → Trust → What's next → CTA**

## 4. Beat sheet
| # | Time | Beat | Voiceover (draft) | On screen | Shot type | Needs (build dependency) |
|---|---|---|---|---|---|---|
| 1 | 0:00–0:04 | Hook | "I said 'um' [N] times in a one-minute interview answer." | Face to camera; the filler count pops up | Face cam + text pop | Real filler count (Gate 1–2) |
| 2 | 0:04–0:14 | Problem + product | "So I compared myself to a speaker I admire, with Articulate." | Logo, tagline, 5 dimension chips | Motion graphics | — |
| 3 | 0:14–0:22 | Who it's for | "Interviews, pitches, talks: anyone who presents." | 4 audience cards | Motion graphics | — |
| 4 | 0:22–0:40 | Practice | "Upload your reference once, record yourself, hit analyze." | Practice view: reference upload, mic recording, Analyze | Screen recording, sped up 2× | Practice view + mic (Gate 3) |
| 5 | 0:40–0:50 | Pipeline | "Both clips go through the exact same pipeline." | Stage progress ticking | Screen recording | Runner progress UI (Gate 3) |
| 6 | 0:50–1:02 | Score | "Delivery similarity: [S1]. Coverage [C]%." | Score + coverage, zoom in | Screen + zoom | Compare (Gate 2) |
| 7 | 1:02–1:15 | Breakdown | "Pace was close, but I paused less and used more fillers." | Dimension rows, you vs. reference | Screen + zoom | Analysis view |
| 8 | 1:15–1:30 | Fixes | "Three fixes, each with evidence." | Fix cards with timestamps | Screen + highlight | Coach (Gate 2) |
| 9 | 1:30–1:45 | Timeline | "Tap a filler and it jumps to that moment." | Tap a filler; the player seeks and plays the real audio | Screen + tap overlay | Timeline view (Gate 3) |
| 10 | 1:45–1:55 | Charts | "This flat stretch? That's where I went monotone." | Pitch / loudness / pace on one time axis, flat region boxed | Screen + annotation | Signals + charts |
| 11 | 1:55–2:05 | Retry | "Attempt two, same reference." | Recording attempt 2 | Split: face + screen | Retry flow |
| 12 | 2:05–2:20 | Proof | "[S1] to [S2]. Fewer fillers, more pauses." | Progress view: before/after, raw metric changes | Screen + counter | Progress view |
| 13 | 2:20–2:30 | Trust | "It measures technique, not intelligence or confidence. Missing data is shown, never invented." | Statement cards | Motion graphics | — |
| 14 | 2:30–2:38 | What's next | "Next: Anchor Mode, a teleprompter that cues volume and tone live." | Anchor Mode mockup (`docs/anchor-mode.md`), labelled *coming soon* | Mockup still/animation | Design only |
| 15 | 2:38–2:45 | CTA | "Speak like the people who inspire you. Follow the build." | Logo, tagline, follow button | Motion graphics | — |

**Alternative hooks** (A/B test the first 3 s):
- *"This app told me exactly why I sound nervous in interviews."* Avoid this wording if it implies we measure confidence; we don't.
- *"I compared my voice to [reference] and the difference was [X]."*
- *"Your pauses matter more than your words. Here's proof."*

## 5. Visual design system for the video
- **Palette:** background #14121c, surface #1f1b2e, lavender #b8a6ff, accent #7c6cf0, text #ece9f7, warning/filler #ffb86b, good #7ee0b5.
- **Type:** one geometric sans in heavy weight for hooks and medium weight for captions; numbers always large.
- **Motion:** fast ease-out slide/fade (≈0.4 s), counters for scores, a ripple to show taps, slow zooms (≤1.2×) on key numbers.
- **Screen capture:** a narrow browser window (~450 px wide) so Streamlit reads as vertical, or crop/pan a desktop capture.
- **Face cam:** a picture-in-picture bubble in the top third during beats 1, 11 and 12.
- **Labels:** state the score as "similarity to reference delivery (heuristic)", never "quality".

## 6. Production plan
| Phase | Tasks | When |
|---|---|---|
| Pre-production (now) | Finalize this beat sheet; choose the hook; pick a **consented or licensed** reference speaker; write a 45–60 s interview answer prompt; storyboard thumbnails for each beat | Now |
| Asset prep | Logo/wordmark, motion-graphic templates (chips, statement cards, CTA), caption style, music track (royalty-free) | Parallel to Gates 1–2 |
| Capture | Real attempt 1 (natural, unscripted), real attempt 2 after reading the fixes; screen recordings of each view; face cam; voiceover recorded last, with the real numbers | After Gate 3 |
| Edit | Assemble the beats, burn in captions, zoom on numbers, mix the audio | After capture |
| Review | Accuracy checklist (below), test on a phone at 50% volume and on mute, get feedback from 2–3 people | Before posting |
| Variants | 16:9 judge cut; 30–45 s short cut (beats 1, 6, 9, 12, 15) | After master |

**Capture checklist:**
- Quiet room and an external mic if available (audio quality affects the metrics).
- Same mic for both attempts.
- Close notifications and browser tabs with private data.
- Use a test profile with no other sessions.

## 7. Accuracy and compliance checklist
- [ ] Every score, metric and timestamp on screen matches the app's real output for that attempt.
- [ ] Both attempts use the same reference and the same analysis/score versions (as the Progress view shows).
- [ ] No staged or invented improvement. If attempt 2 doesn't improve, show the honest result or re-record genuinely.
- [ ] No claims about confidence, emotion, intelligence or charisma.
- [ ] The reference clip is consented or licensed; no famous speaker's clip without rights.
- [ ] No API keys, private transcripts or other people's recordings visible.
- [ ] Anchor Mode is labelled "coming soon" unless it is built and tested.
- [ ] Captions are proofread; the music is licensed.

## 8. Open decisions (owner)
1. Hook choice (see the alternatives above).
2. Reference speaker: who is it, and do you have consent or a licence?
3. Voiceover: your own voice (recommended for authenticity) or a professional voice.
4. Whether to include the Anchor Mode teaser.
5. Posting account and caption/hashtags; whether judges need the 16:9 cut and by what date.
