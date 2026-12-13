from datetime import timedelta, timezone
from contextlib import redirect_stdout
import io
import pandas as pd

from backend.operations_engine import AirportOperationsEngine
from backend.optimization_engine import AirportOptimizer

predictions = pd.read_csv(
    "data/processed/ml/test_predictions.csv",
    parse_dates=["hour"]
)

THRESHOLD = 25
results = []

# Compare morning and peak-hour disruptions
scenarios = predictions[
    predictions["hour"].dt.hour.isin([6, 10])
]

for _, row in scenarios.iterrows():

    start = row["hour"].to_pydatetime().replace(
        tzinfo=timezone.utc
    )

    end = start + timedelta(hours=1)

    # Suppress detailed simulation logs
    with redirect_stdout(io.StringIO()):

        engine = AirportOperationsEngine(start.date())
        optimizer = AirportOptimizer(engine)

        strategies = optimizer.optimise(
            runway="06L/24R",
            start=start,
            end=end
        )

    control = next(
        s for s in strategies
        if s["strategy"] == "No intervention"
    )

    eligible = [
        s for s in strategies
        if s["capacity"] <= control["capacity"]
    ]

    best = min(
        eligible,
        key=lambda s: (
            s["delay"],
            s["capacity"],
            s["strategy"] != "No intervention"
        )
    )

    selected = (
        best if row["predicted"] >= THRESHOLD
        else control
    )

    saved = control["delay"] - selected["delay"]

    results.append({
        "scenario": start,
        "actual_traffic": row["target"],
        "predicted_traffic": row["predicted"],
        "strategy": selected["strategy"],
        "baseline_delay": control["delay"],
        "optimised_delay": selected["delay"],
        "minutes_saved": saved,
        "best_simulated_delay": best["delay"],
        "estimated_savings_85": saved * 85,
        "estimated_savings_130": saved * 130
    })

    print(start, "| Minutes saved:", saved)

df = pd.DataFrame(results)

df.to_csv(
    "data/processed/ml/batch_recovery_results.csv",
    index=False
)

print("\n===== EXPERIMENT SUMMARY =====")

print("Total scenarios:", len(df))

print("Successful interventions:",
      (df["minutes_saved"] > 0).sum())

print("Baseline delay:",
      df["baseline_delay"].sum())

print("Optimised delay:",
      df["optimised_delay"].sum())

print("Total minutes saved:",
      df["minutes_saved"].sum())

print("Estimated savings at EUR 85/min:",
      df["estimated_savings_85"].sum())

print("Estimated savings at EUR 130/min:",
      df["estimated_savings_130"].sum())