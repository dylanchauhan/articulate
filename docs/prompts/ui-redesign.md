# Prompt: Articulate UI redesign (home page + light learning theme)

Copy everything below the line into the coding agent.

---

You are improving the UI of **Articulate**, a Streamlit app that helps people improve their speaking by comparing their delivery with a reference speaker. Work on branch `feature/ui`. Read `AGENTS.md`, `ARCHITECTURE.md` (§01 product, §04 UI contract) and `HANDOFF.md` first. Then read `app.py` and only the modules you touch.

## Goal
Redesign the UI so it feels like a friendly, light learning platform in the spirit of Khan Academy: clean white space, warm accent colours, clear step-by-step lessons and encouraging progress. Add a **home page** that explains the product in a few punchy words, shows a visual, and leads naturally into the real workflow.

## Current state (don't break it)
- `app.py` holds all four views (`practice`, `analysis`, `timeline`, `progress`), navigated by a sidebar `st.radio`.
- The theme is dark lavender CSS injected with `st.markdown`.
- The pipeline (`pipeline/`), the scoring and the session storage (`storage.py`) must keep working unchanged.
- The UI renders validated outputs only. Never invent scores or data.

## 1. Home page (new, the default view)
- **Hero:** a headline of 3–5 words plus a one-line subhead. Offer 3 headline options in a code comment and pick the best. Examples:
  - "Hear it. See it. Say it better."
  - "Learn to speak from your heroes."
  - Subhead: "Pick a speaker who inspires you, record yourself, and see exactly what to practise next."
- **Visual:** a lightweight illustration built in code (inline SVG or a Plotly figure, no external image files or new heavy dependencies). Suggested: two stylised waveforms, "Reference" and "You", with a few highlighted moments (a pause, a filler, a pitch rise) labelled with small friendly callouts. It must be decorative and labelled with `aria-hidden` or alt text, and must not pretend to show real results.
- **"How it works" in 3 steps,** as numbered cards with simple icons:
  1. **Choose your inspiration:** upload a reference speaker.
  2. **Record your take:** upload, or use the mic.
  3. **Get your lesson:** see your score, the moments that matter, and up to 3 things to practise.
- **What we measure:** 5 compact chips (Pace, Pauses, Pitch variety, Volume dynamics, Fillers), each with a one-line plain-language explanation.
- **Primary CTA:** "Start practising" takes the user to the Practice view. Secondary CTA: "See how scoring works" opens a short explainer that is honest about the heuristic similarity score, coverage and missing data.
- **Trust line:** "Measures technique, not intelligence or confidence. No voice cloning. Recordings aren't stored."

## 2. Natural flow into the product
- Turn navigation into a **guided path**: Home → 1 Practice → 2 Analysis → 3 Timeline → 4 Progress. Use a top stepper or a progress tracker showing the current step and which steps are complete. Keep the sidebar only if it helps; otherwise use `st.navigation`/`st.Page` or a horizontal step bar.
- Each view ends with a clear **"Next step" button**: after analysis, "See the moments in your timeline"; after the timeline, "Try again", which goes back to Practice with the reference kept; after a retry, "Check your progress".
- Disabled or empty states explain what to do next. For example, Analysis before any recording says "Record your take first" and links to Practice. They never show placeholder numbers.
- Keep state in `st.session_state`. Navigation must not trigger re-analysis or duplicate API calls.

## 3. Light learning theme
- Add `.streamlit/config.toml` with a light base theme, and refactor the injected CSS into one small helper (e.g. `ui/theme.py`) with design tokens:
  - background #FFFFFF / #F7F8FA
  - ink #21242C
  - muted #5F6470
  - primary #1865F2 (learning blue)
  - success #1FAB54
  - warning/filler #FFB100
  - highlight #9059FF (tie back to the lavender brand)
  - borders #E3E5EA
- **Typography:** a rounded, friendly sans for headings and readable body text at 16–18 px; numbers large and clear.
- **Components:** white cards with soft shadows and 12–16 px radius; "lesson" style recommendation cards ("Try this", with evidence and an exercise); progress shown with friendly badges or a streak-style indicator, using real attempts only.
- **Charts:** restyle the Plotly figures for the light theme with a consistent colour per dimension (pitch, loudness, pace) and a shared time axis on the Timeline.
- **Tone:** encouraging and educational ("Nice: your pace is close to your reference"), never judgemental. Feedback text must still come from real comparison data.
- **Accessibility:** WCAG AA contrast, information never conveyed by colour alone, visible focus states, all user text escaped with `html.escape` before any HTML rendering.

## 4. Structure and engineering rules
- Keep UI code in UI modules. A suggested split: `ui/theme.py`, `ui/home.py`, `ui/components.py` (cards, stepper, chips, CTA). `app.py` becomes a thin shell. No signal processing or API calls in view code.
- Small, focused changes. No new heavy dependencies and no custom frontend frameworks.
- The UI contract in `ARCHITECTURE.md` §04 currently says "dark, restrained lavender palette". Update it, and add a short ADR entry (date, context, decision, alternatives, consequences) for the move to a light learning theme with a home page.
- Update `HANDOFF.md` with what changed, what was verified and any known issues.

## 5. Acceptance checks
- `python -m pytest -q` passes. Add a Streamlit `AppTest` that renders Home and each view without exceptions, and checks that the Home CTA navigates to Practice.
- `python -m streamlit run app.py` boots. Manually click through the flow: Home → Practice → Analysis → Timeline → Progress, plus a retry, both with no data and with an analysed recording if credentials exist.
- Check the layout at a desktop width and a narrow (mobile) width.
- No invented numbers anywhere, empty states are honest, and the existing features (reference retention, mic recording, playback, charts, progress comparison) still work.
- Report what was verified and what wasn't. Commit in small steps on `feature/ui`, and don't push unless asked.
