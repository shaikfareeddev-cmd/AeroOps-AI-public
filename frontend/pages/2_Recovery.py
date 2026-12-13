import streamlit as st
import pandas as pd
from pathlib import Path

st.set_page_config(
    page_title="AeroOps AI | Recovery",
    layout="wide"
)

ROOT = Path(__file__).resolve().parents[2]

FILE = ROOT / "data/processed/ml/validated_optimization.csv"

st.title("AeroOps AI — Operational Intelligence")
st.caption("Case-study airport | Recovery Optimisation")

if not FILE.exists():
    st.info("Runway optimisation validation is pending.")
    st.stop()

df = pd.read_csv(FILE)

# Controls
st.sidebar.header("Simulation Parameters")

separation = st.sidebar.selectbox(
    "Runway separation (minutes)",
    [2, 3, 4],
    index=1
)

cost = st.sidebar.slider(
    "Assumed cost per delay minute (€)",
    50, 200, 130
)

data = df[df["separation"] == separation]

baseline = data["closure_aware_delay"].sum()
optimised = data["dynamic_delay"].sum()
saved = baseline - optimised

reduction = saved / baseline * 100 if baseline else 0

# Performance indicators
a, b, c, d = st.columns(4)

a.metric("Scenarios", len(data))
b.metric("Delay reduction", f"{reduction:.2f}%")
c.metric("Minutes saved", f"{saved:,.0f}")
d.metric("Estimated savings", f"€{saved * cost:,.0f}")

# Strategy comparison
st.header("Runway Allocation Performance")

comparison = pd.DataFrame({
    "Delay minutes": {
        "Fixed allocation": data["fixed_delay"].sum(),
        "Closure-aware allocation": baseline,
        "Dynamic allocation": optimised
    }
})

st.bar_chart(comparison)

# Disruption analysis
st.header("Disruption Sensitivity Analysis")

st.bar_chart(
    data.groupby("closure_minutes")[
        ["closure_aware_delay", "dynamic_delay"]
    ].mean()
)

# Decision-support agent
st.header("Intelligent Recovery Advisor")

duration = st.selectbox(
    "Runway closure duration",
    [30, 60, 90]
)

options = data[
    data["closure_minutes"] == duration
].reset_index(drop=True)

if options.empty:
    st.warning("No matching scenarios.")
    st.stop()

scenario = st.selectbox(
    "Disruption scenario",
    options.index,
    format_func=lambda i: str(options.loc[i, "scenario"])
)

row = options.loc[scenario]

benefit = (
    row["closure_aware_delay"]
    - row["dynamic_delay"]
)

if benefit > 0:
    st.success("Recommendation: Dynamic runway allocation")

    st.write(
        f"Simulated delay reduction: {benefit:,.0f} minutes"
    )

    st.write(
        f"Estimated cost benefit: €{benefit * cost:,.0f}"
    )

else:
    st.warning("Recommendation: Retain closure-aware allocation")

st.header("Experimental Results")
st.dataframe(data, hide_index=True)

st.caption(
    "Research simulation. Financial benefits are hypothetical. "
    "Recommendations are not operational aviation instructions."
)