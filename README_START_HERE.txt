AeroOps AI — Full-flight simulator update
==========================================

This update goes inside your EXISTING AeroOps-AI project.

Contents:
  frontend/ber_simulator.html
  src/export_simulation_flights.py

Keep your existing airport data:
  data/raw/osm/ber_airport.json
  data/processed/silver/ber_flights.parquet

1. Extract the ZIP directly into AeroOps-AI (overwrite the two files above).
2. In the AeroOps-AI VS Code terminal, run:
      python src/export_simulation_flights.py
3. Then run:
      python -m http.server 8000
4. Open:
      http://localhost:8000/frontend/ber_simulator.html
5. Press Ctrl+Shift+R if an old page is cached.

Simulated flight sequence:
Parking -> Pushback -> Taxi out -> Line up -> Takeoff roll -> Climb ->
Flying / circuit -> Approach -> Landing roll -> Taxi in -> At gate.

Use the flight list to select aircraft, click 'Focus aircraft' to view it,
2x or 4x speed to see the full cycle faster, and 'Follow: On' to track it.

Important: Airport geometry is sourced from your OSM file. EUROCONTROL flight
identifiers and aircraft metadata are historical only when the exporter has
been run. All flight paths, times, movements, speeds, ground holds and
altitudes are illustrative simulations—not live or historical trajectories.
