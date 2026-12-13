from pathlib import Path
import pandas as pd

from backend.resource_optimizer import simulate


def evaluate_passengers(policy):

    flights = simulate(policy, details=True)

    results = []

    for flight in flights:

        # Synthetic connecting passenger groups
        groups = [
            (10, flight["target"] - 40),
            (15, flight["target"] - 25),
            (20, flight["target"] - 10)
        ]

        boarding_deadline = flight["boarding_complete"]

        connected = 0
        missed = 0

        for passengers, ready_time in groups:

            if ready_time <= boarding_deadline:
                connected += passengers

            else:
                missed += passengers

        results.append({
            "ground_policy": policy,
            "flight_id": flight["id"],
            "total_passengers": 130,
            "connecting_passengers": 45,
            "successful_connections": connected,
            "missed_connections": missed,
            "boarding_complete": boarding_deadline,
            "runway_ready": flight["runway_ready"],
            "readiness_lateness": max(
                0,
                flight["runway_ready"] - flight["target"]
            )
        })

    return pd.DataFrame(results)


baseline = evaluate_passengers("FCFS")
optimised = evaluate_passengers("priority")

df = pd.concat(
    [baseline, optimised],
    ignore_index=True
)

summary = df.groupby("ground_policy")[
    [
        "total_passengers",
        "connecting_passengers",
        "successful_connections",
        "missed_connections",
        "readiness_lateness"
    ]
].sum()

summary["connection_success_pct"] = (
    summary["successful_connections"]
    / summary["connecting_passengers"] * 100
)

print("\n===== PASSENGER CONNECTION ANALYSIS =====\n")

print(summary.round(2).to_string())

output = Path("data/processed/ml")
output.mkdir(parents=True, exist_ok=True)

df.to_csv(
    output / "passenger_results.csv",
    index=False
)

summary.to_csv(
    output / "passenger_summary.csv"
)

print("\nPassenger analysis saved successfully.")