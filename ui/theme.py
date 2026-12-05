"""Light learning theme: design tokens and the single injected stylesheet."""
from __future__ import annotations

import streamlit as st

TOKENS = {
    "bg": "#FFFFFF",
    "bg_soft": "#F7F8FA",
    "ink": "#21242C",
    "muted": "#5F6470",
    "line": "#E3E5EA",
    "primary": "#1865F2",
    "primary_soft": "#EAF1FE",
    "success": "#1FAB54",
    "success_soft": "#E8F7EE",
    "warning": "#FFB100",
    "warning_soft": "#FFF6DD",
    "highlight": "#9059FF",
    "highlight_soft": "#F2ECFF",
}

# Per-dimension chart colours (consistent across Timeline and Progress).
SERIES = {"pitch": TOKENS["highlight"], "loudness": TOKENS["primary"], "pace": TOKENS["success"]}

_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Nunito:wght@600;700;800;900&family=Lato:wght@400;700&display=swap');
:root{--bg:%(bg)s;--bg-soft:%(bg_soft)s;--ink:%(ink)s;--muted:%(muted)s;--line:%(line)s;--primary:%(primary)s;--primary-soft:%(primary_soft)s;--success:%(success)s;--success-soft:%(success_soft)s;--warning:%(warning)s;--warning-soft:%(warning_soft)s;--hl:%(highlight)s;--hl-soft:%(highlight_soft)s}
html,body,.stApp,[class*="css"],.stMarkdown,p,li,label{font-family:'Lato',system-ui,sans-serif}
.stApp{background:var(--bg)}
.block-container{padding-top:2.2rem;max-width:1180px}
h1,h2,h3,h4{font-family:'Nunito',system-ui,sans-serif!important;color:var(--ink);letter-spacing:-.01em}
h1{font-weight:900!important;font-size:2.4rem!important}
h2{font-weight:800!important}h3{font-weight:800!important}
p,li{font-size:1.02rem;line-height:1.6}
.muted{color:var(--muted)}
.eyebrow{color:var(--primary);font-family:'Nunito',sans-serif;font-size:.78rem;letter-spacing:.12em;text-transform:uppercase;font-weight:800}
.card{background:#fff;border:1px solid var(--line);border-radius:16px;padding:20px 22px;margin:.4rem 0 1rem;box-shadow:0 1px 2px rgba(33,36,44,.04),0 4px 14px rgba(33,36,44,.05)}
.card h3{margin:.25rem 0 .35rem;font-size:1.25rem}
.card.soft{background:var(--bg-soft);box-shadow:none}
.pill{display:inline-block;border-radius:999px;padding:3px 12px;font-size:.8rem;font-weight:700;font-family:'Nunito',sans-serif}
.pill.blue{background:var(--primary-soft);color:var(--primary)}.pill.green{background:var(--success-soft);color:#137a3b}
.pill.amber{background:var(--warning-soft);color:#8a5d00}.pill.purple{background:var(--hl-soft);color:#6a35d9}
.num{display:inline-flex;align-items:center;justify-content:center;width:38px;height:38px;border-radius:50%%;background:var(--primary-soft);color:var(--primary);font-family:'Nunito';font-weight:900;font-size:1.1rem}
/* hero */
.hero-title{font-family:'Nunito',sans-serif;font-weight:900;font-size:3.3rem;line-height:1.05;color:var(--ink);margin:.4rem 0 .8rem;letter-spacing:-.02em}
.hero-title span{color:var(--primary)}
.hero-sub{font-size:1.2rem;color:var(--muted);max-width:34rem}
.visual{background:linear-gradient(160deg,var(--primary-soft),#fff 70%%);border:1px solid var(--line);border-radius:22px;padding:14px}
.visual svg{width:100%%;height:auto;display:block}
.trust{display:flex;flex-wrap:wrap;gap:8px 18px;color:var(--muted);font-size:.92rem;margin:.6rem 0 1.6rem}
.chip{background:#fff;border:1px solid var(--line);border-radius:14px;padding:14px 16px;height:100%%}
.chip b{font-family:'Nunito';font-size:1.02rem;display:block;margin-bottom:2px}
.chip span{color:var(--muted);font-size:.92rem}
.chip .dot{display:inline-block;width:10px;height:10px;border-radius:50%%;margin-right:8px}
/* stepper */
.stepper{display:flex;gap:6px;margin:0 0 1.4rem;flex-wrap:wrap}
.step{flex:1;min-width:120px;display:flex;align-items:center;gap:10px;padding:10px 12px;border-radius:12px;border:1px solid var(--line);background:#fff;font-family:'Nunito';font-weight:800;color:var(--muted);font-size:.95rem}
.step .n{width:28px;height:28px;border-radius:50%%;display:inline-flex;align-items:center;justify-content:center;background:var(--bg-soft);border:2px solid var(--line);font-size:.85rem}
.step.ready{color:var(--ink)}.step.ready .n{border-color:var(--primary);color:var(--primary);background:#fff}
.step.done .n{background:var(--success);border-color:var(--success);color:#fff}
.step.current{border-color:var(--primary);background:var(--primary-soft);color:var(--primary)}
.step.current .n{background:var(--primary);border-color:var(--primary);color:#fff}
/* lessons, findings, dimensions */
.lesson{border-left:5px solid var(--primary)}
.lesson .label{font-family:'Nunito';font-weight:800;font-size:.8rem;color:var(--muted);text-transform:uppercase;letter-spacing:.08em;margin-top:.6rem}
.finding{padding:12px 16px;border-left:4px solid var(--warning);background:var(--warning-soft);border-radius:0 12px 12px 0;margin:8px 0}
.dim{display:grid;grid-template-columns:minmax(140px,1.2fr) 2fr 56px;gap:14px;align-items:center;padding:12px 4px;border-bottom:1px solid var(--line)}
.dim:last-child{border-bottom:0}
.dim .name{font-family:'Nunito';font-weight:800}.dim .vals{color:var(--muted);font-size:.88rem}
.bar{height:12px;border-radius:999px;background:var(--bg-soft);border:1px solid var(--line);overflow:hidden}
.bar>i{display:block;height:100%%;border-radius:999px}
.dim .score{font-family:'Nunito';font-weight:900;text-align:right}
.transcript{line-height:2.1;font-size:1.08rem}
.transcript mark{background:var(--warning-soft);color:var(--ink);border-bottom:3px solid var(--warning);border-radius:4px;padding:1px 3px}
.empty{text-align:center;padding:36px 20px}
.empty .icon{font-size:2.2rem}
/* widgets */
[data-testid="stMetric"]{background:#fff;border:1px solid var(--line);padding:16px 18px;border-radius:16px;box-shadow:0 4px 14px rgba(33,36,44,.05)}
[data-testid="stMetricValue"]{font-family:'Nunito';font-weight:900;color:var(--ink)}
.stButton button{border-radius:12px;font-family:'Nunito',sans-serif;font-weight:800;border:2px solid var(--line);padding:.5rem 1rem}
.stButton button[kind="primary"]{background:var(--primary);border-color:var(--primary);color:#fff;box-shadow:0 3px 0 #0f4fc4}
.stButton button[kind="primary"]:hover{background:#1757d6;border-color:#1757d6}
button:focus-visible{outline:3px solid var(--hl)!important;outline-offset:2px}
a.ghost-btn{display:flex;align-items:center;justify-content:center;height:2.6rem;border:2px solid var(--line);border-radius:12px;font-family:'Nunito',sans-serif;font-weight:800;color:var(--ink)!important;text-decoration:none!important;background:#fff}
a.ghost-btn:hover{border-color:var(--primary);color:var(--primary)!important}
#how-it-works{scroll-margin-top:80px}
/* annotated transcript */
.legend{display:flex;flex-wrap:wrap;gap:8px 16px;background:var(--bg-soft);border:1px solid var(--line);border-radius:12px;padding:10px 14px;margin:.2rem 0 .6rem;font-size:.92rem}
.legend .lg{display:inline-flex;align-items:center;gap:6px}.legend .lgm{color:var(--muted);font-size:.82rem}.legend .lgt{font-family:'Nunito';margin-right:4px}
.now-swatch{background:var(--primary);color:#fff;border-radius:4px;padding:0 5px;font-size:.85rem}
.sym{font-weight:900;font-size:.85em;margin:0 2px;vertical-align:super;font-family:system-ui,sans-serif}
.legend .sym,.stepcard .sym{vertical-align:baseline;font-size:1.1rem}
.reader{font-size:1.32rem;line-height:2.2;font-family:'Lato',sans-serif}
.reader .line{padding:2px 0;border-bottom:1px dashed var(--line)}.reader .line:last-child{border-bottom:0}
.reader .line>.sym:first-child,.reader .line>.ts+.sym{vertical-align:baseline}
.reader .ts{display:inline-block;font:700 .78rem 'Nunito',sans-serif;color:var(--muted);background:var(--bg-soft);border:1px solid var(--line);border-radius:8px;padding:0 6px;margin-right:8px;vertical-align:middle}
.reader .evt{color:var(--muted);font-style:italic;font-size:.8em}
.w.c-misspoke{background:#FCE4EC;color:#8E1243;text-decoration:underline wavy #C2185B;text-underline-offset:3px;border-radius:4px;padding:0 3px}
.w.c-filler{background:#FFF6DD;color:#8a5d00;text-decoration:line-through;text-decoration-color:#B07800;border-radius:4px;padding:0 3px}
.w.c-louder{font-weight:900;color:#E35F2C}
.w.c-vary{text-decoration:underline wavy #1865F2;text-underline-offset:6px}
.w.c-slow{}
.stepcard{display:flex;gap:12px;align-items:flex-start;background:#fff;border:1px solid var(--line);border-radius:14px;padding:12px 14px;margin:8px 0}
.stepnum{flex:none;width:28px;height:28px;border-radius:50%%;background:var(--primary);color:#fff;display:inline-flex;align-items:center;justify-content:center;font:900 .9rem 'Nunito'}
/* coached read: fillers kept in the text but not spoken */
.w.cut{text-decoration:line-through;text-decoration-thickness:2px;opacity:.55}
/* practice question */
.qsteps{display:flex;flex-wrap:wrap;gap:6px 18px;margin:.3rem 0 0;padding-left:1.2rem;color:var(--ink)}
/* progress categories */
.pgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;margin:.4rem 0 1rem}
.pcard{background:#fff;border:1px solid var(--line);border-radius:16px;padding:14px 16px;box-shadow:0 4px 14px rgba(33,36,44,.05)}
.phead{display:flex;align-items:center;gap:8px;font-family:'Nunito';font-size:1.05rem}.phead .pill{margin-left:auto;white-space:nowrap}
.pscore{font:900 2rem 'Nunito',sans-serif;color:var(--ink);margin:.2rem 0}.pscore span{font-size:.8rem;color:var(--muted);font-weight:700;margin-left:4px}
.pmeta{color:var(--muted);font-size:.86rem;margin-top:2px}.pmeta b{color:var(--ink)}
/* speaker library */
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:.6rem 0 .2rem}
.stats div{background:var(--bg-soft);border:1px solid var(--line);border-radius:12px;padding:8px 10px;text-align:center}
.stats b{font-family:'Nunito';font-weight:900;font-size:1.25rem;color:var(--ink)}.stats span{color:var(--muted);font-size:.8rem;margin-left:2px}
.stats small{display:block;color:var(--muted);font-size:.78rem}
/* sidebar page links */
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]{border:1px solid var(--line);border-radius:12px;background:#fff;margin:0 0 6px;padding:8px 12px;font-family:'Nunito',sans-serif;font-weight:800}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover{border-color:var(--primary)}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"],[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"].active{background:var(--primary-soft);border-color:var(--primary)}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] span{color:var(--ink);font-weight:800}
/* sidebar */
[data-testid="stSidebar"]{background:var(--bg-soft);border-right:1px solid var(--line)}
[data-testid="stSidebar"] .block-container{padding-top:1.2rem}
[data-testid="stSidebar"] .stButton button{width:100%%;justify-content:flex-start;text-align:left;border-width:1px;box-shadow:none;background:transparent}
[data-testid="stSidebar"] .stButton button div,[data-testid="stSidebar"] .stButton button span{justify-content:flex-start!important;text-align:left}
[data-testid="stSidebar"] .stButton button div{width:100%%}
[data-testid="stSidebar"] .stButton button[kind="primary"]:focus,[data-testid="stSidebar"] .stButton button[kind="primary"]:focus:not(:active),[data-testid="stSidebar"] .stButton button[kind="primary"]:active{background:var(--primary-soft)!important;color:var(--primary)!important;border-color:var(--primary)!important}
[data-testid="stSidebar"] .stButton button[kind="secondary"]:focus:not(:active){color:var(--ink);border-color:var(--line)}
[data-testid="stSidebar"] .stButton button:hover{background:#fff;border-color:var(--line)}
[data-testid="stSidebar"] .stButton button[kind="primary"]{background:var(--primary-soft);color:var(--primary);border-color:var(--primary);box-shadow:none}
.brand{display:flex;align-items:center;gap:10px;font-family:'Nunito';font-weight:900;font-size:1.45rem;color:var(--ink)}
.brand .mark{width:34px;height:34px;border-radius:10px;background:var(--primary);display:inline-flex;align-items:center;justify-content:center}
.side-label{font-family:'Nunito';font-weight:800;font-size:.74rem;letter-spacing:.12em;color:var(--muted);text-transform:uppercase;margin:1.2rem 0 .4rem}
.status{background:#fff;border:1px solid var(--line);border-radius:14px;padding:12px 14px;font-size:.9rem}
.status div{display:flex;justify-content:space-between;gap:8px;padding:3px 0}
.status b{font-family:'Nunito'}
@media (max-width:760px){.hero-title{font-size:2.4rem}.dim{grid-template-columns:1fr 46px}.dim .bar{grid-column:1/-1;order:3}}
</style>
"""


def apply_theme() -> None:
    """Inject the stylesheet once per run."""
    st.markdown(_CSS % TOKENS, unsafe_allow_html=True)


def plotly_layout(fig, height: int) -> None:
    """Shared light styling for Plotly figures."""
    fig.update_layout(
        height=height,
        template="plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#FFFFFF",
        font=dict(family="Lato, sans-serif", color=TOKENS["ink"]),
        margin=dict(l=10, r=10, t=45, b=10),
        showlegend=False,
    )
    fig.update_xaxes(gridcolor=TOKENS["line"], zeroline=False)
    fig.update_yaxes(gridcolor=TOKENS["line"], zeroline=False)
