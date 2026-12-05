"""Home page: punchy value proposition, illustrative visual and the path into Practice."""
from __future__ import annotations

import math

import streamlit as st

from ui.components import goto
from ui.theme import TOKENS

MEASURES = [
    ("Pace", "How many words per minute you speak.", TOKENS["success"]),
    ("Pauses", "Where you stop and for how long.", TOKENS["primary"]),
    ("Pitch variety", "How much your tone moves.", TOKENS["highlight"]),
    ("Volume dynamics", "Rises and falls in energy.", "#E35F2C"),
    ("Fillers", "The ums and uhs that sneak in.", TOKENS["warning"]),
]

STEPS = [
    ("1", "Choose your inspiration", "Upload a clip of a speaker you admire. We keep it for every retry."),
    ("2", "Record your take", "Upload a recording or use your mic. Analysis starts only when you ask."),
    ("3", "Get your lesson", "See your similarity score, the moments that matter and up to 3 things to practise."),
]


def _bars(cy: float, seed: float, gap: range | None, amp: float) -> list[tuple[float, float]]:
    out = []
    for i in range(46):
        if gap and i in gap:
            out.append((i, 0.0))
            continue
        v = 0.55 * abs(math.sin(i * 0.61 + seed)) + 0.45 * abs(math.sin(i * 0.23 + seed * 2))
        out.append((i, 8 + amp * v * (0.35 + 0.65 * math.sin(i / 45 * math.pi))))
    return out


def illustration() -> str:
    """Decorative SVG: reference vs. you, with three example moments. Not real data."""
    blue, purple, amber, green = TOKENS["primary"], TOKENS["highlight"], TOKENS["warning"], TOKENS["success"]
    parts = ['<svg viewBox="0 0 560 330" role="img" aria-label="Illustration: two voice waveforms, a reference '
             'speaker and you, with a pause, a filler word and a rising tone marked as examples.">']

    def row(label, color, cy, bars, special):
        parts.append(f'<text x="24" y="{cy - 58}" font-family="Nunito" font-weight="800" font-size="15" fill="#21242C">{label}</text>')
        for i, h in bars:
            x = 26 + i * 11.2
            if h == 0:
                continue
            fill = special.get(i, color)
            parts.append(f'<rect x="{x:.1f}" y="{cy - h / 2:.1f}" width="7" height="{h:.1f}" rx="3.5" fill="{fill}"/>')

    ref = _bars(110, 0.4, range(20, 25), 62)
    you = _bars(258, 1.3, None, 62)
    row("Reference", blue, 110, ref, {})
    row("You", purple, 258, you, {21: amber, 22: amber})
    # pause callout (reference gap)
    parts.append(f'<rect x="248" y="36" width="64" height="26" rx="13" fill="#fff" stroke="{blue}" stroke-width="2"/>'
                 f'<text x="280" y="54" text-anchor="middle" font-family="Nunito" font-weight="800" font-size="13" fill="{blue}">pause</text>'
                 f'<line x1="280" y1="62" x2="280" y2="96" stroke="{blue}" stroke-width="2" stroke-dasharray="3 3"/>')
    # filler callout
    parts.append(f'<rect x="232" y="296" width="96" height="26" rx="13" fill="#FFF6DD" stroke="{amber}" stroke-width="2"/>'
                 f'<text x="280" y="314" text-anchor="middle" font-family="Nunito" font-weight="800" font-size="13" fill="#8a5d00">“um” here</text>')
    # pitch rise
    parts.append(f'<path d="M430 96 L470 66" stroke="{green}" stroke-width="4" stroke-linecap="round"/>'
                 f'<path d="M474 62 L460 64 L470 75 Z" fill="{green}"/>'
                 f'<rect x="440" y="26" width="104" height="26" rx="13" fill="#E8F7EE" stroke="{green}" stroke-width="2"/>'
                 f'<text x="492" y="44" text-anchor="middle" font-family="Nunito" font-weight="800" font-size="13" fill="#137a3b">tone rises</text>')
    parts.append('</svg>')
    return "".join(parts)


def render() -> None:
    left, right = st.columns([1.05, 1], gap="large", vertical_alignment="center")
    with left:
        st.markdown('<div class="eyebrow">Speech practice, guided by your heroes</div>'
                    '<div class="hero-title">Hear it.<br>See it.<br><span>Say it better.</span></div>'
                    '<p class="hero-sub">Pick a speaker who inspires you, record yourself, and see exactly '
                    'what to practise next.</p>', unsafe_allow_html=True)
        a, b = st.columns([1.1, 1])
        a.button("Start practising →", type="primary", width='stretch', on_click=goto, args=("Practice",),
                 key="home_start")
        b.button("How it works", width='stretch', key="home_how",
                 on_click=lambda: st.session_state.update(show_scoring=True))
        st.markdown('<div class="trust"><span>✓ No voice cloning</span><span>✓ Recordings stay private</span>'
                    '<span>✓ Evidence for every tip</span></div>', unsafe_allow_html=True)
    with right:
        st.markdown(f'<div class="visual">{illustration()}</div>'
                    '<p class="muted" style="font-size:.8rem;text-align:center;margin-top:.4rem">Illustration only</p>',
                    unsafe_allow_html=True)

    st.write("")
    st.markdown('<div class="eyebrow">How it works</div><h2 style="margin-top:.2rem">Three steps to your first lesson</h2>',
                unsafe_allow_html=True)
    for col, (n, title, body) in zip(st.columns(3, gap="medium"), STEPS):
        col.markdown(f'<div class="card"><span class="num">{n}</span><h3>{title}</h3><p class="muted">{body}</p></div>',
                     unsafe_allow_html=True)

    st.markdown('<div class="eyebrow" style="margin-top:1rem">What we measure</div>'
                '<h2 style="margin-top:.2rem">Five things great speakers control</h2>', unsafe_allow_html=True)
    for col, (name, desc, color) in zip(st.columns(5, gap="small"), MEASURES):
        col.markdown(f'<div class="chip"><b><span class="dot" style="background:{color}"></span>{name}</b>'
                     f'<span>{desc}</span></div>', unsafe_allow_html=True)

    st.write("")
    with st.expander("How scoring works", expanded=st.session_state.get("show_scoring", False)):
        st.markdown(
            "- Each dimension compares **your measurement** with the **reference's**. The closer you are, "
            "the higher that dimension's similarity.\n"
            "- Fillers only count against you if you use *more* than the reference. Being cleaner never costs you.\n"
            "- If something can't be measured (for example, too little voiced audio), it's **left out and shown as "
            "missing**, never guessed. Coverage tells you how much was measured.\n"
            "- The score is a **heuristic similarity to the reference's delivery**. It isn't a grade of your voice, "
            "intelligence or confidence.")

    st.write("")
    with st.container(border=True, vertical_alignment="center"):
        t, c = st.columns([3, 1], vertical_alignment="center")
        t.markdown('<h3 style="margin:0">Ready for your first lesson?</h3>'
                   '<p class="muted" style="margin:.2rem 0 .3rem">It takes about three minutes.</p>', unsafe_allow_html=True)
        c.button("Start practising →", type="primary", width='stretch', on_click=goto, args=("Practice",),
                 key="home_start_bottom")
