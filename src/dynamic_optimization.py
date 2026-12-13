from datetime import timedelta
from contextlib import redirect_stdout

import io
import pandas as pd

from backend.operations_engine import AirportOperationsEngine

# Experimental assumptions
RUNWAYS = ["06L/24R", "06R/24L"]
SEPARATION = timedelta(minutes=3)
COST_PER_MINUTE = 130

# Load existing disruption scenarios
scenarios = pd.read_csv(
    "data/processed/ml/monte_carlo_corrected.csv",
    parse_dates=["scenario"]
)

def schedule(flights, start, end, dynamic):

    flights = sorted(
        flights,
        key=lambda f: f.planned_time
    )

    available = {
        runway: flights[0].planned_time
        for runway in RUNWAYS
    }

    total_delay = 0

    for i, flight in enumerate(flights):

        options = {}

        for runway in RUNWAYS:

            assigned = max(
                flight.planned_time,
                available[runway]
            )

            # Respect runway closure
            if runway == RUNWAYS[0]:
                if assigned < end and assigned + SEPARATION > start:
                    assigned = end

            options[runway] = assigned

        if dynamic:
            # Select earliest available runway
            selected = min(options, key=options.get)
        else:
            # Fixed alternating allocation
            selected = RUNWAYS[i % 2]

        assigned = options[selected]

        delay = (
            assigned - flight.planned_time
        ).total_seconds() / 60

        total_delay += delay

        available[selected] = assigned + SEPARATION

    return total_delay


# Evaluate all disruption scenarios
results = []

for _, row in scenarios.iterrows():

    start = row["scenario"].to_pydatetime()

    end = start + timedelta(
        minutes=int(row["closure_minutes"])
    )

    with redirect_stdout(io.StringIO()):
        engine = AirportOperationsEngine(start.date())

    if not engine.flights:
        raise ValueError(f"No flights for {start.date()}")

    baseline = schedule(
        engine.flights, start, end, dynamic=False
    )

    optimised = schedule(
        engine.flights, start, end, dynamic=True
    )

    saved = baseline - optimised

    results.append({
        "scenario": start,
        "closure_minutes": row["closure_minutes"],
        "baseline_delay": baseline,
        "optimised_delay": optimised,
        "minutes_saved": saved,
        "estimated_savings": saved * COST_PER_MINUTE
    })

    print(start, "| Minutes saved:", round(saved, 2))

df = pd.DataFrame(results)

df.to_csv(
    "data/processed/ml/dynamic_optimization.csv",
    index=False
)

baseline = df["baseline_delay"].sum()
optimised = df["optimised_delay"].sum()
saved = baseline - optimised

print("\n===== DYNAMIC OPTIMISATION RESULTS =====")

print("Scenarios:", len(df))

print("Successful scenarios:",
      (df["minutes_saved"] > 0).sum())

print("Baseline delay:", round(baseline, 2))

print("Optimised delay:", round(optimised, 2))

print("Total minutes saved:", round(saved, 2))

print("Delay reduction %:",
      round(saved / baseline * 100, 2)
      if baseline else 0)

print("Estimated savings EUR:",
      round(saved * COST_PER_MINUTE, 2))