# TikTok demo video: design outline and plan

**Status:** design only. Nothing is recorded yet. The product isn't built, so every number is a `[placeholder]` to fill in from real attempts after Gate 3 (`ARCHITECTURE.md` §06).

## 1. Concept
**Working title:** *"I compared my interview answer to a speaker I admire. The app showed me exactly what to fix."*
- **Format:** a first-person creator story. Talking head plus TikTok **Green Screen** over screen recordings of the app. It should feel like a personal experiment, not an ad.
- **Takeaway:** pick someone who inspires you, record yourself, and see exactly what to change.
- **Audience:** students, interview candidates, founders, anyone who presents (#speakingtips, #interviewtips, #buildinpublic).

## 2. TikTok specs
| Spec | Value |
|---|---|
| Canvas | 9:16, 1080×1920, 30 fps, H.264, filmed vertically on a phone |
| Length | **Master 2:15–2:45**; cut-downs of 45 s and 15 s (§8) |
| Safe zone | Keep text and key UI inside **x 60–940, y 160–1480**. TikTok covers the top ~150 px (tabs), the bottom ~420 px (caption, username, sound) and the right ~140 px (like/comment/share buttons). |
| Captions | Burned in (bold, white on a dark rounded box, 4–6 words per card) **and** TikTok auto-captions on for accessibility and search |
| Audio | Your own voice. Music ≤ −20 dB under the voice, from TikTok's **Commercial Music Library** if posting from a business or brand account. Real app audio during playback moments. |
| Cover | A frame with large text "35 → [S2]?" plus your face; set it as the cover in the post editor |

## 3. Retention structure
- **0–1 s:** visual, spoken and on-screen text hook together. No logo intro.
- **1–3 s:** an **open loop**, a promise paid off at the end ("watch my score on attempt 2").
- **A pattern interrupt every 3–5 s:** a cut, zoom, tap ripple, text pop or camera switch.
- **Story beats:** problem → experiment → surprising finding → fix → retry → reveal.
- **Mid-video re-hook at about 1:20:** "but the timeline is where it gets wild."
- **Payoff:** the attempt 2 reveal at about 2:05, with the counter animated.
- **Loopable ending:** the last line leads back into the first ("…so, how many ums did *you* say?").

## 4. Beat-by-beat script
Read it as: time | **say** (draft, creator voice) | on-screen text | shot / TikTok feature | edit notes | needs from the build.

| # | Time | Say | On-screen text | Shot / feature | Edit | Needs |
|---|---|---|---|---|---|---|
| 1 | 0:00–0:03 | "I said 'um' **[N]** times in one interview answer." | "[N] ums in 60 s 😬" | Face, close-up, phone selfie | Punch-in zoom on "[N]" | Real filler count |
| 2 | 0:03–0:08 | "So I compared myself to a speaker I actually admire. Stay for attempt two." | "Me vs. a speaker I admire" | Face → split screen | Whoosh transition | — |
| 3 | 0:08–0:18 | "This is Articulate. It measures pace, pauses, pitch, volume and fillers, and compares them to your reference." | 5 chips pop in | Green Screen: app home | Chips pop one by one on the beat | App shell |
| 4 | 0:18–0:35 | "Upload your reference once. Record yourself in the browser. Hit analyze." | "Step 1: reference / Step 2: you" | Green Screen: Practice view (2× speed) | Tap ripples on buttons | Practice view + mic |
| 5 | 0:35–0:48 | "My similarity score… **[S1]**. Oof." | "[S1]/100 (similarity, not 'quality')" | Screen: score, then cut to face reaction | Counter animation; react shot | Compare + Analysis |
| 6 | 0:48–1:05 | "My pace was fine. But I paused way less than them, and the fillers…" | "Pauses: [x] vs [y]/min" | Screen: breakdown rows | Zoom on each row | Breakdown |
| 7 | 1:05–1:20 | "It gave me three fixes, with receipts." | "Fix 1 / 2 / 3" | Screen: fix cards | Cards slide in; highlight timestamps | Coach |
| 8 | 1:20–1:38 | **Re-hook:** "But the timeline is where it gets wild. Tap a filler, and it jumps to the exact moment." | "Tap → jumps to 0:[ss]" | Screen: Timeline, real audio plays | Let the real audio play 2 s; caption the "um" | Timeline + playback |
| 9 | 1:38–1:50 | "This flat line? That's me going monotone." | "Monotone 0:[a]–0:[b]" | Screen: pitch chart | Draw-on circle around the flat region | Signals + charts |
| 10 | 1:50–2:02 | "OK. Attempt two. Same reference. Pausing instead of 'um'." | "Attempt 2 👀" | Face recording + screen PiP | Fast cut, ticking sound | Retry flow |
| 11 | 2:02–2:15 | "From **[S1]** to… **[S2]**." | "[S1] → [S2]" | Screen: Progress view | Counter + beat drop; hold 1 s | Progress view |
| 12 | 2:15–2:25 | "It doesn't judge if you're smart or confident. It measures technique, and shows when data's missing." | "Measures technique, not you" | Face | Calm pace, no music spike | — |
| 13 | 2:25–2:35 | "Next I'm building Anchor Mode, a teleprompter that tells you live when to get louder or change tone." | "Coming soon: Anchor Mode" | Mockup still (`docs/anchor-mode.md`) labelled *concept* | Slow push-in | Design only |
| 14 | 2:35–2:42 | "Follow to see it built. So… how many ums did *you* say today?" | "Part 2 → Anchor Mode" | Face | Loops cleanly to beat 1 | — |

**Hook variants to A/B test** (keep the rest identical; post on different days):
- A. "I said 'um' [N] times in one interview answer." (default)
- B. "This app shows exactly where you lose people when you speak."
- C. "Your pauses matter more than your words. Here's proof."
- Avoid "why you sound nervous" or "confidence score". We don't measure those.

## 5. Visual style
- **App colours:** background #14121c, surface #1f1b2e, lavender #b8a6ff, accent #7c6cf0, text #ece9f7, filler/warning #ffb86b, good #7ee0b5.
- **Text overlays:** bold sans, lavender for key numbers, amber for problems, green for improvements.
- **Screen recordings:**
  - Use a narrow browser window (~450 px) so Streamlit fills the vertical frame.
  - Hide the browser chrome.
  - Use a test profile.
  - Stick to zoom/pan ≤ 1.3×.
- **Face shots:** natural light facing you, a phone at eye level, and a consistent outfit across both attempts. That outfit consistency is what sells the experiment as real.

## 6. Post package
- **Caption (draft):** "I compared my interview answer to a speaker I admire. Attempt 1 vs attempt 2 👀 Building Articulate in public. Would you try it? #publicspeaking #interviewtips #speakingtips #buildinpublic #studentsoftiktok #startup #hackathon"
- **Pinned comment:** "What should Anchor Mode cue first: volume, tone or pauses?" Use the replies for follow-ups.
- **Engagement:**
  - Reply to the top comments with **Reply-with-video**.
  - Invite **Stitch** ("stitch this with your um count").
  - Add the video to a **Playlist/Series** called "Building Articulate".
- **Disclosure:**
  - Turn on the **branded content** toggle if a sponsor (e.g. hackathon or Databricks/ElevenLabs credits) requires promotion disclosure.
  - Use the **AI-generated** label only if any synthetic voice or imagery is used. Your own voice is recommended.
- **Timing:** post when your audience is most active (check TikTok Analytics) and answer comments in the first hour.

## 7. Production plan
| Phase | Tasks | When |
|---|---|---|
| Pre-production | Choose the hook; confirm a **consented or licensed** reference speaker; write the interview prompt; storyboard thumbnails for beats 1–14; collect sound effects and music | Now |
| Templates | CapCut/TikTok templates for text pops, counters, tap ripple, end card | During Gates 1–2 |
| Capture | Real attempt 1 (unscripted, natural); read the fixes; real attempt 2; screen-record each view; face reactions; voiceover last, with the real numbers | After Gate 3 |
| Edit | Assemble in CapCut (or the TikTok editor): green screen, captions, zooms, sound mix | After capture |
| QA | Accuracy checklist; watch on a phone, muted and at 50% volume; check the safe zones with TikTok's preview overlay; feedback from 2–3 people | Before posting |
| Post + iterate | Post, pin the comment, track the metrics (§9), post the hook variant B or C later | Launch |

## 8. Cut-downs
- **45 s:** beats 1, 5, 8, 11, 14. Best for reach.
- **15 s teaser:** beat 1 plus the beat 11 reveal: "[N] ums → [S2]. Full video on my page."
- **16:9 judge cut:** the same story with full-width screen recordings and no TikTok safe-zone constraints.

## 9. Success metrics
- Retention at 3 s (hook strength) and the average watch time.
- Completion rate, and rewatches (loop effectiveness).
- Shares, saves, follows from the video, and comments asking to try it.
- Compare hook variants on 3-second retention.

## 10. Accuracy and compliance checklist
- [ ] Every number on screen matches the app's real output for that attempt; same reference and same analysis/score versions.
- [ ] No staged improvement. If attempt 2 doesn't improve, show that honestly or re-record genuinely.
- [ ] Score labelled "similarity to reference delivery"; no claims about confidence, emotion or intelligence.
- [ ] Reference clip consented or licensed; no famous speaker's audio without rights.
- [ ] No API keys, private data or other people's recordings visible.
- [ ] Anchor Mode labelled *coming soon / concept* until it's built and tested.
- [ ] Music cleared for the account type; disclosures toggled where required.

## 11. Open decisions (owner)
1. Hook A, B or C.
2. Reference speaker, and consent or licence.
3. Personal or brand account (this affects the music library and disclosure).
4. Include the Anchor Mode teaser: yes or no.
5. Posting date, and whether the judge cut is needed.
