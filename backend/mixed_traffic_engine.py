from pathlib import Path
import pandas as pd

from backend.resource_optimizer import simulate


def evaluate(arrival_rate, duration, policy):

    departures = simulate("FCFS", details=True)

    movements = [
        {
            "id": f"D{f['id']}",
            "direction": "departure",
            "ready": f["runway_ready"],
            "target": f["target"]
        }
        for f in departures
    ]

    # Synthetic arriving aircraft over three hours
    for i in range(arrival_rate * 3):

        ready = i * 60 / arrival_rate

        movements.append({
            "id": f"A{i + 1}",
            "direction": "arrival",
            "ready": ready,
            "target": ready
        })

    movements.sort(key=lambda f: (f["ready"], f["id"]))

    available = [0, 0]

    separation = 3
    closure_start = 90
    closure_end = closure_start + duration

    arrival_wait = 0
    departure_wait = 0
    departure_lateness = 0
    on_time = 0

    for i, flight in enumerate(movements):

        ready = flight["ready"]

        options = [
            max(ready, available[0]),
            max(ready, available[1])
        ]

        blocked = (
            duration > 0
            and options[0] < closure_end
            and options[0] + separation > closure_start
        )

        if blocked:
            options[0] = closure_end

        preferred = i % 2

        if policy == "dynamic":
            runway = min(range(2), key=lambda r: options[r])

        elif blocked or (
            closure_start <= ready < closure_end
        ):
            runway = min(range(2), key=lambda r: options[r])

        else:
            runway = preferred

        assigned = options[runway]

        # Simplified scheduling constraint checks
        assert assigned >= ready
        assert assigned >= available[runway]

        if runway == 0 and duration > 0:
            assert (
                assigned >= closure_end
                or assigned + separation <= closure_start
            )

        available[runway] = assigned + separation

        wait = assigned - ready

        if flight["direction"] == "arrival":
            arrival_wait += wait

        else:
            departure_wait += wait

            late = max(0, assigned - flight["target"])

            departure_lateness += late
            on_time += int(late == 0)

    return {
        "movements": len(movements),
        "arrival_wait": arrival_wait,
        "departure_wait": departure_wait,
        "total_wait": arrival_wait + departure_wait,
        "departure_lateness": departure_lateness,
        "on_time": on_time
    }


results = []

for rate in [8, 16, 24]:

    for duration in [0, 30, 60, 90]:

        baseline = evaluate(
            rate, duration, "closure_aware"
        )

        dynamic = evaluate(
            rate, duration, "dynamic"
        )

        results.append({
            "arrivals_per_hour": rate,
            "closure_minutes": duration,
            "movements": baseline["movements"],
            "baseline_wait": baseline["total_wait"],
            "dynamic_wait": dynamic["total_wait"],
            "minutes_saved":
                baseline["total_wait"] - dynamic["total_wait"],
            "arrival_minutes_saved":
                baseline["arrival_wait"] - dynamic["arrival_wait"],
            "departure_minutes_saved":
                baseline["departure_wait"] - dynamic["departure_wait"],
            "baseline_on_time": baseline["on_time"],
            "dynamic_on_time": dynamic["on_time"],
            "lateness_saved":
                baseline["departure_lateness"]
                - dynamic["departure_lateness"]
        })

df = pd.DataFrame(results)

output = Path("data/processed/ml")
output.mkdir(parents=True, exist_ok=True)

df.to_csv(
    output / "mixed_traffic_results.csv",
    index=False
)

print("\n===== MIXED TRAFFIC OPTIMISATION =====\n")

print(df.round(2).to_string(index=False))

print("\nSuccessful scenarios:",
      (df["minutes_saved"] > 0).sum())

print("Total simulated minutes saved:",
      round(df["minutes_saved"].sum(), 2))