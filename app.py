"""Articulate — reference-led speech coaching."""
from __future__ import annotations
import os, html
from pathlib import Path
import streamlit as st
from dotenv import load_dotenv
from pipeline.runner import analyze
from pipeline.compare import compare
from pipeline.schemas import SpeechProfile
from storage import SessionStore

load_dotenv(Path(__file__).with_name('.env'))
st.set_page_config(page_title='Articulate · Speak with intention',page_icon='✳',layout='wide',initial_sidebar_state='expanded')
st.markdown('''<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
:root{--ink:#f2f0f8;--muted:#9693a5;--line:#262530;--lav:#b8a5ff;--panel:#15141b}
html,body,[class*="css"]{font-family:'DM Sans',sans-serif;color:var(--ink)}.stApp{background:radial-gradient(ellipse at 75% -20%,#302845 0%,#14131a 38%,#101015 100%)}
h1,h2,h3{font-family:'Manrope',sans-serif;letter-spacing:-.04em}h1{font-size:2.8rem!important} [data-testid="stSidebar"]{background:#111016;border-right:1px solid var(--line)}
[data-testid="stMetric"]{background:linear-gradient(145deg,#1b1923,#15141b);border:1px solid var(--line);padding:18px 20px;border-radius:16px}
[data-testid="stMetricValue"]{font-family:Manrope;font-weight:700}.stButton>button[kind="primary"]{background:#a992ff;color:#16121e;border:0;font-weight:700;border-radius:10px}
.stButton>button{border-radius:10px;border-color:#393543}.card{background:linear-gradient(145deg,#1b1923,#15141b);border:1px solid var(--line);padding:22px;border-radius:18px;margin:.5rem 0 1rem}.eyebrow{color:var(--lav);font-size:.73rem;letter-spacing:.15em;text-transform:uppercase;font-weight:700}.muted{color:var(--muted)}.finding{padding:12px 14px;border-left:2px solid var(--lav);background:#1b1922;border-radius:0 10px 10px 0;margin:8px 0}
</style>''',unsafe_allow_html=True)

def init_state():
    st.session_state.setdefault('reference',None);st.session_state.setdefault('references',{});st.session_state.setdefault('attempt_reference_ids',{});st.session_state.setdefault('attempts',[]);st.session_state.setdefault('store',SessionStore());st.session_state.setdefault('active_attempt',None);st.session_state.setdefault('last_error',None)

def heading(kicker,title,sub):
    st.markdown(f'<div class="eyebrow">{kicker}</div>',unsafe_allow_html=True);st.title(title);st.markdown(f'<div class="muted">{sub}</div>',unsafe_allow_html=True)

def profile_metrics(p: SpeechProfile):
    m=p.metrics
    cols=st.columns(4)
    for col,label,val,fmt in zip(cols,['Pace','Vocal range','Fillers','Pauses'],[m.pace_wpm,m.pitch_range_semitones,m.fillers_per_min,m.pauses_per_min],['{:.0f} WPM','{:.1f} st','{:.1f}/min','{:.1f}/min']):
        col.metric(label,'—' if val is None else fmt.format(val))

def run_analysis(uploaded,slot):
    if not uploaded:return None
    data=uploaded.getvalue();digest=__import__('hashlib').sha256(data).hexdigest()
    st.session_state[f'{slot}_audio']=data
    cache=st.session_state.setdefault('analysis_cache',{})
    key=(slot,digest)
    if key in cache:return cache[key]
    with st.spinner('Listening closely… transcribing and measuring delivery'):
        try:
            p=analyze(data,uploaded.name,uploaded.type);cache[key]=p;st.session_state.store.save(p);return p
        except Exception as exc:
            st.error(str(exc));return None

def practice():
    heading('PRACTICE ROOM','Learn from a voice you admire','Upload a reference, then record your own delivery. Your voice stays yours.')
    left,right=st.columns([1,1],gap='large')
    with left:
        st.markdown('<div class="card"><div class="eyebrow">01 · Reference speaker</div><h3>Choose your north star</h3><p class="muted">A speech, presentation or interview clip up to 3 minutes.</p></div>',unsafe_allow_html=True)
        ref_name=st.text_input('Speaker name',placeholder='e.g. Brené Brown')
        ref_file=st.file_uploader('Reference recording',type=['wav','mp3','m4a','mp4','mov'],key='reference_upload')
        if ref_file and st.button('Analyze reference',type='primary',use_container_width=True):
            p=run_analysis(ref_file,'reference')
            if p:
                st.session_state.reference=p;st.session_state.references[p.recording_id]=p;st.session_state.active_reference_id=p.recording_id
                st.success(f'Reference analyzed · {ref_name or "Speaker"}')
        if st.session_state.reference:
            st.caption(f'✓ Reference ready · {st.session_state.reference.metrics.duration_s:.0f}s · {st.session_state.reference.metrics.word_count} words')
            if st.session_state.get('reference_audio'):
                st.video(st.session_state.reference_audio) if st.session_state.reference.original_name.lower().endswith(('.mp4','.mov')) else st.audio(st.session_state.reference_audio)
    with right:
        st.markdown('<div class="card"><div class="eyebrow">02 · Your take</div><h3>Keep your own voice</h3><p class="muted">Try the same passage. Analysis starts only when you choose.</p></div>',unsafe_allow_html=True)
        tab_up,tab_mic=st.tabs(['Upload a recording','Record here'])
        with tab_up: attempt=st.file_uploader('Your recording',type=['wav','mp3','m4a','mp4','mov'],key='attempt_upload')
        with tab_mic: attempt=st.audio_input('Record your speech')
        if st.button('Analyze my speech',type='primary',use_container_width=True,key='analyze_attempt'):
            if not st.session_state.reference: st.warning('Analyze a reference recording first.')
            elif not attempt: st.warning('Add a recording to begin.')
            else:
                p=run_analysis(attempt,'attempt')
                if p:
                    st.session_state.attempts.append(p);st.session_state.active_attempt=p.recording_id
                    ref_id=st.session_state.reference.recording_id
                    st.session_state.attempt_reference_ids[p.recording_id]=ref_id
                    st.session_state.comparison=compare(st.session_state.reference,p);st.session_state.store.save(p,st.session_state.comparison)
                    st.success('Your analysis is ready. Open Analysis for your comparison.')
    st.markdown('<div class="card"><span class="muted">Private by default · Audio is analyzed on demand and kept in this browser session only.</span></div>',unsafe_allow_html=True)

def analysis():
    heading('YOUR ANALYSIS','Technique, with the evidence','A transparent comparison of measured delivery patterns. This is not a rating of your voice.')
    attempt=next((p for p in st.session_state.attempts if p.recording_id==st.session_state.active_attempt),None)
    ref_id=st.session_state.attempt_reference_ids.get(st.session_state.active_attempt)
    ref=st.session_state.references.get(ref_id,st.session_state.reference)
    if not ref or not attempt: st.info('Analyze both a reference and your recording in Practice to see the comparison.');return
    result=compare(ref,attempt);a,b,c=st.columns([1,1,1]);a.metric('Delivery similarity','—' if result.score is None else f'{result.score:.0f}%');b.metric('Metric coverage',f'{result.coverage:.0%}');c.metric('Words analyzed',attempt.metrics.word_count)
    st.caption('Similarity describes measured delivery techniques against this reference. Coverage is the share of weighted dimensions available in both recordings.')
    st.subheader('Your delivery beside the reference')
    import pandas as pd
    rows=[{'Dimension':d.name,'Reference':d.reference_value,'Your take':d.attempt_value,'Similarity':d.similarity} for d in result.dimensions]
    st.dataframe(pd.DataFrame(rows).set_index('Dimension'),use_container_width=True)
    st.subheader('Three things to try next')
    if result.recommendations:
        for rec in result.recommendations: st.markdown(f'<div class="card"><div class="eyebrow">TRY THIS</div><h3>{html.escape(rec.title)}</h3><p>{html.escape(rec.evidence)}</p><p class="muted">{html.escape(rec.exercise)}</p></div>',unsafe_allow_html=True)
    else: st.success('No clear delivery gap is supported by the available measurements. Keep practicing and compare another take.')
    profile_metrics(attempt)

def timeline():
    heading('SPEECH TIMELINE','Hear the moments that matter','Play the original recording and jump to timestamped observations.')
    p=next((p for p in st.session_state.attempts if p.recording_id==st.session_state.active_attempt),None)
    if not p: st.info('Your analyzed speech will appear here.');return
    audio=st.session_state.get('attempt_audio')
    if audio:
        st.video(audio) if p.original_name.lower().endswith(('.mp4','.mov')) else st.audio(audio)
    else: st.caption('Upload or record a take in Practice to load its playback in this session.')
    st.markdown('**Transcript**')
    chunks=[]
    for t in p.tokens:
        word=html.escape(t.text)
        if any(f.first_word_id==t.word_id for f in p.findings): chunks.append(f'<mark style="background:#4a3c67;color:#fff;border-radius:4px;padding:2px">{word}</mark>')
        else:chunks.append(word)
    st.markdown('<div class="card" style="line-height:2.1">'+' '.join(chunks)+'</div>',unsafe_allow_html=True)
    for f in p.findings:
        st.markdown(f'<div class="finding"><b>{f.start_s:0.1f}s · {html.escape(f.message)}</b><br/><span class="muted">{html.escape(f.suggestion)}</span></div>',unsafe_allow_html=True)
    if p.quality_notes:
        for note in p.quality_notes: st.caption('ⓘ '+note)
    if p.tokens:
        from plotly.subplots import make_subplots
        import plotly.graph_objects as go
        ts=[t.start_s for t in p.tokens if t.kind=='word']
        words=[t for t in p.tokens if t.kind=='word']
        fig=make_subplots(rows=3,cols=1,shared_xaxes=True,vertical_spacing=.12,subplot_titles=('Pitch · Hz','Relative loudness · dB','Speaking pace · WPM'))
        fig.add_trace(go.Scatter(x=[t.start_s for t in words],y=[t.f0_hz for t in words],name='Pitch',mode='lines+markers',connectgaps=False,line={'color':'#b8a5ff'}),row=1,col=1)
        fig.add_trace(go.Scatter(x=[t.start_s for t in words],y=[t.rms_rel_db for t in words],name='Relative loudness',mode='lines+markers',connectgaps=False,line={'color':'#78c8bd'}),row=2,col=1)
        pace_x=[];pace_y=[]
        for center in range(10,int(p.duration_s)+1,5):
            count=sum(1 for t in words if center-10<=t.start_s<center+10)
            pace_x.append(center);pace_y.append(count*3.0)
        if words and not pace_x: pace_x=[p.duration_s/2];pace_y=[p.metrics.pace_wpm]
        fig.add_trace(go.Scatter(x=pace_x,y=pace_y,name='20s rolling pace',mode='lines+markers',line={'color':'#f2bd78'}),row=3,col=1)
        fig.update_layout(height=520,template='plotly_dark',paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',margin=dict(l=10,r=10,t=45,b=10),showlegend=False)
        fig.update_xaxes(title_text='Time · seconds',row=3,col=1)
        st.plotly_chart(fig,use_container_width=True)

def progress():
    heading('YOUR PRACTICE','Small changes add up','Every point below comes from an analyzed take in this session.')
    attempts=st.session_state.attempts
    if not attempts: st.info('Your analyzed attempts will build a private, session-only progress view here.');return
    import pandas as pd
    ref=st.session_state.reference
    rows=[]
    for i,p in enumerate(attempts,1):
        paired_ref=st.session_state.references.get(st.session_state.attempt_reference_ids.get(p.recording_id))
        result=compare(paired_ref,p) if paired_ref else None
        rows.append({'Take':i,'Date':p.original_name,'Similarity':result.score if result else None,'Pace (WPM)':p.metrics.pace_wpm,'Fillers/min':p.metrics.fillers_per_min,'Pitch range (st)':p.metrics.pitch_range_semitones})
    frame=pd.DataFrame(rows);st.dataframe(frame,use_container_width=True,hide_index=True)
    vals=frame['Similarity'].dropna()
    if len(vals):
        import plotly.express as px
        st.plotly_chart(px.line(frame.dropna(subset=['Similarity']),x='Take',y='Similarity',markers=True,title='Delivery similarity · same reference'),use_container_width=True)
    st.caption('Each take is scored against the reference used for that analysis. Session data clears when this browser session ends.')

init_state()
with st.sidebar:
    st.markdown('<div style="font-family:Manrope;font-size:1.5rem;font-weight:800;letter-spacing:-.06em">✳ articulate</div><div class="muted" style="font-size:.85rem;margin:0 0 2rem">Speak like the people who inspire you.</div>',unsafe_allow_html=True)
    view=st.radio('Workspace',['Practice','Analysis','Timeline','Progress'],label_visibility='collapsed')
    st.markdown('<div style="position:fixed;bottom:24px;color:#777481;font-size:.75rem">YOUR VOICE. MORE INTENTION.</div>',unsafe_allow_html=True)
{'Practice':practice,'Analysis':analysis,'Timeline':timeline,'Progress':progress}[view]()
