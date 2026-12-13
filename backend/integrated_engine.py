from pathlib import Path
import pandas as pd

from backend.resource_optimizer import simulate


def evaluate(flights, policy, closure_minutes):

    available = [0, 0]

    separation = 3
    closure_start = 90
    closure_end = closure_start + closure_minutes

    results = []

    flights = sorted(
        flights,
        key=lambda f: (f["runway_ready"], f["id"])
    )

    for i, flight in enumerate(flights):

        ready = flight["runway_ready"]

        options = [
            max(ready, available[0]),
            max(ready, available[1])
        ]

        blocked = (
            closure_minutes > 0
            and options[0] < closure_end
            and options[0] + separation > closure_start
        )

        if blocked:
            options[0] = closure_end

        preferred = i % 2

        if policy == "dynamic":
            runway = min(range(2), key=lambda r: options[r])

        elif policy == "closure_aware" and blocked:
            runway = min(range(2), key=lambda r: options[r])

        else:
            runway = preferred

        departure = options[runway]

        # Scheduling constraint checks
        assert departure >= ready
        assert departure >= available[runway]

        if runway == 0 and closure_minutes > 0:
            assert (
                departure >= closure_end
                or departure + separation <= closure_start
            )

        available[runway] = departure + separation

        lateness = max(0, departure - flight["target"])

        # Synthetic passenger count
        passengers = 130

        results.append({
            "flight_id": flight["id"],
            "ground_time": ready - flight["arrival"],
            "runway_wait": departure - ready,
            "total_time": departure - flight["arrival"],
            "lateness": lateness,
            "on_time": int(lateness == 0),
            "passenger_delay_minutes": lateness * passengers
        })

    df = pd.DataFrame(results)

    return {
        "aircraft": len(df),
        "ground_time": df["ground_time"].sum(),
        "runway_wait": df["runway_wait"].sum(),
        "total_time": df["total_time"].sum(),
        "lateness": df["lateness"].sum(),
        "on_time": df["on_time"].sum(),
        "passenger_delay_minutes":
            df["passenger_delay_minutes"].sum()
    }


def main():

    results = []

    for duration in [0, 30, 60, 90]:

        for ground in ["FCFS", "priority"]:

            flights = simulate(ground, details=True)

            for runway in [
                "fixed",
                "closure_aware",
                "dynamic"
            ]:

                metrics = evaluate(
                    flights,
                    runway,
                    duration
                )

                results.append({
                    "closure_minutes": duration,
                    "ground_policy": ground,
                    "runway_policy": runway,
                    **metrics
                })

    df = pd.DataFrame(results)

    # Decision agent: prioritise punctuality,
    # then lateness, then total processing time
    recommendations = []

    for duration, group in df.groupby("closure_minutes"):

        ranked = group.sort_values(
            ["on_time", "lateness", "total_time"],
            ascending=[False, True, True]
        )

        best = ranked.iloc[0]

        recommendations.append(best.to_dict())

        print("\n" + "=" * 50)
        print("RUNWAY CLOSURE:", duration, "minutes")
        print("=" * 50)

        print(group.to_string(index=False))

        print("\nRECOMMENDED STRATEGY")

        print("Ground:", best["ground_policy"])
        print("Runway:", best["runway_policy"])
        print("On-time aircraft:", best["on_time"])
        print("Total lateness:", best["lateness"])
        print("Passenger-delay minutes:",
              best["passenger_delay_minutes"])

    output = Path("data/processed/ml")
    output.mkdir(parents=True, exist_ok=True)

    df.to_csv(
        output / "integrated_results.csv",
        index=False
    )

    pd.DataFrame(recommendations).to_csv(
        output / "agent_recommendations.csv",
        index=False
    )

    print("\nAll results saved successfully.")


if __name__ == "__main__":
    main()