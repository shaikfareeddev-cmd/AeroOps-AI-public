"""AeroOps AI | Cinematic airport research interface.
Replace frontend/analytics.py only. Existing data and backend are unchanged.
Media is credited in the interface. Local fallback files are optional.
"""
from pathlib import Path
import base64
import math
import html
import hashlib
from urllib.parse import quote
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="AeroOps | Aviation Intelligence", page_icon="✈", layout="wide", initial_sidebar_state="collapsed")
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed" / "ml"
ASSETS = ROOT / "frontend" / "assets"
SIMULATOR = "http://localhost:8765/frontend/ber_simulator.html"

# Wikimedia's public file paths are content-name hashes, not guessed photo IDs.
def commons_file(name):
    return "https://commons.wikimedia.org/wiki/File:" + quote(name.replace(" ", "_"))

def media_url(name, variant=None):
    name = name.replace(" ", "_")
    digest = hashlib.md5(name.encode("utf-8")).hexdigest()
    part = f"{digest[0]}/{digest[:2]}/{quote(name)}"
    base = "https://upload.wikimedia.org/wikipedia/commons/"
    if variant:
        return base + "transcoded/" + part + "/" + quote(name) + "." + variant
    return base + part

TAKEOFF = "Flughafen BER 20260623 Abflug Embraer 190 Helvetic Airways.webm"
LANDING = "Boeing 787-9 (c-n 66831, D-ABPU) 2026-04-06 Andre Gerwing Collection ID 028211.jpg"
TERMINAL = "Flughafen BER 20260623 Terminal 1 01.jpg"
APRON = "Berlin Brandenburg Airport Lufthansa Airbus A320-271N D-AINZ (DSC02642).jpg"
LANDING_FILM = "https://www.youtube.com/watch?v=QBJi5_rrVRA&t=495s"
AERIAL_FILM = "https://www.youtube.com/watch?v=YdpkkpasBdk"

def local_or_remote(filename, remote, mime="image/jpeg", max_mb=24):
    p = ASSETS / filename
    try:
        if p.is_file() and 0 < p.stat().st_size <= max_mb * 1024**2:
            return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode("ascii")
    except OSError:
        pass
    return remote

photo_landing = local_or_remote("ber_landing.jpg", "https://thumb.wikimedia.org/wikipedia/commons/thumb/e/e6/Boeing_787-9_%28c-n_66831%2C_D-ABPU%29_2026-04-06_Andre_Gerwing_Collection_ID_028211.jpg/1280px-Boeing_787-9_%28c-n_66831%2C_D-ABPU%29_2026-04-06_Andre_Gerwing_Collection_ID_028211.jpg")
photo_terminal = local_or_remote("ber_terminal.jpg", "https://thumb.wikimedia.org/wikipedia/commons/thumb/e/e9/Flughafen_BER_20260623_Terminal_1_01.jpg/1280px-Flughafen_BER_20260623_Terminal_1_01.jpg")
photo_apron = local_or_remote("ber_a320.jpg", media_url(APRON))
# Use a compressed HD rendition rather than the 119 MB original.
# The player falls back to 480p and then the arrival still if playback fails.
video_takeoff = local_or_remote("ber_takeoff.webm", media_url(TAKEOFF, "1080p.vp9.webm"), "video/webm")
video_hd = media_url(TAKEOFF, "480p.vp9.webm")

st.markdown("""<style>
:root{--ink:#172d40;--muted:#527082;--line:#dce6eb;--accent:#007c83;}
.stApp,[data-testid="stAppViewContainer"]{background:#f6f8fa;color:#172d40;}
[data-testid="stHeader"]{background:rgba(246,248,250,.94);}
[data-testid="stSidebar"]{background:#edf3f6;border-right:1px solid #dce6eb;}
.block-container{max-width:1500px;padding-top:1.55rem;padding-bottom:3rem;}
.stApp h1,.stApp h2,.stApp h3{color:#172d40;letter-spacing:-.7px;}
.stApp [data-testid="stCaptionContainer"] p{color:#527082;}
.ao-brand{display:flex;align-items:center;justify-content:space-between;gap:14px;margin:0 0 6px;flex-wrap:wrap;}
.ao-logo{display:flex;align-items:center;gap:12px;color:#0b293b;font-size:26px;font-weight:800;letter-spacing:-1px;}.ao-logo b{color:#007c83;}.ao-symbol{width:37px;height:37px;border-radius:11px;background:#0d3447;color:white;display:grid;place-items:center;font-size:21px;}
.ao-status{font-size:10px;font-weight:700;letter-spacing:1.8px;color:#527082;}.ao-dot{display:inline-block;width:7px;height:7px;border-radius:100%;background:#008f88;margin-right:8px;}
[data-testid="stRadio"] [role="radiogroup"]{display:flex;flex-wrap:wrap;gap:6px;border-bottom:1px solid #dce6eb;padding:3px 0 12px;}
[data-testid="stRadio"] [role="radiogroup"] label{background:transparent;border-radius:9px;padding:8px 13px;transition:background .22s ease,transform .22s ease;border:1px solid transparent;}
[data-testid="stRadio"] [role="radiogroup"] label:hover{background:#e5eff1;transform:translateY(-2px);}
[data-testid="stRadio"] [role="radiogroup"] label:has(input:checked){background:#0d3447;border-color:#0d3447;}
[data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) p{color:white!important;}
[data-testid="stMetric"]{background:white;border:1px solid #dce6eb;border-radius:15px;padding:17px 19px;min-height:108px;box-shadow:0 5px 16px #16394d06;transition:transform .24s ease,box-shadow .24s ease;}
[data-testid="stMetric"]:hover{transform:translateY(-4px);box-shadow:0 12px 25px #16394d12;}
[data-testid="stMetricValue"]{color:#007c83;font-size:clamp(1.25rem,2.4vw,2.1rem);}
[data-testid="stMetricLabel"] p{color:#527082!important;font-size:.81rem;}
[data-testid="stExpander"]{background:white;border:1px solid #dce6eb;border-radius:12px;}
.ao-section{margin:20px 0 12px;border-left:3px solid #007c83;padding:2px 0 2px 14px;animation:ao-in .55s both;}.ao-section small{display:block;color:#007c83;font-size:10px;font-weight:800;letter-spacing:2px;}.ao-section strong{display:block;color:#172d40;font-size:29px;line-height:1.35;letter-spacing:-.6px;}
.ao-highlight{background:linear-gradient(112deg,#0e3447,#0b5356);border-radius:16px;padding:24px 28px;margin:14px 0 18px;animation:ao-in .65s both;}.ao-highlight small{color:#a7e8e1;letter-spacing:1.5px;font-weight:700;}.ao-highlight .big{font-size:clamp(30px,5vw,53px);font-weight:800;color:#fff;letter-spacing:-1.6px;line-height:1.25;}.ao-highlight p{margin:6px 0 0;color:#d4edea;font-size:13px;}
.ao-bars{background:#fff;border:1px solid #dce6eb;border-radius:15px;padding:20px;margin:12px 0 18px;}.ao-bar-label{display:flex;justify-content:space-between;gap:12px;font-size:13px;color:#36566a;margin:13px 0 6px;}.ao-track{background:#e3edf1;height:13px;border-radius:7px;overflow:hidden;}.ao-fill{height:100%;border-radius:7px;transform-origin:left;animation:ao-grow .85s ease-out both;}
.ao-gallery{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:15px;margin:14px 0 20px;}.ao-card{overflow:hidden;background:#fff;border:1px solid #dce6eb;border-radius:15px;animation:ao-in .65s both;}.ao-card figure{position:relative;margin:0;height:clamp(160px,19vw,300px);overflow:hidden;background:#193b50;}.ao-card img{width:100%;height:100%;object-fit:cover;transition:transform .6s cubic-bezier(.2,.7,.2,1);}.ao-card:hover img{transform:scale(1.06);}.ao-card .body{padding:18px;}.ao-card h3{font-size:20px;margin:0 0 5px;}.ao-card p{color:#527082;font-size:13px;margin:0;}.ao-card small{display:block;font-size:10px;margin-top:12px;color:#527082;}.ao-card a{color:#007c83;}
@keyframes ao-in{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:translateY(0)}}@keyframes ao-grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@media(prefers-reduced-motion:reduce){.ao-section,.ao-highlight,.ao-fill,.ao-card{animation:none!important;}*{transition:none!important;}}
@media(max-width:720px){.ao-gallery{grid-template-columns:1fr;}.ao-card figure{height:230px;}.ao-status{letter-spacing:.7px;}}
</style>""", unsafe_allow_html=True)

# Every number below is derived from existing CSV results except documented dataset totals.
def load(name, required=(), dates=()):
    p = DATA / name
    try:
        frame = pd.read_csv(p, parse_dates=list(dates))
        missing = set(required) - set(frame.columns)
        if missing or frame.empty:
            raise ValueError(f"missing columns: {sorted(missing)}" if missing else "empty file")
        return frame, None
    except (OSError, ValueError, pd.errors.ParserError) as e:
        return None, f"{name}: {e}"

validation, ev = load("validation_results.csv", ["Model", "MAE"])
test, et = load("test_metrics.csv")
importance, ei = load("feature_importance.csv", ["Feature", "Importance"])
traffic, ef = load("test_predictions.csv", ["hour", "target", "predicted", "baseline"], ["hour"])
risk, er = load("monte_carlo_corrected.csv", ["closure_minutes", "total_delay"])
recovery, eo = load("dynamic_optimization.csv", ["closure_minutes", "baseline_delay", "optimised_delay", "minutes_saved"])
validated, ex = load("validated_optimization.csv", ["scenario", "closure_minutes", "separation", "fixed_delay", "closure_aware_delay", "dynamic_delay"])

st.sidebar.markdown("### AeroOps AI")
st.sidebar.caption("RESEARCH CONTROL CENTRE · JAN 2025")
cost = st.sidebar.slider("Cost proxy per delay minute (€)", 50, 200, 130, 5)
separation = st.sidebar.selectbox("Separation assumption (min)", [2, 3, 4], index=1)
show_motion = st.sidebar.toggle("Motion and background film", value=True)
st.sidebar.info("Historical replay and hypothetical disruptions. Not connected to live airport control.")



# The full-size hero uses actual moving footage, not an animated aircraft icon.
# YouTube footage is played in the original player only, with visible controls.
def cinematic_hero():
    poster = photo_landing
    # JSON serialization is safe for these fixed source strings and optional local media.
    import json
    config = json.dumps({"takeoff": video_takeoff, "hd": video_hd, "poster": poster, "motion": bool(show_motion)}).replace("<", "\\u003c")
    markup = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><style>
    *{box-sizing:border-box}body{margin:0;font:15px system-ui,Segoe UI,sans-serif;color:white;background:transparent}a{color:inherit}button{font:inherit;cursor:pointer}button:focus-visible,a:focus-visible{outline:3px solid #86e8df;outline-offset:3px}
    .cinema{position:relative;isolation:isolate;overflow:hidden;border-radius:20px;background:#0b2537;height:clamp(440px,65vw,590px)}
    .poster,.film{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:center;z-index:-3}.poster{opacity:1;transition:opacity .7s ease}.film{opacity:0;transition:opacity .9s ease;object-position:center 55%}.film.ready{opacity:1}.shade{position:absolute;inset:0;z-index:-2;background:linear-gradient(90deg,rgba(5,20,34,.91),rgba(6,23,37,.58) 40%,rgba(6,23,37,.03) 82%),linear-gradient(0deg,#071d30bb,transparent 35%)}
    .intro{position:absolute;left:5.2%;top:12%;max-width:735px;width:70%;animation:arrive .85s ease both}.tag{display:inline-flex;align-items:center;gap:10px;font-size:11px;font-weight:700;letter-spacing:2.6px;text-transform:uppercase;color:#b9f1ea}.tag:before{content:'';width:28px;height:2px;background:#77d9d0}.intro h1{font-size:clamp(39px,5.3vw,75px);line-height:.99;letter-spacing:-.065em;font-weight:650;margin:20px 0}.intro h1 span{display:block;color:#c7f7ef}.intro p{max-width:460px;color:#ecf6f8;font-size:clamp(14px,1.5vw,18px);line-height:1.55;margin-bottom:24px}.pill{display:inline-block;background:#ffffff16;border:1px solid #ffffff50;border-radius:99px;padding:8px 14px;font-size:11px;letter-spacing:.7px;backdrop-filter:blur(8px)}
    .toplabel{position:absolute;right:4%;top:5%;font-size:11px;letter-spacing:2px;background:#071e32a6;border:1px solid #ffffff40;border-radius:40px;padding:10px 15px;backdrop-filter:blur(8px)}
    .controls{position:absolute;left:5.2%;right:5.2%;bottom:6%;display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;z-index:5}.scene-buttons{display:flex;gap:7px;flex-wrap:wrap}.scene-buttons button,#pause{color:white;background:#0e283bc9;border:1px solid #ffffff55;border-radius:100px;padding:11px 16px;font-size:12px;font-weight:650;transition:transform .2s,background .2s;backdrop-filter:blur(10px)}.scene-buttons button:hover,#pause:hover{transform:translateY(-2px);background:#23576a}.scene-buttons button[aria-pressed=true]{background:#e5faf5;color:#103344;border-color:#e5faf5}.scene-buttons button:disabled,#pause:disabled{opacity:.5;cursor:default;transform:none}.filmnote{font-size:11px;color:#c7e0e9;text-align:right;max-width:230px}
    .player{display:none;position:absolute;inset:0 0 91px;background:#000;z-index:3}.player.open{display:block;animation:arrive .4s both}.player iframe{width:100%;height:100%;border:0}.cinema.watch .intro,.cinema.watch .toplabel,.cinema.watch .shade{visibility:hidden}.cinema.watch .controls{bottom:3.6%}.cinema.watch .film,.cinema.watch .poster{visibility:hidden}
    .credit{display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;padding:9px 3px;color:#476679;font-size:10px;line-height:1.5}.credit a{text-decoration:underline;color:#176672}.credit span{max-width:780px}.credit .watchlink{white-space:nowrap}
    @keyframes arrive{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:translateY(0)}}@media(prefers-reduced-motion:reduce){*,*::before{animation:none!important;transition:none!important}}
    @media(max-width:680px){.cinema{height:520px}.intro{top:12%;width:87%;left:5%}.intro h1{font-size:39px;margin:17px 0}.intro .pill{display:none}.intro p{font-size:14px;max-width:310px}.toplabel{font-size:9px}.controls{left:4%;right:4%;bottom:4%;gap:8px}.filmnote{text-align:left;max-width:100%}.scene-buttons button,#pause{padding:9px 11px}.shade{background:linear-gradient(90deg,#061725d9,#06172548),linear-gradient(0deg,#061725dc,transparent)}.player{bottom:125px}}
    </style></head><body><main class="cinema" id="cinema">
    <img class="poster" id="poster" alt="Lufthansa Boeing 787 arriving at a major European airport">
    <video class="film" id="film" muted loop playsinline preload="metadata" aria-label="Real aircraft departing a major European airport"></video><div class="shade"></div>
    <div class="toplabel">AIRPORT &nbsp; • &nbsp; RESEARCH</div>
    <div class="intro"><div class="tag">Aviation intelligence platform</div><h1>Every minute.<span>Every movement.</span></h1><p>Forecast traffic. Understand disruption. Explore smarter recovery decisions for a major European airport.</p><span class="pill">Historical data · simulated decisions · real airport footage</span></div>
    <div class="player" id="player"></div>
    <div class="controls"><div class="scene-buttons" aria-label="Airport films"><button type="button" data-scene="takeoff" aria-pressed="true">01 &nbsp; Takeoff</button><button type="button" data-scene="landing" aria-pressed="false">02 &nbsp; Landing</button><button type="button" data-scene="aerial" aria-pressed="false">03 &nbsp; Aerial</button><button type="button" id="pause" aria-label="Pause background film">Pause</button></div><div class="filmnote" id="filmnote" role="status">Loading departure film…</div></div></main>
    <div class="credit"><span id="credits">Takeoff footage: NutzerAusBerlin / Wikimedia Commons (CC0). Poster: André Gerwing (CC BY-SA 4.0), cropped for display.</span><a id="watchlink" class="watchlink" target="_blank" rel="noopener noreferrer" href="https://commons.wikimedia.org/wiki/File:Flughafen_BER_20260623_Abflug_Embraer_190_Helvetic_Airways.webm">Open original film ↗</a></div>
    <script>const cfg=__CONFIG__;const root=document.getElementById('cinema'),v=document.getElementById('film'),poster=document.getElementById('poster'),player=document.getElementById('player'),pause=document.getElementById('pause'),note=document.getElementById('filmnote'),credit=document.getElementById('credits'),link=document.getElementById('watchlink');const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;let scene='takeoff',attempt=0,started=false;poster.onerror=()=>{poster.style.visibility='hidden'};poster.src=cfg.poster;v.muted=true;v.defaultMuted=true;
    const clips={landing:{id:'QBJi5_rrVRA',start:495,end:535,label:'Landing • original YouTube player',url:'https://www.youtube.com/watch?v=QBJi5_rrVRA&t=495s',credit:'Landing footage: HD Melbourne Aviation. Original YouTube player; no copied video.'},aerial:{id:'YdpkkpasBdk',start:0,end:0,label:'Official aerial footage • 2024',url:'https://www.youtube.com/watch?v=YdpkkpasBdk',credit:'Aerial footage: the airport operator, summer 2024. Official YouTube player.'}};
    function play(){if(scene!=='takeoff')return;started=true;if(!v.getAttribute('src')){v.src=cfg.takeoff;v.load()}note.textContent='Loading departure film…';v.play().catch(()=>{if(scene==='takeoff'&&!v.error){note.textContent='Press Play to start the background film.';pause.textContent='Play'}})}
    function stop(){v.pause();pause.textContent='Play'}
    v.addEventListener('playing',()=>{if(scene!=='takeoff')return;v.classList.add('ready');note.textContent='Departure • 23 June 2026';pause.textContent='Pause'});
    v.addEventListener('pause',()=>{if(scene==='takeoff')pause.textContent='Play'});
    v.addEventListener('error',()=>{if(scene!=='takeoff')return;if(attempt===0&&cfg.hd!==cfg.takeoff){attempt=1;v.src=cfg.hd;v.load();if(started)v.play().catch(()=>{});return}v.classList.remove('ready');note.textContent='Film unavailable • showing a real arrival photo';pause.textContent='Retry';});
    function choose(next){if(!['takeoff','landing','aerial'].includes(next))return;scene=next;document.querySelectorAll('[data-scene]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.scene===scene)));player.replaceChildren();if(scene==='takeoff'){root.classList.remove('watch');player.classList.remove('open');pause.disabled=false;link.href='https://commons.wikimedia.org/wiki/File:Flughafen_BER_20260623_Abflug_Embraer_190_Helvetic_Airways.webm';credit.innerHTML='Takeoff: NutzerAusBerlin / Wikimedia Commons (<a href="https://creativecommons.org/publicdomain/zero/1.0/" target="_blank" rel="noopener">CC0</a>). Poster: <a href="https://commons.wikimedia.org/wiki/File:Boeing_787-9_(c-n_66831,_D-ABPU)_2026-04-06_Andre_Gerwing_Collection_ID_028211.jpg" target="_blank" rel="noopener">André Gerwing</a> (<a href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank" rel="noopener">CC BY-SA 4.0</a>), cropped for display.';if(cfg.motion&&!reduced){play()}else{stop();note.textContent='Background paused • press Play to enable'}}else{stop();root.classList.add('watch');player.classList.add('open');pause.disabled=true;const c=clips[scene],f=document.createElement('iframe');f.title=c.label;f.allow='autoplay; encrypted-media; picture-in-picture; fullscreen';f.allowFullscreen=true;f.referrerPolicy='strict-origin-when-cross-origin';f.src='https://www.youtube-nocookie.com/embed/'+c.id+'?autoplay=1&mute=1&playsinline=1&start='+c.start+(c.end?'&end='+c.end:'');player.append(f);credit.textContent=c.credit;note.textContent=c.label;link.href=c.url}}
    document.querySelectorAll('[data-scene]').forEach(b=>b.addEventListener('click',()=>choose(b.dataset.scene)));pause.addEventListener('click',()=>{if(scene!=='takeoff')return;if(v.paused){if(v.error){attempt=0;v.removeAttribute('src');v.load()}play()}else{stop();note.textContent='Background paused'}});document.addEventListener('visibilitychange',()=>{if(document.hidden&&scene==='takeoff')stop()});choose('takeoff');</script></body></html>"""
    components.html(markup.replace("__CONFIG__", config), height=635, scrolling=False)


def show_gallery():
    cards = [
        (photo_landing, "Arrival", "Lufthansa Boeing 787-9 on approach, April 2026.", LANDING, "André Gerwing", "https://creativecommons.org/licenses/by-sa/4.0/", "CC BY-SA 4.0"),
        (photo_apron, "Airside operations", "Lufthansa A320neo photographed at the airport.", APRON, "MarcelX42", "https://creativecommons.org/licenses/by-sa/4.0/", "CC BY-SA 4.0"),
        (photo_terminal, "Inside Terminal 1", "The passenger terminal at a major European airport, June 2026.", TERMINAL, "NutzerAusBerlin", "https://creativecommons.org/publicdomain/zero/1.0/", "CC0"),
    ]
    out = '<div class="ao-gallery">'
    for src, title, caption, original, author, license_url, license_label in cards:
        out += f'<article class="ao-card"><figure><img loading="lazy" src="{html.escape(src, quote=True)}" alt="{html.escape(title)}"></figure><div class="body"><h3>{html.escape(title)}</h3><p>{html.escape(caption)}</p><small><a href="{commons_file(original)}" target="_blank" rel="noopener">{html.escape(author)} / Wikimedia Commons</a> · <a href="{license_url}" target="_blank" rel="noopener">{license_label}</a> · Display cropped.</small></div></article>'
    st.markdown(out + '</div>', unsafe_allow_html=True)


def section(tag, title):
    st.markdown(f'<div class="ao-section"><small>{html.escape(tag)}</small><strong>{html.escape(title)}</strong></div>', unsafe_allow_html=True)

def num(v, digits=0):
    return f"{v:,.{digits}f}" if math.isfinite(float(v)) else "—"

def sums(frame, base, opt):
    b, o = float(frame[base].sum()), float(frame[opt].sum())
    return b, o, b-o, (100*(b-o)/b if b else 0.0)

def bars(items, suffix=" min", prefix=""):
    peak = max([abs(float(v)) for _, v, _ in items] + [1])
    body = '<div class="ao-bars">'
    for label, value, color in items:
        width = min(100, max(0, abs(float(value))/peak*100))
        body += f'<div class="ao-bar-label"><span>{html.escape(label)}</span><b>{prefix}{num(value)}{suffix}</b></div><div class="ao-track"><div class="ao-fill" style="width:{width:.2f}%;background:{color}"></div></div>'
    st.markdown(body + '</div>', unsafe_allow_html=True)

def show_issue(error):
    st.warning(error)



if not show_motion:
    st.markdown('<style>.ao-section,.ao-highlight,.ao-fill,.ao-card{animation:none!important;}*{transition:none!important;}</style>', unsafe_allow_html=True)
st.markdown('<div class="ao-brand"><div class="ao-logo"><span class="ao-symbol">✈</span>AeroOps<b>AI</b></div><div class="ao-status"><i class="ao-dot"></i> EUROPEAN HUB AIRPORT / INDEPENDENT RESEARCH PROTOTYPE</div></div>', unsafe_allow_html=True)
page = st.radio("Site navigation", ["Overview", "Airport", "Forecasting", "Risk", "Recovery", "Research"], horizontal=True, label_visibility="collapsed", key="ao_site_page")
# Aggregates used by both Overview and Recovery pages.
if recovery is not None:
    base, opt, saved, reduction = sums(recovery, "baseline_delay", "optimised_delay")

if page == "Overview":
    cinematic_hero()
    a,b,c,d = st.columns(4)
    a.metric("Observed movements", "12,735")
    b.metric("Arrivals", "6,503")
    c.metric("Departures", "6,232")
    d.metric("Raw European flight records", "1,036,088")

    if recovery is not None:
        base, opt, saved, reduction = sums(recovery, "baseline_delay", "optimised_delay")
        st.markdown(f'''<div class="ao-highlight"><small>INITIAL EXPERIMENT · FIXED ALLOCATION COMPARATOR</small><div class="big">€{num(saved*cost)} <span style="font-size:.39em;color:#a5d9d4;font-weight:500;letter-spacing:0">{'potential savings' if saved >= 0 else 'net additional cost'}</span></div><p>{num(saved)} net simulated minutes avoided · {num(reduction,2)}% reduction · {len(recovery)} hypothetical scenarios · €{cost}/min illustrative cost proxy. Not actual airline savings.</p></div>''', unsafe_allow_html=True)
    else:
        show_issue(eo)
    section("01 / PLATFORM OVERVIEW", "Operational intelligence, at a glance")
    a,b,c = st.columns(3)
    a.metric("Forecasting approaches", len(validation) if validation is not None else "—")
    b.metric("Risk scenarios", len(risk) if risk is not None else "—")
    c.metric("Recovery scenarios", len(recovery) if recovery is not None else "—")
    if recovery is not None:
        l,r = st.columns([1.2,1])
        with l:
            st.subheader("Runway recovery performance")
            bars([("Fixed allocation",base,"#7795b6"),("Dynamic allocation",opt,"#008f88")])
            st.caption("Initial simplified scheduling model; fixed alternating allocation baseline.")
        with r:
            st.subheader("Key experimental outcomes")
            a,b = st.columns(2)
            a.metric("Simulated minutes saved", num(saved))
            b.metric("Delay reduction", num(reduction,2)+"%")
            st.metric("Improved scenarios", f"{int((recovery.minutes_saved>0).sum())}/{len(recovery)}")
    if validated is not None:
        checked = validated[validated.separation == separation]
        if not checked.empty:
            vbase,vopt,vsaved,vred = sums(checked,"closure_aware_delay","dynamic_delay")
            st.info(f"Stronger closure-aware comparison ({separation} min separation): {num(vsaved)} net minutes saved, {num(vred,2)}% reduction. See Recovery for details.")
    st.caption("Explore the navigation above to inspect the data, model evaluation and scheduling comparisons.")

    section("02 / AT THE AIRPORT", "A closer look at the airport")
    show_gallery()

if page == "Airport":
    section("02 / AIRPORT DIGITAL TWIN", "Case-study airport")
    show_gallery()
    st.markdown("### Airport film library")
    film = st.selectbox("Choose a film", ["Takeoffs and landings", "Official aerial footage 1", "Official aerial footage 2"], key="film_library")
    film_urls = {"Takeoffs and landings": "https://www.youtube.com/watch?v=QBJi5_rrVRA", "Official aerial footage 1": "https://www.youtube.com/watch?v=YdpkkpasBdk", "Official aerial footage 2": "https://www.youtube.com/watch?v=Sp-tKTUAYx4"}
    if st.toggle("Load video player", value=False, key="library_video"):
        st.video(film_urls[film])
    st.markdown(f"[Watch the selected film on YouTube]({film_urls[film]})")
    st.caption("Official aerial films: the airport operator, summer 2024. Takeoff/landing film: HD Melbourne Aviation. Embedded from the original publishers; footage is not part of the January 2025 dataset.")
    st.divider()
    st.markdown("### Interactive airport simulation")
    st.caption("Start the local simulator server on port 8765 and the existing backend on port 8000, if required by the simulator.")
    st.markdown(f"[Open full-screen simulator]({SIMULATOR})")
    if st.toggle("Load interactive 3D airport", value=False, key="airport3d"):
        components.iframe(SIMULATOR, height=720, scrolling=False)
    else:
        st.info("3D replay is off by default to save GPU and memory. Enable it when presenting.")

if page == "Forecasting":
    section("03 / PREDICTIVE ANALYTICS", "Traffic forecasting & model evaluation")
    a,b = st.columns(2)
    with a:
        st.subheader("Validation performance")
        if validation is not None:
            st.bar_chart(validation.set_index("Model")["MAE"], color="#62cbd5")
            st.dataframe(validation, hide_index=True)
        else: show_issue(ev)
    with b:
        st.subheader("Initial held-out test results")
        if test is not None: st.dataframe(test, hide_index=True)
        else: show_issue(et)
        if importance is not None:
            st.subheader("Random Forest feature importance")
            st.bar_chart(importance.sort_values("Importance",ascending=False).set_index("Feature")["Importance"], color="#5689c7")
        else: show_issue(ei)
    st.subheader("Observed traffic vs forecast")
    if traffic is not None:
        filtered=traffic.copy()
        hide=st.checkbox("Mask 26–28 January coverage / lag issues",value=True)
        if hide:
            invalid=filtered.hour.dt.day.isin([26,27,28])
            filtered.loc[invalid,["target","predicted","baseline"]]=float("nan")
        series=filtered.set_index("hour")[["target","predicted","baseline"]].rename(columns={"target":"Observed traffic","predicted":"Random Forest","baseline":"Historical average"})
        st.line_chart(series, color=["#27465e","#008f88","#5689c7"])
        st.caption("26–27 Jan have incomplete coverage; 28 Jan includes affected lag features. Initial test metrics above are not recomputed by this display filter.")
    else: show_issue(ef)

if page == "Risk":
    section("04 / RISK INTELLIGENCE", "Runway closure sensitivity")
    if risk is not None:
        duration=st.selectbox("Closure duration (minutes)",[30,60,90],key="risk_duration")
        sample=risk[risk.closure_minutes==duration]
        if sample.empty: st.warning("No matching scenarios.")
        else:
            delay=sample.total_delay
            a,b,c,d=st.columns(4)
            a.metric("Mean simulated delay",num(delay.mean(),1)+" min")
            b.metric("Median",num(delay.median(),1)+" min")
            c.metric("Maximum",num(delay.max())+" min")
            d.metric("Mean cost exposure", "€"+num(delay.mean()*cost))
        st.bar_chart(risk.groupby("closure_minutes").total_delay.mean(),color="#5689c7")
        st.caption("Mean accumulated simulated delay across sampled closure scenarios. Not observed airline delay.")
        with st.expander("Inspect Monte Carlo scenarios"): st.dataframe(sample,hide_index=True)
    else: show_issue(er)

if page == "Recovery":
    section("05 / PRESCRIPTIVE ANALYTICS", "Recovery strategy & economic impact")
    if recovery is not None:
        a,b,c,d=st.columns(4)
        a.metric("Fixed allocation",num(base)+" min")
        b.metric("Dynamic allocation",num(opt)+" min")
        c.metric("Net minutes saved",num(saved))
        d.metric("Delay reduction",num(reduction,2)+"%")
        bars([("Estimated fixed cost",base*cost,"#7795b6"),("Estimated dynamic cost",opt*cost,"#008f88")],prefix="€",suffix="")
        st.subheader("Initial experiment by closure duration")
        st.bar_chart(recovery.groupby("closure_minutes")[["baseline_delay","optimised_delay"]].mean(),color=["#7795b6","#008f88"])
        with st.expander("Initial experiment results"): st.dataframe(recovery,hide_index=True)
    else: show_issue(eo)
    st.divider()
    st.subheader("Stronger comparator / closure-aware scheduling")
    if validated is not None:
        v=validated[validated.separation==separation].copy()
        if v.empty:
            st.warning("No matching separation assumptions.")
        else:
            vb,vo,vs,vr=sums(v,"closure_aware_delay","dynamic_delay")
            a,b,c=st.columns(3)
            a.metric("Net minutes saved",num(vs))
            b.metric("Reduction vs closure-aware",num(vr,2)+"%")
            c.metric("Net estimated cost benefit", "€"+num(vs*cost))
            bars([("Fixed allocation",float(v.fixed_delay.sum()),"#7795b6"),("Closure-aware",vb,"#5689c7"),("Dynamic",vo,"#008f88")])
            st.caption(f"{len(v)} scenario rows at {separation} min assumed separation; separate from initial fixed-baseline experiment.")
            st.subheader("Scenario decision-support advisor")
            duration=st.selectbox("Closure duration (minutes)",[30,60,90],key="advisor_duration")
            choices=v[v.closure_minutes==duration].reset_index(drop=True)
            if not choices.empty:
                idx=st.selectbox("Scenario",list(range(len(choices))),format_func=lambda i: str(choices.loc[i,"scenario"]),key="advisor_scenario")
                row=choices.loc[idx]
                gain=float(row.closure_aware_delay-row.dynamic_delay)
                if gain>0: st.success(f"Model recommendation: dynamic allocation. Net simulated benefit: {num(gain)} min / €{num(gain*cost)}.")
                else: st.info(f"Model recommendation: retain closure-aware allocation. Dynamic benefit: {num(gain)} min.")
            else: st.info("No matching scenario.")
            with st.expander("Stronger comparator results"): st.dataframe(v,hide_index=True)
    else: st.info("Stronger baseline evaluation not available: " + str(ex))

if page == "Research":
    section("06 / SCIENTIFIC TRANSPARENCY", "Data, assumptions & limitations")
    st.markdown("""**Data:** EUROCONTROL OPDI, January 2025; Airport infrastructure in the separate simulator uses the project's existing geometry.\n\n**Approach:** ETL → chronological traffic forecasting → disruption simulation → scheduling strategy comparison → cost modelling.\n\n**Limitations:** Scheduled timestamps are unavailable; traffic counts use observation-based proxies. Missing source coverage affects initial test metrics. The scheduler uses simplified separation and resource constraints and does not establish real-world aviation safety. The cost rate is illustrative, and repeated hypothetical scenarios are not cumulative historical losses. The advisor is rule-based, not an autonomous airport control system.\n\n**Design:** The homepage uses real airport film and photography from other dates. Cinematic footage is not live or connected to the scheduling model. Historical replay is available separately on the Airport page.""")
    with st.expander("Data files / diagnostics"):
        for name,frame,error in [("Validation",validation,ev),("Test metrics",test,et),("Feature importance",importance,ei),("Predictions",traffic,ef),("Risk",risk,er),("Recovery",recovery,eo),("Stronger comparator",validated,ex)]:
            st.write(f"{name}: {len(frame)} rows" if frame is not None else f"{name}: {error}")

st.divider()
st.caption("AEROOPS AI / Research prototype · Data Engineering · Machine Learning · Operations Research · Decision Support")
