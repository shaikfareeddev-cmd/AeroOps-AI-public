import streamlit as st
import duckdb
from pathlib import Path

# Project directory
project_dir = Path(__file__).resolve().parents[1]

# Gold datasets
gold_dir = project_dir / "data" / "processed" / "gold"

# Read datasets
daily = duckdb.read_parquet(
    str(gold_dir / "daily_ber_traffic.parquet")
).df()

destinations = duckdb.read_parquet(
    str(gold_dir / "ber_destinations_enriched.parquet")
).df()

# Dashboard configuration
st.set_page_config(
    page_title="AeroOps AI",
    layout="wide"
)

st.title("✈️ AeroOps AI — Airport Operations")

st.subheader("a major European airport")

st.caption(
    "EUROCONTROL OPDI | January 2025 | Historical flight records"
)

# ============================
# KPI METRICS
# ============================

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        "Total Flight Records",
        f"{daily['total_flights'].sum():,}"
    )

with col2:
    st.metric(
        "Departures",
        f"{daily['departures'].sum():,}"
    )

with col3:
    st.metric(
        "Arrivals",
        f"{daily['arrivals'].sum():,}"
    )

# ============================
# DAILY FLIGHT ACTIVITY
# ============================

st.subheader("📈 Daily Flight Activity")

st.line_chart(
    daily.set_index("flight_date")[
        ["arrivals", "departures"]
    ]
)

# ============================
# TOP DESTINATIONS
# ============================

st.subheader("🌍 Top 10 Destinations")

top_destinations = destinations.head(10).copy()

# Create readable labels
top_destinations["label"] = (
    top_destinations["city"]
    + " - "
    + top_destinations["airport_name"]
    + " ("
    + top_destinations["iata_code"]
    + ")"
)

# Display chart
st.bar_chart(
    top_destinations.set_index("label")["total_flights"]
)

# Airport information table
st.subheader("✈️ Destination Airport Information")

st.dataframe(
    top_destinations[
        [
            "airport_name",
            "city",
            "country",
            "icao_code",
            "iata_code",
            "total_flights"
        ]
    ],
    hide_index=True,
    use_container_width=True
)

# ============================
# AIRPORT MAP
# ============================

st.subheader("🗺️ Top 10 Destination Airports")

map_data = top_destinations.dropna(
    subset=["latitude", "longitude"]
)

map_data = map_data.rename(
    columns={
        "latitude": "lat",
        "longitude": "lon"
    }
)

st.map(
    map_data[["lat", "lon"]]
)
# ============================
# DATA TABLE
# ============================

st.subheader("📊 Daily Operations Data")

st.dataframe(
    daily,
    use_container_width=True
)