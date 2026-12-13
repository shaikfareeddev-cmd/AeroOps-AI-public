
print("Checking airport data...")

import json
from pathlib import Path
from collections import Counter

project_dir = Path(__file__).resolve().parents[1]
file_path = project_dir / "data/raw/osm/ber_airport.json"

with open(file_path, "r", encoding="utf-8") as file:
    data = json.load(file)

elements = data["elements"]

print("\n===== AIRPORT GEOMETRY =====")
print("Total map elements:", len(elements))

features = Counter()

for element in elements:
    tags = element.get("tags", {})

    feature = tags.get("aeroway")

    if feature:
        features[feature] += 1

    if tags.get("building") == "terminal":
        features["terminal_building"] += 1

for feature, count in features.most_common():
    print(f"{feature}: {count}")

print("\nAirport data verification completed!")