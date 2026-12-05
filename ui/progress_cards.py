"""Progress category cards: latest similarity, change since first take, trend line and cue counts."""
from __future__ import annotations

import streamlit as st

from pipeline.cues import LEGEND
from pipeline.progress import CategoryTrend
from ui.theme import TOKENS
from ui.transcript import COLORS


def _spark(trend: CategoryTrend, w: int = 180, h: int = 44) -> str:
    pts = [(p.take, p.similarity) for p in trend.points if p.similarity is not None]
    if len(pts) < 2:
        return '<div class="muted" style="font-size:.8rem;height:44px;display:flex;align-items:center">Trend appears after 2 takes</div>'
    takes = [t for t, _ in pts]
    lo, hi = min(takes), max(takes)
    xy = [(4 + (t - lo) / max(1, hi - lo) * (w - 8), h - 4 - v / 100 * (h - 8)) for t, v in pts]
    path = ' '.join(f'{x:.1f},{y:.1f}' for x, y in xy)
    dots = ''.join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{TOKENS["primary"]}"/>' for x, y in xy)
    return (f'<svg width="100%" height="{h}" viewBox="0 0 {w} {h}" preserveAspectRatio="none" aria-hidden="true">'
            f'<line x1="0" y1="{h / 2}" x2="{w}" y2="{h / 2}" stroke="{TOKENS["line"]}" stroke-dasharray="3 3"/>'
            f'<polyline points="{path}" fill="none" stroke="{TOKENS["primary"]}" stroke-width="2.5"/>{dots}</svg>')


def _fmt(v: float | None, unit: str) -> str:
    if v is None:
        return '—'
    return f'{v:.0f} {unit}' if unit == 'WPM' else f'{v:.1f} {unit}'


def card(t: CategoryTrend) -> str:
    symbol, cue_label, _ = LEGEND[t.cue_kind]
    last = t.latest
    sim = '—' if last.similarity is None else f'{last.similarity:.0f}'
    ch = t.change
    if ch is None:
        delta = '<span class="pill blue">baseline</span>'
    elif ch >= 0.5:
        delta = f'<span class="pill green">▲ +{ch:.0f}</span>'
    elif ch <= -0.5:
        delta = f'<span class="pill amber">▼ {ch:.0f}</span>'
    else:
        delta = '<span class="pill blue">± 0</span>'
    first = t.points[0]
    labels = ' + '.join(f'“{LEGEND[k][1]}”' for k in (t.cue_kinds or (t.cue_kind,)))
    cues = f'{last.cues_per_min:.1f}' if len(t.points) < 2 else f'{first.cues_per_min:.1f} → {last.cues_per_min:.1f}'
    return (f'<div class="pcard"><div class="phead"><span class="sym" style="color:{COLORS[t.cue_kind]};'
            f'vertical-align:baseline;font-size:1.2rem">{symbol}</span><b>{t.name}</b>{delta}</div>'
            f'<div class="pscore">{sim}<span>/100 match</span></div>{_spark(t)}'
            f'<div class="pmeta">You: {_fmt(last.raw, t.unit)}</div>'
            f'<div class="pmeta">{labels} cues: <b>{cues}</b> /min</div></div>')


def render(trends: list[CategoryTrend]) -> None:
    st.markdown('<div class="pgrid">' + ''.join(card(t) for t in trends) + '</div>', unsafe_allow_html=True)


def focus(t: CategoryTrend | None) -> None:
    if t is None:
        return
    symbol, label, advice = LEGEND[t.cue_kind]
    st.markdown(f'<div class="card lesson"><span class="pill blue">Focus for your next take</span>'
                f'<h3><span style="color:{COLORS[t.cue_kind]}">{symbol}</span> {t.name}</h3>'
                f'<p>{advice}</p><p class="muted">Lowest match to your reference in your latest take'
                f'{f" · {t.latest.cues} cue(s) flagged" if t.latest.cues else ""}.</p></div>', unsafe_allow_html=True)
