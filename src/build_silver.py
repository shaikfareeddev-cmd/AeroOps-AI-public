import duckdb
from pathlib import Path

# Project location
project_dir = Path(__file__).resolve().parents[1]

# Input dataset
input_file = (
    project_dir
    / "data/raw/opdi/flight_list_202501.parquet"
)

# Output dataset
output_dir = project_dir / "data/processed/silver"
output_dir.mkdir(parents=True, exist_ok=True)

output_file = output_dir / "ber_flights.parquet"

if not input_file.is_file():
    raise FileNotFoundError(input_file)

# Connect to DuckDB
con = duckdb.connect()

# Extract airport flights and add a data-quality flag
flights = (
    con.read_parquet(str(input_file))
    .filter("adep = 'EDDB' OR ades = 'EDDB'")
    .project("""
        *,
        CASE
            WHEN adep IS NOT NULL
             AND TRIM(adep) != ''
             AND ades IS NOT NULL
             AND TRIM(ades) != ''
            THEN 'Complete'
            ELSE 'Incomplete'
        END AS route_status
    """)
)

# Save the processed dataset
flights.write_parquet(str(output_file))

print("Silver dataset created successfully!")

# Validate the output
result = con.execute(
    """
    SELECT
        COUNT(*) AS total,
        COUNT(*) FILTER (
            WHERE route_status = 'Complete'
        ) AS complete_routes
    FROM read_parquet(?)
    """,
    [str(output_file)]
).fetchone()

print("Total airport flights:", result[0])
print("Complete routes:", result[1])
print("Incomplete routes:", result[0] - result[1])

con.close()