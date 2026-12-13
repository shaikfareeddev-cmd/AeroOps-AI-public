from datetime import timedelta, timezone
from contextlib import redirect_stdout

import io
import pandas as pd

from backend.operations_engine import AirportOperationsEngine
from backend.disruption_engine import DisruptionEngine

# Load historical test-period traffic
traffic = pd.read_csv(
    "data/processed/ml/test_predictions.csv",
    parse_dates=["hour"]
)

# Randomly select operating hours
# Exclude dates with incomplete source data
invalid_dates = ["2025-01-26", "2025-01-27"]

valid_traffic = traffic[
    ~traffic["hour"].dt.strftime("%Y-%m-%d").isin(invalid_dates)
]

# Randomly select valid operating hours
samples = valid_traffic[
    valid_traffic["hour"].dt.hour.between(6, 21)
].sample(n=10, random_state=42)

# Validate selected dates
assert not samples["hour"].dt.strftime(
    "%Y-%m-%d"
).isin(invalid_dates).any()

print("Selected scenario dates:")
print(samples["hour"].to_string(index=False))

results = []

for _, row in samples.iterrows():

    start = row["hour"].to_pydatetime().replace(
        tzinfo=timezone.utc
    )

    with redirect_stdout(io.StringIO()):

        engine = AirportOperationsEngine(start.date())

        # Verify the simulation without disruption
        control = DisruptionEngine(engine).simulate()

    if control["additional_delay_minutes"] != 0:
        raise RuntimeError(
            "Undisrupted baseline validation failed."
        )

    for duration in [30, 60, 90]:

        end = start + timedelta(minutes=duration)

        with redirect_stdout(io.StringIO()):

            disruption = DisruptionEngine(engine)

            disruption.close_runway(
                "06L/24R", start, end
            )

            result = disruption.simulate()

        delay = result["additional_delay_minutes"]

        results.append({
            "scenario": start,
            "closure_minutes": duration,
            "predicted_traffic": row["predicted"],
            "observed_traffic": row["target"],
            "total_delay": delay,
            "delayed_flights": result["delayed_flights"],
            "runway_conflicts": result["runway_conflicts"],
            "gate_conflicts": result["gate_conflicts"],
            "unassigned_stands": result["unassigned_stands"]
        })

        print(start, duration, "min | Delay:", delay)

df = pd.DataFrame(results)

df.to_csv(
    "data/processed/ml/monte_carlo_corrected.csv",
    index=False
)

print("\n===== CORRECTED MONTE CARLO RESULTS =====")

print("Total scenarios:", len(df))

print("Runway conflicts:", df["runway_conflicts"].sum())

print("Gate conflicts:", df["gate_conflicts"].sum())

summary = df.groupby("closure_minutes")["total_delay"].agg(
    Mean="mean",
    Median="median",
    Std="std",
    Minimum="min",
    Maximum="max",
    P90=lambda x: x.quantile(0.90)
)

print(summary.round(2).to_string())