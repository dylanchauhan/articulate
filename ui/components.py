"""Small reusable view components: navigation, headings, stepper, empty states, sidebar."""
from __future__ import annotations

import html
from dataclasses import dataclass

import streamlit as st

HOME = "Home"
STEPS = ["Practice", "Analysis", "Timeline", "Progress"]
STEP_HINTS = {
    "Practice": "Reference + your take",
    "Analysis": "Score & 3 lessons",
    "Timeline": "Moments that matter",
    "Progress": "Compare your takes",
}


@dataclass(frozen=True)
class SessionSummary:
    """What the session currently holds; derived from real state only."""
    reference_name: str | None
    has_reference: bool
    attempts: int
    latest_score: float | None


_PAGES: dict[str, "st.Page"] = {}


def register_pages(pages: dict) -> None:
    """Called once by the app shell with {view name: st.Page}."""
    _PAGES.clear()
    _PAGES.update(pages)


def current_view() -> str:
    return st.session_state.get("view", HOME)


def goto(view: str) -> None:
    """Switch to another view with a real URL change, so the browser Back button works.
    Must be called from the script body (not a widget callback). Never triggers analysis."""
    st.switch_page(_PAGES[view])


def step_status(step: str, s: SessionSummary) -> str:
    """'done', 'ready' or 'todo' for a workflow step."""
    visited = st.session_state.setdefault("visited", set())
    if step == "Practice":
        return "done" if s.attempts else "ready"
    if step == "Progress":
        return "done" if s.attempts >= 2 else ("ready" if s.attempts else "todo")
    if not s.attempts:
        return "todo"
    return "done" if step in visited else "ready"


def heading(kicker: str, title: str, sub: str) -> None:
    st.markdown(f'<div class="eyebrow">{kicker}</div>', unsafe_allow_html=True)
    st.title(title)
    st.markdown(f'<p class="muted" style="margin-top:-.6rem">{sub}</p>', unsafe_allow_html=True)


def stepper(active: str, s: SessionSummary) -> None:
    """Horizontal progress tracker shown above each workflow view."""
    parts = []
    for i, step in enumerate(STEPS, 1):
        status = "current" if step == active else step_status(step, s)
        mark = "✓" if status == "done" else str(i)
        parts.append(f'<div class="step {status}" aria-current="{"step" if step == active else "false"}">'
                     f'<span class="n">{mark}</span>{step}</div>')
    st.markdown(f'<nav class="stepper" aria-label="Practice steps">{"".join(parts)}</nav>', unsafe_allow_html=True)


def empty_state(icon: str, title: str, body: str, cta: str, target: str, key: str) -> None:
    st.markdown(f'<div class="card soft empty"><div class="icon" aria-hidden="true">{icon}</div>'
                f'<h3>{title}</h3><p class="muted">{body}</p></div>', unsafe_allow_html=True)
    _, mid, _ = st.columns([1, 1, 1])
    if mid.button(cta, type="primary", width='stretch', key=key):
        goto(target)


def next_step(label: str, target: str, key: str, secondary: tuple[str, str] | None = None) -> None:
    """End-of-view call to action that moves the learner forward."""
    st.write("")
    cols = st.columns([2, 1, 1]) if secondary else st.columns([3, 1])
    if cols[-1].button(label, type="primary", width='stretch', key=key):
        goto(target)
    if secondary and cols[-2].button(secondary[0], width='stretch', key=key + "_2"):
        goto(secondary[1])


def _active_link_css(view: str) -> str:
    """Streamlit doesn't mark the current page link, so highlight it by its href."""
    if view == HOME:
        sel = '[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][href=""]'
    else:
        sel = f'[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][href$="{view.lower()}"]'
    return (f'<style>{sel}{{background:var(--primary-soft)!important;border-color:var(--primary)!important}}'
            f'{sel} span,{sel} p{{color:var(--primary)!important}}</style>')


def sidebar(s: SessionSummary) -> None:
    with st.sidebar:
        st.markdown(_active_link_css(current_view()), unsafe_allow_html=True)
        st.markdown('<div class="brand"><span class="mark" aria-hidden="true">'
                    '<svg width="20" height="20" viewBox="0 0 20 20"><g fill="#fff">'
                    '<rect x="2" y="7" width="3" height="6" rx="1.5"/><rect x="6.5" y="4" width="3" height="12" rx="1.5"/>'
                    '<rect x="11" y="2" width="3" height="16" rx="1.5"/><rect x="15.5" y="6" width="3" height="8" rx="1.5"/>'
                    '</g></svg></span>articulate</div>'
                    '<p class="muted" style="font-size:.9rem;margin:.3rem 0 .9rem">Speak like the people who inspire you.</p>',
                    unsafe_allow_html=True)
        st.page_link(_PAGES[HOME], label="Home", icon=":material/home:")
        st.markdown('<div class="side-label">Your path</div>', unsafe_allow_html=True)
        icons = {"done": ":material/check_circle:", "ready": ":material/radio_button_unchecked:",
                 "todo": ":material/lock_open:"}
        for i, step in enumerate(STEPS, 1):
            status = step_status(step, s)
            st.page_link(_PAGES[step], label=f"{i}. {step}", icon=icons[status], help=STEP_HINTS[step])
        st.markdown('<div class="side-label">This session</div>', unsafe_allow_html=True)
        ref = html.escape(s.reference_name) if s.reference_name else ("Ready" if s.has_reference else "Not yet")
        score = "—" if s.latest_score is None else f"{s.latest_score:.0f}%"
        st.markdown(f'<div class="status"><div><span class="muted">Reference</span><b>{ref}</b></div>'
                    f'<div><span class="muted">Takes analysed</span><b>{s.attempts}</b></div>'
                    f'<div><span class="muted">Latest similarity</span><b>{score}</b></div></div>',
                    unsafe_allow_html=True)
        st.markdown('<p class="muted" style="font-size:.8rem;margin-top:1rem">🔒 Private by default. Audio is analysed '
                    'only when you ask and kept in this browser session.</p>', unsafe_allow_html=True)
