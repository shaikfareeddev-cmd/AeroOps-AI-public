from datetime import date, datetime, timedelta, timezone

import pandas as pd

from backend.operations_engine import AirportOperationsEngine
from backend.optimization_engine import AirportOptimizer

# 1. Load ML predictions

predictions = pd.read_csv(
    "data/processed/ml/test_predictions.csv",
    parse_dates=["hour"]
)

# 2. Select an experimental scenario

start = datetime(
    2025, 1, 25, 10, 0,
    tzinfo=timezone.utc
)

end = start + timedelta(hours=1)

row = predictions.loc[
    predictions["hour"] == pd.Timestamp("2025-01-25 10:00:00")
].iloc[0]

forecast = float(row["predicted"])

# 3. Estimate traffic pressure

threshold = 25

high_demand = forecast >= threshold

print("Predicted movements:", round(forecast, 2))
print("Observed movements:", row["target"])
print("High demand:", high_demand)

# 4. Simulate runway disruption

engine = AirportOperationsEngine(date(2025, 1, 25))
optimizer = AirportOptimizer(engine)

results = optimizer.optimise(
    runway="06L/24R",
    start=start,
    end=end
)

# 5. Compare operational strategies

control = next(
    r for r in results
    if r["strategy"] == "No intervention"
)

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

selected = best if high_demand else control

# 6. Calculate potential benefits

minutes_saved = control["delay"] - selected["delay"]

print("\n===== FINAL RESULTS =====")

print("Selected strategy:", selected["strategy"])
print("Baseline delay:", control["delay"])
print("Optimised delay:", selected["delay"])
print("Minutes saved:", minutes_saved)

print("Estimated savings at EUR 85/min:",
      round(minutes_saved * 85, 2))

print("Estimated savings at EUR 130/min:",
      round(minutes_saved * 130, 2))

# 7. Export experiment results

pd.DataFrame(results).drop(
    columns=["affected_flights"]
).to_csv(
    "data/processed/ml/recovery_results.csv",
    index=False
)