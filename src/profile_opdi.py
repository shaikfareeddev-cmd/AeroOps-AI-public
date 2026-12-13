import duckdb
from pathlib import Path

print("AeroOps AI Data Profiling Started!")

# Locate the dataset
project_dir = Path(__file__).resolve().parents[1]

file_path = (
    project_dir
    / "data"
    / "raw"
    / "opdi"
    / "flight_list_202501.parquet"
)

# Connect to DuckDB
con = duckdb.connect()

print("\n===== DATA QUALITY INVESTIGATION =====")

query = """
SELECT
    COUNT(*) AS total_flights,

    COUNT(DISTINCT id) AS unique_ids,

    COUNT(*) FILTER (
        WHERE id IS NULL
    ) AS missing_ids,

    COUNT(*) FILTER (
        WHERE adep IS NULL OR TRIM(adep) = ''
    ) AS missing_departure,

    COUNT(*) FILTER (
        WHERE (adep IS NULL OR TRIM(adep) = '')
        AND adep_p IS NOT NULL
        AND TRIM(adep_p) != ''
    ) AS alternative_departure,

    COUNT(*) FILTER (
        WHERE ades IS NULL OR TRIM(ades) = ''
    ) AS missing_destination,

    COUNT(*) FILTER (
        WHERE (ades IS NULL OR TRIM(ades) = '')
        AND ades_p IS NOT NULL
        AND TRIM(ades_p) != ''
    ) AS alternative_destination

FROM read_parquet(?)
"""

result = con.execute(
    query,
    [str(file_path)]
).fetchone()

print("Total flights:", result[0])
print("Unique flight IDs:", result[1])
print("Missing flight IDs:", result[2])
print("Missing departure:", result[3])
print("Alternative departure available:", result[4])
print("Missing destination:", result[5])
print("Alternative destination available:", result[6])

print("\n===== AIRPORT DATA PROFILE =====")

query = """
SELECT
    COUNT(*) AS total_airport_flights,

    COUNT(*) FILTER (
        WHERE adep = 'EDDB'
    ) AS departures_from_airport,

    COUNT(*) FILTER (
        WHERE ades = 'EDDB'
    ) AS arrivals_to_airport,

    COUNT(*) FILTER (
        WHERE adep IS NOT NULL
        AND TRIM(adep) != ''
        AND ades IS NOT NULL
        AND TRIM(ades) != ''
    ) AS complete_routes,

    COUNT(*) FILTER (
        WHERE adep IS NULL OR TRIM(adep) = ''
    ) AS missing_departure,

    COUNT(*) FILTER (
        WHERE ades IS NULL OR TRIM(ades) = ''
    ) AS missing_destination

FROM read_parquet(?)
WHERE adep = 'EDDB' OR ades = 'EDDB'
"""

result = con.execute(
    query,
    [str(file_path)]
).fetchone()

print("Total airport flights:", result[0])
print("Departures:", result[1])
print("Arrivals:", result[2])
print("Flights with complete routes:", result[3])
print("Missing departure airports:", result[4])
print("Missing destination airports:", result[5])


print("\n===== AIRPORT FLIGHT VALIDATION =====")

query = """
WITH airport_flights AS (
    SELECT *
    FROM read_parquet(?)
    WHERE adep = 'EDDB' OR ades = 'EDDB'
)

SELECT
    COUNT(*) AS total_records,

    COUNT(DISTINCT id) AS unique_ids,

    COUNT(*) - COUNT(DISTINCT id) AS repeated_id_excess,

    COUNT(*) FILTER (
        WHERE first_seen IS NULL
        OR last_seen IS NULL
    ) AS missing_timestamps,

    COUNT(*) FILTER (
        WHERE first_seen > last_seen
    ) AS invalid_time_order

FROM airport_flights
"""

result = con.execute(
    query,
    [str(file_path)]
).fetchone()

print("Total airport records:", result[0])
print("Unique flight IDs:", result[1])
print("Repeated ID excess:", result[2])
print("Missing observation timestamps:", result[3])
print("Invalid timestamp order:", result[4])


con.close()

print("\nData profiling completed successfully!")
