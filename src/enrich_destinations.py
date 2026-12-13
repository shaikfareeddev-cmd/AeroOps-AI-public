import duckdb
from pathlib import Path

print("AeroOps AI Airport Enrichment Started!")

# Project directory
project_dir = Path(__file__).resolve().parents[1]

# Reference datasets
airports_file = project_dir / "data/reference/airports.csv"
countries_file = project_dir / "data/reference/countries.csv"

# Existing Gold dataset
gold_dir = project_dir / "data/processed/gold"

destinations_file = gold_dir / "ber_destinations.parquet"

# New enriched dataset
output_file = gold_dir / "ber_destinations_enriched.parquet"

# Check files
for file in [airports_file, countries_file, destinations_file]:
    if not file.exists():
        raise FileNotFoundError(file)

# Connect to DuckDB
con = duckdb.connect()

# Create views
con.read_csv(str(airports_file)).create_view("airports")

con.read_csv(str(countries_file)).create_view("countries")

con.read_parquet(
    str(destinations_file)
).create_view("destinations")

# Join flight destinations with airport information
query = """
WITH airport_reference AS (
    SELECT
        UPPER(TRIM(icao_code)) AS icao_code,
        name,
        municipality,
        iso_country,
        iata_code,
        latitude_deg,
        longitude_deg,

        ROW_NUMBER() OVER (
            PARTITION BY UPPER(TRIM(icao_code))
            ORDER BY
                CASE
                    WHEN scheduled_service = 'yes' THEN 0
                    ELSE 1
                END,
                id
        ) AS row_num

    FROM airports

    WHERE icao_code IS NOT NULL
      AND TRIM(icao_code) != ''
)

SELECT
    d.destination_airport AS icao_code,

    COALESCE(a.name, 'Unknown airport') AS airport_name,

    COALESCE(a.municipality, 'Unknown city') AS city,

    COALESCE(c.name, 'Unknown country') AS country,

    COALESCE(a.iata_code, 'N/A') AS iata_code,

    d.total_flights,

    a.latitude_deg AS latitude,

    a.longitude_deg AS longitude

FROM destinations d

LEFT JOIN airport_reference a
    ON UPPER(TRIM(d.destination_airport)) = a.icao_code
    AND a.row_num = 1

LEFT JOIN countries c
    ON a.iso_country = c.code

ORDER BY d.total_flights DESC
"""

# Execute transformation
enriched = con.sql(query)

# Save result
enriched.write_parquet(str(output_file))

# Validate output
original = con.sql(
    "SELECT COUNT(*), SUM(total_flights) FROM destinations"
).fetchone()

new = con.read_parquet(str(output_file)).aggregate(
    "COUNT(*), SUM(total_flights)"
).fetchone()

if original != new:
    raise ValueError("Enrichment changed destination flight totals!")

print("\nAirport enrichment completed!")
print("Destination records:", new[0])
print("Flight count preserved:", new[1])

# Show top 10
print("\n===== TOP 10 DESTINATIONS =====")

top10 = con.read_parquet(
    str(output_file)
).limit(10).df()

print(
    top10[
        [
            "airport_name",
            "city",
            "country",
            "iata_code",
            "total_flights"
        ]
    ].to_string(index=False)
)

con.close()