from pathlib import Path
import pandas as pd

DATA = Path("data/processed/ml")

operations = pd.read_csv(DATA / "integrated_results.csv")
passengers = pd.read_csv(DATA / "passenger_summary.csv")

# Combine operational and passenger results
df = operations.merge(
    passengers[
        ["ground_policy", "missed_connections",
         "successful_connections"]
    ],
    on="ground_policy",
    how="left",
    validate="many_to_one"
)

assert df["missed_connections"].notna().all()

recommendations = []

for duration, group in df.groupby("closure_minutes"):

    # Stronger baseline
    baseline = group[
        (group["ground_policy"] == "FCFS") &
        (group["runway_policy"] == "closure_aware")
    ].iloc[0]

    # Protect passenger connections and punctuality
    eligible = group[
        (group["missed_connections"] <=
         baseline["missed_connections"]) &
        (group["on_time"] >= baseline["on_time"]) &
        (group["total_time"] <= baseline["total_time"])
    ]

    # Minimise lateness and processing time
    best = eligible.sort_values(
        ["lateness", "total_time", "missed_connections"]
    ).iloc[0]

    saved = baseline["total_time"] - best["total_time"]

    recommendations.append({
        "closure_minutes": duration,
        "ground_strategy": best["ground_policy"],
        "runway_strategy": best["runway_policy"],
        "baseline_total_time": baseline["total_time"],
        "optimised_total_time": best["total_time"],
        "minutes_saved": saved,
        "lateness_saved":
            baseline["lateness"] - best["lateness"],
        "baseline_missed_connections":
            baseline["missed_connections"],
        "optimised_missed_connections":
            best["missed_connections"],
        "baseline_on_time": baseline["on_time"],
        "optimised_on_time": best["on_time"]
    })

    print("\n" + "=" * 50)
    print("RUNWAY CLOSURE:", duration, "minutes")
    print("=" * 50)

    print("Ground strategy:", best["ground_policy"])
    print("Runway strategy:", best["runway_policy"])
    print("Aircraft processing minutes saved:", saved)
    print("Lateness minutes saved:",
          baseline["lateness"] - best["lateness"])
    print("On-time aircraft:", best["on_time"])
    print("Missed connections:", best["missed_connections"])

results = pd.DataFrame(recommendations)

results.to_csv(
    DATA / "airport_intelligence_results.csv",
    index=False
)

print("\n===== FINAL RECOMMENDATIONS =====")
print(results.to_string(index=False))