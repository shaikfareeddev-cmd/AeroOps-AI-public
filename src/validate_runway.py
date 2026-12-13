from datetime import date, datetime, timedelta, timezone
from backend.operations_engine import AirportOperationsEngine
from backend.disruption_engine import DisruptionEngine

engine = AirportOperationsEngine(date(2025, 1, 31))

start = datetime(2025, 1, 31, 12, 0, tzinfo=timezone.utc)
end = start + timedelta(minutes=90)

# Analyse baseline scheduling delays
waits = [
    (engine.runway_assignments[f.flight_id].assigned_time
     - f.planned_time).total_seconds() / 60
    for f in engine.flights
]

print("\n===== BASELINE VALIDATION =====")

print("Total flights:", len(engine.flights))
print("Average scheduling delay:", sum(waits) / len(waits))
print("Maximum scheduling delay:", max(waits))
print("Flights already delayed:", sum(w > 0 for w in waits))

# Simulate runway closure
disruption = DisruptionEngine(engine)
disruption.close_runway("06L/24R", start, end)

result = disruption.simulate()
affected = result["affected_flights"]

print("\n===== DISRUPTION VALIDATION =====")

print("Affected flights:", len(affected))

print("Affected before closure:", sum(
    f["original_time"] < start for f in affected
))

print("Affected during closure:", sum(
    start <= f["original_time"] < end for f in affected
))

print("Affected after reopening:", sum(
    f["original_time"] >= end for f in affected
))

print("Last affected flight:", max(
    f["new_time"] for f in affected
))