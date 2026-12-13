from datetime import date, datetime, timedelta, timezone
from contextlib import redirect_stdout

import io
import pandas as pd

from backend.operations_engine import AirportOperationsEngine
from backend.optimization_engine import AirportOptimizer

# 1. Experimental scenario

start = datetime(
    2025, 1, 25, 10, 0,
    tzinfo=timezone.utc
)

end = start + timedelta(hours=1)

runway = "06L/24R"

engine = AirportOperationsEngine(date(2025, 1, 25))
optimizer = AirportOptimizer(engine)

# 2. Evaluate existing strategies

with redirect_stdout(io.StringIO()):
    original = optimizer.optimise(runway, start, end)

control = next(
    r for r in original
    if r["strategy"] == "No intervention"
)

# 3. Identify candidate departures

departures = sorted(
    [
        f for f in engine.flights
        if f.direction == "DEPARTURE"
        and start <= f.planned_time < end
    ],
    key=lambda f: f.planned_time
)

results = original.copy()

# 4. Grid search

for flight_count in [1, 3, 5, 10]:

    for delay_minutes in [5, 10, 15, 20]:

        delays = {
            f.flight_id: delay_minutes
            for f in departures[:flight_count]
        }

        name = f"Adaptive_{flight_count}_{delay_minutes}"

        with redirect_stdout(io.StringIO()):

            result = optimizer.evaluate_strategy(
                name,
                delays,
                runway,
                start,
                end
            )

        if result is not None:
            results.append(result)

# 5. Apply operational constraints

eligible = [
    r for r in results
    if r["capacity"] <= control["capacity"]
]

best = min(
    eligible,
    key=lambda r: (
        r["delay"],
        r["capacity"],
        r["strategy"] != "No intervention"
    )
)

# 6. Evaluate improvement

saved = control["delay"] - best["delay"]

print("\n===== ADAPTIVE OPTIMISATION =====")

print("Strategies evaluated:", len(results))
print("Baseline delay:", control["delay"])
print("Best strategy:", best["strategy"])
print("Optimised delay:", best["delay"])
print("Minutes saved:", saved)

print("Illustrative savings EUR:", saved * 130)

# 7. Save experimental results

pd.DataFrame(results).drop(
    columns=["affected_flights"],
    errors="ignore"
).to_csv(
    "data/processed/ml/adaptive_results.csv",
    index=False
)