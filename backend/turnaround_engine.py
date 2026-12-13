from datetime import datetime, timedelta


class TurnaroundEngine:

    def __init__(self, arrival_time):

        self.arrival_time = arrival_time
        self.tasks = {}

    def add_task(self, name, duration, dependencies=None):

        dependencies = dependencies or []

        start = max(
            [self.arrival_time] +
            [self.tasks[task]["end"] for task in dependencies]
        )

        end = start + timedelta(minutes=duration)

        self.tasks[name] = {
            "start": start,
            "end": end,
            "duration": duration
        }

    def simulate(self):

        self.add_task("Passenger deboarding", 12)

        self.add_task("Baggage unloading", 15)

        self.add_task("Aircraft inspection", 15)

        self.add_task(
            "Refuelling", 20,
            ["Passenger deboarding"]
        )

        self.add_task(
            "Cleaning", 15,
            ["Passenger deboarding"]
        )

        self.add_task(
            "Catering", 12,
            ["Passenger deboarding"]
        )

        self.add_task(
            "Baggage loading", 20,
            ["Baggage unloading"]
        )

        self.add_task(
            "Passenger boarding", 25,
            ["Cleaning", "Refuelling", "Catering"]
        )

        self.add_task(
            "Pushback preparation", 5,
            [
                "Passenger boarding",
                "Baggage loading",
                "Aircraft inspection"
            ]
        )

        self.add_task(
            "Taxi-out", 10,
            ["Pushback preparation"]
        )

        return self.tasks


if __name__ == "__main__":

    engine = TurnaroundEngine(
        datetime(2025, 1, 25, 10, 0)
    )

    results = engine.simulate()

    print("\n===== AIRCRAFT TURNAROUND =====\n")

    for name, task in results.items():

        print(
            f"{name:25} | "
            f"{task['start']:%H:%M} - "
            f"{task['end']:%H:%M}"
        )

    ready = results["Pushback preparation"]["end"]
    runway_ready = results["Taxi-out"]["end"]

    print("\nPushback ready:", ready)
    print("Runway ready:", runway_ready)