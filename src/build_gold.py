import duckdb
from pathlib import Path

# Project directory
project_dir = Path(__file__).resolve().parents[1]

# Silver dataset
silver_file = (
    project_dir / "data/processed/silver/ber_flights.parquet"
)

# Gold directory
gold_dir = project_dir / "data/processed/gold"
gold_dir.mkdir(parents=True, exist_ok=True)

if not silver_file.exists():
    raise FileNotFoundError(silver_file)

con = duckdb.connect()

# Load our Silver dataset as a SQL view
con.read_parquet(str(silver_file)).create_view(
    "ber_flights", replace=True
)

# ==================================
# GOLD TABLE 1: DAILY FLIGHT TRAFFIC
# ==================================

daily_traffic = con.sql("""
    SELECT
        CAST(dof AS DATE) AS flight_date,

        COUNT(*) AS total_flights,

        COUNT(*) FILTER (
            WHERE adep = 'EDDB'
        ) AS departures,

        COUNT(*) FILTER (
            WHERE ades = 'EDDB'
        ) AS arrivals

    FROM ber_flights

    GROUP BY flight_date

    ORDER BY flight_date
""")

daily_traffic.write_parquet(
    str(gold_dir / "daily_ber_traffic.parquet")
)

print("Daily flight traffic created!")

# ==================================
# GOLD TABLE 2: POPULAR DESTINATIONS
# ==================================

destinations = con.sql("""
    SELECT
        ades AS destination_airport,
        COUNT(*) AS total_flights

    FROM ber_flights

    WHERE adep = 'EDDB'
      AND route_status = 'Complete'
      AND ades != 'EDDB'

    GROUP BY ades

    ORDER BY total_flights DESC
""")

destinations.write_parquet(
    str(gold_dir / "ber_destinations.parquet")
)

print("Destination analytics created!")

# ==================================
# VALIDATE GOLD DATA
# ==================================

gold_total = con.sql("""
    SELECT SUM(total_flights)
    FROM read_parquet(
        'data/processed/gold/daily_ber_traffic.parquet'
    )
""").fetchone()[0]

if gold_total != 12735:
    raise ValueError(
        f"Unexpected Gold record total: {gold_total}"
    )

print(f"Gold validation passed: {gold_total:,} flights")

con.close()

print("\nGold Layer created successfully!")