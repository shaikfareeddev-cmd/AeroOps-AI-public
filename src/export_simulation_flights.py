"""Export a small, traceable historical flight sample for the 3D demo.

Run from the AeroOps-AI repository:
    python src/export_simulation_flights.py
"""
import json
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data/processed/silver/ber_flights.parquet"
OUTPUT = ROOT / "data/processed/gold/ber_simulation_flights.json"

if not INPUT.is_file():
    raise FileNotFoundError(f"Run build_silver.py first: {INPUT}")

con = duckdb.connect()
try:
    # Choose a single well-covered date with identifiable airport traffic.
    chosen_date = con.execute("""
        SELECT CAST(dof AS DATE) AS d, COUNT(*) AS n
        FROM read_parquet(?)
        WHERE route_status = 'Complete'
          AND (adep = 'EDDB' OR ades = 'EDDB')
          AND flt_id IS NOT NULL AND TRIM(flt_id) <> ''
        GROUP BY d ORDER BY n DESC, d LIMIT 1
    """, [str(INPUT)]).fetchone()
    if not chosen_date:
        raise RuntimeError("No airport flights with known routes/callsigns were found")

    result = con.execute("""
        WITH ranked AS (
            SELECT
                CAST(id AS VARCHAR) AS record_id,
                TRIM(flt_id) AS callsign,
                adep AS origin_icao,
                ades AS destination_icao,
                NULLIF(TRIM(registration), '') AS registration,
                NULLIF(TRIM(model), '') AS model,
                NULLIF(TRIM(typecode), '') AS typecode,
                NULLIF(TRIM(icao_operator), '') AS operator,
                CAST(dof AS VARCHAR) AS flight_date,
                CAST(first_seen AS VARCHAR) AS first_seen,
                CAST(last_seen AS VARCHAR) AS last_seen,
                CASE WHEN adep = 'EDDB' THEN 'Departure' ELSE 'Arrival' END AS direction,
                ROW_NUMBER() OVER (
                    PARTITION BY CASE WHEN adep = 'EDDB' THEN 'Departure' ELSE 'Arrival' END
                    ORDER BY first_seen, id
                ) AS row_number
            FROM read_parquet(?)
            WHERE CAST(dof AS DATE) = ?
              AND route_status = 'Complete'
              AND (adep = 'EDDB' OR ades = 'EDDB')
              AND flt_id IS NOT NULL AND TRIM(flt_id) <> ''
        )
        SELECT record_id,callsign,origin_icao,destination_icao,
               registration,model,typecode,operator,flight_date,
               first_seen,last_seen,direction
        FROM ranked WHERE row_number <= 4
        ORDER BY direction,first_seen
    """, [str(INPUT), chosen_date[0]])
    columns = [desc[0] for desc in result.description]
    records = [dict(zip(columns, row)) for row in result.fetchall()]
finally:
    con.close()

payload = {
    "source": "EUROCONTROL OPDI flight_list_202501 via AeroOps Silver",
    "data_date": str(chosen_date[0]),
    "note": "Flight metadata is historical. Aircraft position, taxi path, speed and status are SIMULATED, not historical trajectories.",
    "flights": records,
}
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Exported {len(payload['flights'])} historical Flight records for {payload['data_date']}")
print(f"Saved to {OUTPUT}")
