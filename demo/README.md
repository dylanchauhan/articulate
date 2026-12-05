# Demo video

`make_demo.py` renders a **concept** demo: TikTok 9:16, 1080×1920, 30 fps, about 2:33. It has a synthesized voiceover (macOS `say`) and burned-in captions.

- Every frame is labelled *Concept prototype · illustrative data*, because the app isn't built yet.
- The scores (35 → 82) are computed from the illustrative metrics with the `ARCHITECTURE.md` similarity formula, so they are internally consistent. They are **not** real results.
- Replace this video with a real screen recording once Gates 1–3 pass, and keep the same beat sheet.

```bash
python3 demo/make_demo.py            # full render → demo/build/articulate_concept_demo.mp4
python3 demo/make_demo.py --preview  # 12 fps, faster
python3 demo/make_demo.py --stills   # one PNG per scene for review
```

Requirements: macOS `say`, ffmpeg, numpy, Pillow. Output goes to `demo/build/`, which is git-ignored.

## Scenes
1. hook
2. intro
3. audience
4. practice
5. pipeline
6. score
7. dims
8. formula
9. fixes
10. timeline
11. charts
12. retry
13. progress
14. privacy
15. trust
16. anchor (Anchor Mode preview)
17. cta

To iterate, edit the `SCENES` list (voiceover text) or the matching `s_*` draw function, then re-render.
