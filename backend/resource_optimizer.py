# Task duration, required resource, dependencies
TASKS = {
    "deboard": (12, "boarding", []),
    "unload": (15, "baggage", []),
    "inspect": (15, "inspection", []),
    "refuel": (20, "fuel", ["deboard"]),
    "clean": (15, "cleaning", ["deboard"]),
    "cater": (12, "catering", ["deboard"]),
    "load": (20, "baggage", ["unload"]),
    "board": (25, "boarding", ["clean", "refuel", "cater"]),
    "pushback": (5, "pushback", ["board", "load", "inspect"]),
    "taxi": (10, None, ["pushback"])
}

# Available ground resources
CAPACITY = {
    "boarding": 3,
    "baggage": 3,
    "inspection": 2,
    "fuel": 2,
    "cleaning": 2,
    "catering": 2,
    "pushback": 2
}

# Remaining critical-path duration
REMAINING = {}

for name in reversed(TASKS):

    successors = [
        n for n, (_, _, deps) in TASKS.items()
        if name in deps
    ]

    REMAINING[name] = TASKS[name][0] + max(
        [REMAINING[n] for n in successors],
        default=0
    )


def simulate(policy, details=False):

    flights = [
        {
            "id": i + 1,
            "arrival": i * 7,
            "target": i * 7 + (80 if i % 3 == 0 else 110),
            "end": {}
        }
        for i in range(12)
    ]

    active = []

    for t in range(1440):

        active = [
            (r, end) for r, end in active
            if end > t
        ]

        if all(
            f["end"].get("taxi", 1441) <= t
            for f in flights
        ):
            break

        candidates = []

        for f in flights:

            if f["arrival"] > t:
                continue

            for name, (duration, resource, deps) in TASKS.items():

                if name in f["end"]:
                    continue

                if any(
                    f["end"].get(d, 1441) > t
                    for d in deps
                ):
                    continue

                ready = max(
                    [f["arrival"]] +
                    [f["end"][d] for d in deps]
                )

                if policy == "FCFS":
                    priority = ready

                else:
                    priority = (
                        f["target"] - t - REMAINING[name]
                    )

                candidates.append(
                    (priority, ready, f["id"], name, f)
                )

        for _, _, _, name, f in sorted(
            candidates, key=lambda x: x[:4]
        ):

            duration, resource, _ = TASKS[name]

            if resource is not None:

                busy = sum(
                    r == resource for r, _ in active
                )

                if busy >= CAPACITY[resource]:
                    continue

            f["end"][name] = t + duration

            if resource is not None:
                active.append((resource, t + duration))

    else:
        raise RuntimeError("Simulation did not finish")

    # Individual aircraft results for integrated engine
   # Individual aircraft results
   # If details are requested, return individual aircraft results
    if details:


        return [
        {
            "id": f["id"],
            "arrival": f["arrival"],
            "target": f["target"],
            "boarding_complete": f["end"]["board"],
            "runway_ready": f["end"]["taxi"]
        }
        for f in flights
    ]

    # Aggregate performance metrics
    return {
        "turnaround": sum(
            f["end"]["taxi"] - f["arrival"]
            for f in flights
        ),
        "late": sum(
            max(0, f["end"]["taxi"] - f["target"])
            for f in flights
        ),
        "on_time": sum(
            f["end"]["taxi"] <= f["target"]
            for f in flights
        )
    }


if __name__ == "__main__":
    
    # Simulate the baseline and optimised scenarios
    baseline = simulate("FCFS")
    optimised = simulate("priority")

    print("\n===== GROUND RESOURCE OPTIMISATION =====")

    print("Aircraft:", 12)
    print("Baseline:", baseline)
    print("Optimised:", optimised)

    print(
        "Turnaround minutes saved:",
        baseline["turnaround"] - optimised["turnaround"]
    )

    print(
        "Lateness minutes saved:",
        baseline["late"] - optimised["late"]
    )