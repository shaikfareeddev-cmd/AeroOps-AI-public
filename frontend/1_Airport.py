import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="AeroOps AI | Airport",
    layout="wide"
)

st.title("AeroOps AI — Airport Operations Centre")
st.caption("Case-study airport | Historical Simulation")

a, b, c = st.columns(3)

a.metric("Aircraft movements", "12,735")
b.metric("Arrivals", "6,503")
c.metric("Departures", "6,232")

url = "http://localhost:8765/frontend/ber_simulator.html"

st.markdown(f"[Open full-screen airport simulator]({url})")

components.iframe(
    url,
    height=800,
    scrolling=False
)

st.caption("Historical flight replay — not live air traffic.")