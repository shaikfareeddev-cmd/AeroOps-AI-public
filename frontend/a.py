"""AeroOps AI — Streamlit presentation interface.
Replace frontend/analytics.py only. Existing CSVs and backend stay untouched.
Aircraft photography: MarcelX42, Wikimedia Commons, CC BY-SA 4.0.
"""
from pathlib import Path
import base64
import math
import html
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="AeroOps AI | Operations Intelligence", page_icon="✈", layout="wide", initial_sidebar_state="expanded")
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed" / "ml"
ASSETS = ROOT / "frontend" / "assets"
SIMULATOR = "http://localhost:8765/frontend/ber_simulator.html"
PHOTO_1 = "https://upload.wikimedia.org/wikipedia/commons/f/f8/Berlin_Brandenburg_Airport_Lufthansa_Airbus_A320-271N_D-AINZ_%28DSC02642%29.jpg"
PHOTO_2 = "https://upload.wikimedia.org/wikipedia/commons/3/37/Berlin_Brandenburg_Airport_Lufthansa_Airbus_A321-231_D-AIDM_%28DSC07331%29.jpg"
COMMONS = "https://commons.wikimedia.org/wiki/File:Berlin_Brandenburg_Airport_Lufthansa_Airbus_"
LICENSE = "https://creativecommons.org/licenses/by-sa/4.0/"

# Use optional local photographs if present; otherwise use the credited remote originals.
def photo_url(filename, remote):
    p = ASSETS / filename
    if p.is_file():
        return "data:image/jpeg;base64," + base64.b64encode(p.read_bytes()).decode("ascii")
    return remote

photo1 = photo_url("ber_a320.jpg", PHOTO_1)
photo2 = photo_url("ber_a321.jpg", PHOTO_2)

st.markdown('''<style>
:root {--navy:#08111e;--panel:#101e2d;--line:#22364b;--text:#edf5ff;--muted:#a9bdd1;--cyan:#62e8dd;--blue:#77a9ff;}
.stApp,[data-testid="stAppViewContainer"]{background:#08111e;color:#edf5ff;}
[data-testid="stHeader"]{background:rgba(8,17,30,.92);}
[data-testid="stSidebar"]{background:#0d1928;border-right:1px solid #22364b;}
[data-testid="stSidebar"] *{color:#dbe9f5;}
.block-container{max-width:1450px;padding-top:2.1rem;padding-bottom:3rem;}
.stApp h1,.stApp h2,.stApp h3,.stApp p,.stApp label{color:#edf5ff;}
.stApp [data-testid="stCaptionContainer"] p{color:#a9bdd1;}
[data-testid="stMetric"]{background:#101e2d;border:1px solid #22364b;border-radius:15px;padding:17px 19px;min-height:105px;}
[data-testid="stMetricValue"]{color:#62e8dd;font-size:clamp(1.35rem,2.4vw,2rem);}
[data-testid="stMetricLabel"] p{color:#a9bdd1!important;font-size:.81rem;}
[data-testid="stTabs"] [role="tablist"]{gap:8px;flex-wrap:wrap;border-bottom:1px solid #22364b;}
[data-testid="stTabs"] button[role="tab"]{padding:9px 16px;color:#a9bdd1;border-radius:8px 8px 0 0;}
[data-testid="stTabs"] button[role="tab"][aria-selected="true"]{background:#14263a;color:#62e8dd;}
[data-testid="stSelectbox"] [data-baseweb="select"]>div{background:#132437;color:#edf5ff;border-color:#314a62;}
[data-testid="stExpander"]{background:#101e2d;border:1px solid #22364b;border-radius:12px;}
[data-testid="stExpander"] summary{color:#edf5ff;}
.ao-brand{display:flex;align-items:center;justify-content:space-between;gap:12px;margin:0 0 14px;flex-wrap:wrap;}
.ao-logo{font-size:21px;font-weight:800;letter-spacing:-.7px;color:#fff;}.ao-logo b{color:#62e8dd;}
.ao-status{display:flex;align-items:center;gap:8px;font-size:11px;letter-spacing:1.6px;color:#afc7d8;}
.ao-dot{width:8px;height:8px;border-radius:50%;background:#62e8dd;box-shadow:0 0 0 4px #62e8dd25;}
.ao-hero{position:relative;overflow:hidden;isolation:isolate;border:1px solid #29425a;border-radius:22px;min-height:355px;background:linear-gradient(125deg,#0c2338,#152a43 65%,#142c3d);display:flex;align-items:center;padding:clamp(25px,4vw,62px);}
.ao-photo{position:absolute;inset:0 0 0 29%;width:71%;height:100%;object-fit:cover;object-position:center;z-index:-3;animation:ao-drift 19s ease-in-out infinite alternate;}
.ao-veil{position:absolute;inset:0;z-index:-2;background:linear-gradient(90deg,#081523 0%,#081523f2 26%,#081523b0 50%,#08152312 85%),linear-gradient(0deg,#081523bd,transparent 55%);}
.ao-grid{position:absolute;inset:0;z-index:-1;background-image:linear-gradient(#8ed0ff0c 1px,transparent 1px),linear-gradient(90deg,#8ed0ff0c 1px,transparent 1px);background-size:50px 50px;pointer-events:none;mask-image:linear-gradient(90deg,#000,transparent 70%);}
.ao-copy{max-width:630px;position:relative;z-index:2;}.ao-kicker{font-size:11px;letter-spacing:2.2px;font-weight:750;color:#62e8dd;margin-bottom:16px;}
.ao-hero h1{font-size:clamp(35px,5vw,67px);line-height:1.03;letter-spacing:-2.3px;margin:0 0 17px;color:#fff;}.ao-hero h1 span{color:#62e8dd;}
.ao-hero p{font-size:16px;line-height:1.65;color:#c2d5e5;max-width:450px;}.ao-badges{display:flex;gap:8px;flex-wrap:wrap;margin-top:22px;}.ao-badge{border:1px solid #557185;background:#112a3bbb;border-radius:30px;padding:6px 12px;font-size:11px;letter-spacing:.5px;color:#dcecff;}
.ao-flightpath{position:absolute;right:3%;top:5%;width:42%;height:85%;z-index:1;pointer-events:none;opacity:.86;}
.ao-photo-credit{font-size:10px;color:#a9bdd1;text-align:right;margin-top:5px;}.ao-photo-credit a{color:#9ac8de;text-decoration:none;}
.ao-section{margin:21px 0 13px;border-left:3px solid #62e8dd;padding:1px 0 1px 12px;}.ao-section small{display:block;color:#62e8dd;font-size:10px;font-weight:750;letter-spacing:2px;}.ao-section strong{display:block;color:#edf5ff;font-size:25px;line-height:1.35;letter-spacing:-.5px;}
.ao-highlight{background:linear-gradient(112deg,#12362f,#102435 68%);border:1px solid #2f665f;border-radius:15px;padding:22px 24px;margin:12px 0 18px;}.ao-highlight small{color:#a5d9d4;letter-spacing:1.5px;font-weight:700;}.ao-highlight .big{font-size:clamp(30px,5vw,51px);font-weight:800;color:#85f3df;letter-spacing:-1.6px;line-height:1.25;}.ao-highlight p{margin:6px 0 0;color:#d2e8e4;font-size:13px;}
.ao-bars{background:#101e2d;border:1px solid #22364b;border-radius:15px;padding:20px;margin:12px 0 18px;}.ao-bar-label{display:flex;justify-content:space-between;gap:12px;font-size:13px;color:#c0d0df;margin:13px 0 6px;}.ao-track{background:#24374a;height:13px;border-radius:7px;overflow:hidden;}.ao-fill{height:100%;border-radius:7px;transform-origin:left;animation:ao-grow .85s ease-out both;}
.ao-airport{position:relative;min-height:210px;border-radius:16px;overflow:hidden;isolation:isolate;border:1px solid #29425a;background:linear-gradient(120deg,#102338,#21415a);padding:30px;display:flex;align-items:center;}.ao-airport img{position:absolute;inset:0 0 0 auto;width:70%;height:100%;object-fit:cover;z-index:-2;}.ao-airport:after{content:"";position:absolute;inset:0;background:linear-gradient(90deg,#0b1928 6%,#0b1928ee 28%,#0b192855 66%,transparent);z-index:-1;}.ao-airport h2{margin:0;color:#fff;font-size:39px;}.ao-airport p{max-width:300px;color:#c5d5e5;}
@keyframes ao-drift{from{transform:scale(1.01) translateX(0);}to{transform:scale(1.10) translateX(-1%);}}@keyframes ao-grow{from{transform:scaleX(0);}to{transform:scaleX(1);}}
@media(prefers-reduced-motion:reduce){.ao-photo,.ao-fill{animation:none!important;}.ao-flightpath{display:none;}}
@media(max-width:700px){.ao-hero{min-height:310px;}.ao-hero h1{letter-spacing:-1px;}.ao-photo{inset:0;width:100%;}.ao-veil{background:linear-gradient(90deg,#081523f2,#0815239c);}.ao-flightpath{display:none;}.ao-airport img{width:100%;}.ao-airport:after{background:#0b1928b5;}}
</style>''', unsafe_allow_html=True)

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
show_motion = st.sidebar.toggle("Decorative animation", value=True)
st.sidebar.info("Historical replay and hypothetical disruptions. Not connected to live airport control.")

# Motion is decorative only. The existing 3D simulator is separate.
plane_path = '''<svg class="ao-flightpath" viewBox="0 0 600 260" aria-hidden="true"><defs><filter id="aoglow"><feGaussianBlur stdDeviation="2.5"/></filter></defs><path d="M25 218 Q210 -5 565 55" stroke="#65f5e1" stroke-width="2" stroke-dasharray="5 9" fill="none" opacity=".8"/><circle cx="25" cy="218" r="5" fill="#65f5e1"/><circle cx="565" cy="55" r="5" fill="#65f5e1"/><g fill="#a7fff5"><path d="M-20 -2 L-5 -3 L-12 -17 L-7 -17 L4 -3 L17 -2 Q24 0 17 2 L4 3 L-7 17 L-12 17 L-5 3 L-20 2 L-23 8 L-26 8 L-25 0 L-26 -8 L-23 -8 Z"/><animateMotion dur="9s" repeatCount="indefinite" rotate="auto" path="M25 218 Q210 -5 565 55"/></g></svg>'''
if not show_motion:
    st.markdown('<style>.ao-photo,.ao-fill{animation:none!important;}</style>', unsafe_allow_html=True)
    plane_path = ''

def credit(which):
    suffix = 'A320-271N_D-AINZ_(DSC02642).jpg' if which == 1 else 'A321-231_D-AIDM_(DSC07331).jpg'
    st.markdown(f'<div class="ao-photo-credit">Photo: <a href="{COMMONS}{suffix}">MarcelX42 / Wikimedia Commons</a> · <a href="{LICENSE}">CC BY-SA 4.0</a> · Display cropped; historical photograph.</div>', unsafe_allow_html=True)

st.markdown(f'''<div class="ao-brand"><div class="ao-logo">AEROOPS<b> AI</b></div><div class="ao-status"><i class="ao-dot"></i> RESEARCH SIMULATION &nbsp; / &nbsp; JAN 2025</div></div>
<div class="ao-hero"><img class="ao-photo" src="{photo1}" alt="Lufthansa Airbus A320neo at a major European airport"><div class="ao-veil"></div><div class="ao-grid"></div>{plane_path}<div class="ao-copy"><div class="ao-kicker">AVIATION INTELLIGENCE / EUROPEAN HUB AIRPORT</div><h1>Smarter airports.<br><span>Better decisions.</span></h1><p>From historical flight observations to traffic forecasting, runway resilience and operational decision support.</p><div class="ao-badges"><span class="ao-badge">Airport</span><span class="ao-badge">Predictive analytics</span><span class="ao-badge">Prescriptive optimisation</span></div></div></div>''', unsafe_allow_html=True)
credit(1)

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

# Main overview metrics and navigation.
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

# Charts retain Streamlit's native interactivity and require no extra packages.
overview, airport, forecast, resilience, optimisation, methodology = st.tabs(["Overview", "3D Airport", "Traffic & ML", "Disruption Risk", "Recovery & Economics", "Methodology"])

with overview:
    section("01 / PLATFORM OVERVIEW", "Operational intelligence, at a glance")
    a,b,c = st.columns(3)
    a.metric("Forecasting approaches", len(validation) if validation is not None else "—")
    b.metric("Risk scenarios", len(risk) if risk is not None else "—")
    c.metric("Recovery scenarios", len(recovery) if recovery is not None else "—")
    if recovery is not None:
        l,r = st.columns([1.2,1])
        with l:
            st.subheader("Runway recovery performance")
            bars([("Fixed allocation",base,"#7795b6"),("Dynamic allocation",opt,"#62e8dd")])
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
            st.info(f"Stronger closure-aware comparison ({separation} min separation): {num(vsaved)} net minutes saved, {num(vred,2)}% reduction. See Recovery & Economics for details.")
    st.caption("Explore the tabs above to inspect the data, model evaluation and scheduling comparisons.")

with airport:
    section("02 / AIRPORT DIGITAL TWIN", "Case-study airport")
    st.markdown(f'''<div class="ao-airport"><img src="{photo2}" alt="Lufthansa Airbus A321"><div><div class="ao-kicker">GERMANY / AIRPORT OPERATIONS</div><h2>AIRPORT</h2><p>Explore the existing airport simulation and historical flight replay.</p></div></div>''', unsafe_allow_html=True)
    credit(2)
    st.caption("Start the local simulator server on port 8765 and the existing backend on port 8000, if required by the simulator.")
    st.markdown(f"[Open full-screen simulator]({SIMULATOR})")
    if st.toggle("Load interactive 3D airport", value=False, key="airport3d"):
        components.iframe(SIMULATOR, height=720, scrolling=False)
    else:
        st.info("3D replay is off by default to save GPU and memory. Enable it when presenting.")

with forecast:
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
            st.bar_chart(importance.sort_values("Importance",ascending=False).set_index("Feature")["Importance"], color="#77a9ff")
        else: show_issue(ei)
    st.subheader("Observed traffic vs forecast")
    if traffic is not None:
        filtered=traffic.copy()
        hide=st.checkbox("Mask 26–28 January coverage / lag issues",value=True)
        if hide:
            invalid=filtered.hour.dt.day.isin([26,27,28])
            filtered.loc[invalid,["target","predicted","baseline"]]=float("nan")
        series=filtered.set_index("hour")[["target","predicted","baseline"]].rename(columns={"target":"Observed traffic","predicted":"Random Forest","baseline":"Historical average"})
        st.line_chart(series, color=["#edf5ff","#62e8dd","#77a9ff"])
        st.caption("26–27 Jan have incomplete coverage; 28 Jan includes affected lag features. Initial test metrics above are not recomputed by this display filter.")
    else: show_issue(ef)

with resilience:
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
        st.bar_chart(risk.groupby("closure_minutes").total_delay.mean(),color="#77a9ff")
        st.caption("Mean accumulated simulated delay across sampled closure scenarios. Not observed airline delay.")
        with st.expander("Inspect Monte Carlo scenarios"): st.dataframe(sample,hide_index=True)
    else: show_issue(er)

with optimisation:
    section("05 / PRESCRIPTIVE ANALYTICS", "Recovery strategy & economic impact")
    if recovery is not None:
        a,b,c,d=st.columns(4)
        a.metric("Fixed allocation",num(base)+" min")
        b.metric("Dynamic allocation",num(opt)+" min")
        c.metric("Net minutes saved",num(saved))
        d.metric("Delay reduction",num(reduction,2)+"%")
        bars([("Estimated fixed cost",base*cost,"#7795b6"),("Estimated dynamic cost",opt*cost,"#62e8dd")],prefix="€",suffix="")
        st.subheader("Initial experiment by closure duration")
        st.bar_chart(recovery.groupby("closure_minutes")[["baseline_delay","optimised_delay"]].mean(),color=["#7795b6","#62e8dd"])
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
            bars([("Fixed allocation",float(v.fixed_delay.sum()),"#7795b6"),("Closure-aware",vb,"#77a9ff"),("Dynamic",vo,"#62e8dd")])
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

with methodology:
    section("06 / SCIENTIFIC TRANSPARENCY", "Data, assumptions & limitations")
    st.markdown("""**Data:** EUROCONTROL OPDI, January 2025; Airport infrastructure in the separate simulator uses the project's existing geometry.\n\n**Approach:** ETL → chronological traffic forecasting → disruption simulation → scheduling strategy comparison → cost modelling.\n\n**Limitations:** Scheduled timestamps are unavailable; traffic counts use observation-based proxies. Missing source coverage affects initial test metrics. The scheduler uses simplified separation and resource constraints and does not establish real-world aviation safety. The cost rate is illustrative, and repeated hypothetical scenarios are not cumulative historical losses. The advisor is rule-based, not an autonomous airport control system.\n\n**Design:** The aircraft movement in the banner is decorative. Actual historical replay is available separately in the 3D Airport tab.""")
    with st.expander("Data files / diagnostics"):
        for name,frame,error in [("Validation",validation,ev),("Test metrics",test,et),("Feature importance",importance,ei),("Predictions",traffic,ef),("Risk",risk,er),("Recovery",recovery,eo),("Stronger comparator",validated,ex)]:
            st.write(f"{name}: {len(frame)} rows" if frame is not None else f"{name}: {error}")

st.divider()
st.caption("AEROOPS AI / Research prototype · Data Engineering · Machine Learning · Operations Research · Decision Support")
