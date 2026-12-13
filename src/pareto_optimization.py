import pandas as pd
from backend.local_agent import optimise

MINIMISE = [
    "arrival_wait",
    "departure_wait",
    "ground_time",
    "lateness",
    "missed_connections"
]

MAXIMISE = ["on_time"]


def dominates(a, b):

    no_worse = (
        all(a[k] <= b[k] for k in MINIMISE)
        and all(a[k] >= b[k] for k in MAXIMISE)
    )

    better = (
        any(a[k] < b[k] for k in MINIMISE)
        or any(a[k] > b[k] for k in MAXIMISE)
    )

    return no_worse and better


def pareto_front(strategies):

    return [
        s for s in strategies
        if not any(
            dominates(other, s)
            for other in strategies
        )
    ]


rows = []

for arrivals in [0, 8, 16, 20, 24, 32]:

    for closure in [0, 30, 60, 90]:

        baseline, best, strategies = optimise(
            arrivals, closure
        )

        frontier = pareto_front(strategies)

        for strategy in frontier:

            rows.append({
                "arrivals_per_hour": arrivals,
                "closure_minutes": closure,
                **strategy,
                "waiting_minutes_saved":
                    baseline["total_wait"]
                    - strategy["total_wait"],
                "passenger_delay_saved":
                    baseline["passenger_delay_minutes"]
                    - strategy["passenger_delay_minutes"],
                "connections_saved":
                    baseline["missed_connections"]
                    - strategy["missed_connections"]
            })


df = pd.DataFrame(rows)

df.to_csv(
    "data/processed/ml/pareto_results.csv",
    index=False
)

print(df.to_string(index=False))
print("\nPareto analysis completed")
print("Non-dominated strategy records:", len(df))