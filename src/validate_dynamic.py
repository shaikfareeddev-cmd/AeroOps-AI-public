from datetime import timedelta
from contextlib import redirect_stdout

import io
import pandas as pd

from backend.operations_engine import AirportOperationsEngine

RUNWAYS = ["06L/24R", "06R/24L"]

scenarios = pd.read_csv(
    "data/processed/ml/monte_carlo_corrected.csv",
    parse_dates=["scenario"]
)


def schedule(flights, start, end, separation, policy):

    flights = sorted(
        flights,
        key=lambda f: f.planned_time
    )

    assert flights, "No flight data available"

    gap = timedelta(minutes=separation)

    available = {
        r: flights[0].planned_time for r in RUNWAYS
    }

    total_delay = 0

    for i, flight in enumerate(flights):

        options = {}
        closure_affected = False

        for runway in RUNWAYS:

            assigned = max(
                flight.planned_time,
                available[runway]
            )

            if runway == RUNWAYS[0]:
                if assigned < end and assigned + gap > start:
                    assigned = end
                    closure_affected = True

            options[runway] = assigned

        fixed = RUNWAYS[i % 2]

        if policy == "dynamic":
            selected = min(options, key=options.get)

        elif policy == "closure_aware":
            if closure_affected or (
                start <= flight.planned_time < end
            ):
                selected = min(options, key=options.get)
            else:
                selected = fixed

        else:
            selected = fixed

        assigned = options[selected]

        # Validate scheduling constraints
        assert assigned >= flight.planned_time
        assert assigned >= available[selected]

        if selected == RUNWAYS[0]:
            assert assigned >= end or assigned + gap <= start

        total_delay += (
            assigned - flight.planned_time
        ).total_seconds() / 60

        available[selected] = assigned + gap

    return total_delay


results = []

for _, row in scenarios.iterrows():

    start = row["scenario"].to_pydatetime()

    end = start + timedelta(
        minutes=int(row["closure_minutes"])
    )

    with redirect_stdout(io.StringIO()):
        engine = AirportOperationsEngine(start.date())

    for separation in [2, 3, 4]:

        fixed = schedule(
            engine.flights, start, end,
            separation, "fixed"
        )

        aware = schedule(
            engine.flights, start, end,
            separation, "closure_aware"
        )

        dynamic = schedule(
            engine.flights, start, end,
            separation, "dynamic"
        )

        results.append({
            "scenario": start,
            "closure_minutes": row["closure_minutes"],
            "separation": separation,
            "fixed_delay": fixed,
            "closure_aware_delay": aware,
            "dynamic_delay": dynamic,
            "saved_vs_fixed": fixed - dynamic,
            "saved_vs_aware": aware - dynamic,
            "estimated_savings": (aware - dynamic) * 130
        })

df = pd.DataFrame(results)

df.to_csv(
    "data/processed/ml/validated_optimization.csv",
    index=False
)

summary = df.groupby("separation")[
    [
        "fixed_delay",
        "closure_aware_delay",
        "dynamic_delay",
        "saved_vs_fixed",
        "saved_vs_aware",
        "estimated_savings"
    ]
].sum()

summary["reduction_vs_aware_pct"] = (
    summary["saved_vs_aware"]
    / summary["closure_aware_delay"] * 100
)

print("\n===== FINAL OPTIMISATION VALIDATION =====")
print(summary.round(2).to_string())

print("\nAll scheduling constraint checks passed.")