import streamlit as st
import pandas as pd
import json

from pathlib import Path
from datetime import datetime, timezone
from collections import deque

st.set_page_config(
    page_title="AeroOps AI | Agent",
    page_icon="✈️",
    layout="wide"
)

ROOT = Path(__file__).resolve().parents[2]
AUDIT = ROOT / "data/processed/audit"

LATEST = AUDIT / "latest_agent.json"
HISTORY = AUDIT / "agent_history.jsonl"

st.title("AeroOps AI — Autonomous Intelligence")
st.caption("Powered by Qwen3 4B and Random Forest")

st.info(
    "Historical airport replay | Local AI | "
    "Simulated operational recommendations"
)


def show_agent():

    if not LATEST.exists():
        st.warning("Waiting for the first agent decision.")
        return

    try:
        data = json.loads(
            LATEST.read_text(encoding="utf-8")
        )

        updated = datetime.fromisoformat(
            data["timestamp"]
        )

        age = (
            datetime.now(timezone.utc) - updated
        ).total_seconds()

    except (OSError, ValueError, KeyError):
        st.warning("Agent decision temporarily unavailable.")
        return

    if age < 300:
        st.success("● Recent agent update")
    else:
        st.warning("● Agent update is stale. Check background process.")

    st.caption(f"Last update: {int(max(age, 0))} seconds ago")

    # Traffic intelligence
    st.header("Airport Intelligence")

    a, b, c, d = st.columns(4)

    a.metric(
        "Predicted movements",
        data["predicted_movements"]
    )

    b.metric(
        "Estimated arrivals",
        data["estimated_arrivals"]
    )

    c.metric(
        "Runway disruption",
        f"{data['simulated_closure_minutes']} min"
    )

    d.metric(
        "Simulated minutes saved",
        data["simulated_minutes_saved"]
    )

    st.caption(
        f"Historical replay: {data['replay_hour']}"
    )

    st.divider()

    # Agent recommendation
    st.header("AI Decision")

    recommendation = data["recommendation"]

    if recommendation == "dynamic":
        st.success("Recommended: Dynamic Runway Allocation")
    else:
        st.info("Recommended: Retain Closure-Aware Allocation")

    st.subheader("Qwen3 Analysis")

    st.text(data.get("ai_analysis", "Analysis unavailable"))

    st.divider()

    # Decision history
    st.header("Agent Decision History")

    records = []

    if HISTORY.exists():

        with HISTORY.open(
            "r", encoding="utf-8"
        ) as file:

            for line in deque(file, maxlen=20):

                try:
                    records.append(json.loads(line))

                except ValueError:
                    continue

    if records:

        df = pd.DataFrame(records)

        st.dataframe(
            df[
                [
                    "replay_hour",
                    "predicted_movements",
                    "recommendation",
                    "simulated_minutes_saved"
                ]
            ].iloc[::-1],
            hide_index=True
        )

        st.line_chart(
            df.set_index("replay_hour")[
                "predicted_movements"
            ]
        )

    st.caption(
        "Research prototype. Recommendations are not "
        "instructions for real airport operations."
    )


# Automatically refresh the dashboard
if hasattr(st, "fragment"):

    st.fragment(run_every=5)(show_agent)()

else:

    st.button("Refresh agent decisions")
    show_agent()