"""Play-along transcript: audio player whose words turn blue as they are spoken.

Self-contained (one iframe component, no server round-trips). The media plays from the
in-session bytes; nothing is uploaded or stored. Remove this module and its call in
app.py to roll the feature back to the static reader.
"""
from __future__ import annotations

import base64
from pathlib import Path

import streamlit.components.v1 as components

from pipeline.cues import Annotation
from pipeline.schemas import SpeechProfile
from ui import transcript
from ui.theme import _CSS, TOKENS

MAX_BYTES = 15 * 1024 * 1024  # larger media falls back to the normal player + static reader
MIME = {'.wav': 'audio/wav', '.mp3': 'audio/mpeg', '.m4a': 'audio/mp4', '.mp4': 'video/mp4', '.mov': 'video/mp4'}

_PLAYER = """
<style>
body{margin:0;background:transparent}
.pa-bar{display:flex;align-items:center;gap:12px;margin:0 0 10px}
#play{width:52px;height:52px;border-radius:50%;border:0;background:var(--primary);color:#fff;font-size:20px;cursor:pointer;box-shadow:0 3px 0 #0f4fc4;flex:none}
#play:focus-visible{outline:3px solid var(--hl);outline-offset:2px}
#time{font:800 .95rem 'Nunito',sans-serif;color:var(--muted);min-width:90px}
#seek{flex:1;accent-color:var(--primary)}
.scroller{max-height:__H__px;overflow-y:auto;border-radius:16px}
.pin{position:sticky;top:0;z-index:2;background:#fff;padding:0 0 4px}
.reader .w{cursor:pointer;border-radius:4px;transition:color .12s,background .12s}
.reader .w.said{color:var(--primary)}
.reader .w.now{color:#fff!important;background:var(--primary)!important;text-decoration:none}
.media{display:none}.media.video{display:block;width:100%;max-height:260px;border-radius:12px;margin-bottom:10px;background:#000}
.hint{color:var(--muted);font:400 .85rem 'Lato',sans-serif;margin:0 0 8px}
</style>
<div class="pa-bar">
  <button id="play" aria-label="Play">▶</button>
  <input id="seek" type="range" min="0" max="1000" value="0" aria-label="Seek">
  <span id="time">0:00</span>
</div>
<p class="hint">Press play and follow along: each word turns blue as it is spoken. Click any word to jump to it.</p>
__MEDIA__
<div class="pin">__LEGEND__</div>
<div class="scroller" id="sc">__READER__</div>
<script>
const m=document.getElementById('m'),btn=document.getElementById('play'),seek=document.getElementById('seek'),
      tm=document.getElementById('time'),sc=document.getElementById('sc');
const words=[...document.querySelectorAll('.w[data-s]')].map(el=>({el,s:+el.dataset.s,e:+el.dataset.e}));
const fmt=t=>Math.floor(t/60)+':'+String(Math.floor(t%60)).padStart(2,'0');
let last=null;
function paint(){
  const t=m.currentTime;let cur=null;
  for(const w of words){w.el.classList.toggle('said',w.e<=t);if(t>=w.s&&t<w.e+0.12)cur=w.el;}
  if(cur!==last){if(last)last.classList.remove('now');if(cur){cur.classList.add('now');
    const r=cur.getBoundingClientRect(),b=sc.getBoundingClientRect();
    if(r.top<b.top+40||r.bottom>b.bottom-40)sc.scrollTo({top:cur.offsetTop-sc.clientHeight/2,behavior:'smooth'});}last=cur;}
  tm.textContent=fmt(t)+' / '+fmt(m.duration||0);
  if(m.duration)seek.value=Math.round(t/m.duration*1000);
}
function loop(){paint();if(!m.paused)requestAnimationFrame(loop);}
btn.onclick=()=>m.paused?m.play():m.pause();
m.onplay=()=>{btn.textContent='❚❚';btn.setAttribute('aria-label','Pause');loop();};
m.onpause=()=>{btn.textContent='▶';btn.setAttribute('aria-label','Play');paint();};
m.onended=m.onpause;m.onseeked=paint;m.onloadedmetadata=paint;
seek.oninput=()=>{if(m.duration)m.currentTime=seek.value/1000*m.duration;};
words.forEach(w=>w.el.addEventListener('click',()=>{m.currentTime=w.s;m.play();}));
</script>
"""


def render(profile: SpeechProfile, ann: Annotation, media: bytes | None, height: int = 460,
           mime: str | None = None, cut: frozenset[int] = frozenset()) -> bool:
    """Render the play-along player. Returns False (render nothing) if media is missing or too large."""
    if not media or len(media) > MAX_BYTES:
        return False
    suffix = Path(profile.original_name or '').suffix.lower()
    mime = mime or MIME.get(suffix, 'audio/wav')
    src = f'data:{mime};base64,{base64.b64encode(media).decode()}'
    tag = 'video' if mime.startswith('video') else 'audio'
    media_html = f'<{tag} id="m" class="media {tag}" preload="auto" src="{src}"></{tag}>'
    page = (_CSS % TOKENS) + _PLAYER.replace('__H__', str(height)).replace('__MEDIA__', media_html) \
        .replace('__READER__', transcript.reader_html(profile, ann, cut)) \
        .replace('__LEGEND__', transcript.legend_html(play_along=True, coached=bool(cut)))
    components.html(page, height=height + 210 + (270 if tag == 'video' else 0), scrolling=False)
    return True
