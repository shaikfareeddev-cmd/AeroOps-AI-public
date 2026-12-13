from dataclasses import dataclass
from datetime import date, datetime, timedelta

from backend.flight_scheduler import FlightScheduler, DATA_FILE


@dataclass
class RunwayAssignment:
    flight_id: int
    flight_number: str
    direction: str
    runway: str
    planned_time: datetime
    assigned_time: datetime
    delay_minutes: float


class RunwayManager:

    def __init__(self):

        # the airport's two physical runways
        self.runways = {
            "06L/24R": [],
            "06R/24L": []
        }

        # Simulated separation buffer
        self.separation = timedelta(minutes=4)

        # Runway closures
        self.closures = {
            runway: []
            for runway in self.runways
        }

        self.assignments = {}

    def close_runway(self, runway, start, end):

        if runway not in self.runways:
            raise ValueError("Unknown runway")

        if end <= start:
            raise ValueError("Closure end must be after start")

        if self.assignments:
            raise RuntimeError(
                "Add closures before scheduling flights"
            )

        self.closures[runway].append((start, end))
        self.closures[runway].sort()

    def next_available_time(self, runway, planned_time):

        available_time = planned_time

        # Respect existing runway reservations
        if self.runways[runway]:
            last_assignment = self.runways[runway][-1]

            available_time = max(
                available_time,
                last_assignment.assigned_time + self.separation
            )

        # Avoid runway closure intervals
        while True:

            moved = False

            for closure_start, closure_end in self.closures[runway]:

                if (
                    available_time < closure_end
                    and available_time + self.separation > closure_start
                ):
                    available_time = closure_end
                    moved = True
                    break

            if not moved:
                return available_time

    def assign_runway(self, flight):

        if flight.flight_id in self.assignments:
            raise ValueError("Flight already assigned")

        options = []

        for runway in self.runways:

            available_time = self.next_available_time(
                runway,
                flight.planned_time
            )

            options.append((available_time, runway))

        # Select runway with earliest available slot
        assigned_time, selected_runway = min(options)

        delay = (
            assigned_time - flight.planned_time
        ).total_seconds() / 60

        assignment = RunwayAssignment(
            flight_id=flight.flight_id,
            flight_number=flight.flight_number,
            direction=flight.direction,
            runway=selected_runway,
            planned_time=flight.planned_time,
            assigned_time=assigned_time,
            delay_minutes=round(delay, 2)
        )

        self.runways[selected_runway].append(assignment)
        self.assignments[flight.flight_id] = assignment

        return assignment

    def schedule_flights(self, flights):

        sorted_flights = sorted(
            flights,
            key=lambda f: (f.planned_time, f.flight_id)
        )

        return [
            self.assign_runway(flight)
            for flight in sorted_flights
        ]

    def validate_conflicts(self):

        conflicts = 0

        for runway, assignments in self.runways.items():

            for previous, current in zip(
                assignments,
                assignments[1:]
            ):

                if (
                    current.assigned_time
                    < previous.assigned_time + self.separation
                ):
                    conflicts += 1

            for assignment in assignments:

                for start, end in self.closures[runway]:

                    if (
                        assignment.assigned_time < end
                        and assignment.assigned_time + self.separation > start
                    ):
                        conflicts += 1

        return conflicts


# =====================================
# TEST RUNWAY MANAGEMENT
# =====================================

if __name__ == "__main__":

    print("\n===== AEROOPS AI RUNWAY MANAGEMENT =====")

    scheduler = FlightScheduler(DATA_FILE)

    flights = scheduler.load_flights(
        date(2025, 1, 1)
    )

    manager = RunwayManager()

    print("Flights loaded:", len(flights))
    print("Available runways:", len(manager.runways))

    if flights:

        # Introduce a simulated runway closure
        first_time = min(
            flight.planned_time for flight in flights
        )

        closure_start = first_time + timedelta(minutes=15)
        closure_end = closure_start + timedelta(minutes=30)

        manager.close_runway(
            "06L/24R",
            closure_start,
            closure_end
        )

        print("\nSIMULATED RUNWAY CLOSURE")
        print("Runway: 06L/24R")
        print("Start:", closure_start)
        print("End:", closure_end)

        assignments = manager.schedule_flights(flights)

        total_delay = sum(
            assignment.delay_minutes
            for assignment in assignments
        )

        delayed_flights = sum(
            assignment.delay_minutes > 0
            for assignment in assignments
        )

        print("\n===== RESULTS =====")

        print("Scheduled flights:", len(assignments))
        print("Delayed flights:", delayed_flights)
        print("Total simulated delay:", round(total_delay, 2))
        print("Runway conflicts:", manager.validate_conflicts())

        print("\n===== SAMPLE RUNWAY ASSIGNMENTS =====")

        for assignment in assignments[:10]:

            print(
                assignment.flight_number,
                "|",
                assignment.direction,
                "| Runway:",
                assignment.runway,
                "| Assigned:",
                assignment.assigned_time.strftime("%H:%M"),
                "| Delay:",
                assignment.delay_minutes,
                "minutes"
            )