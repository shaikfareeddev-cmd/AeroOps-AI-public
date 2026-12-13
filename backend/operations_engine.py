from collections import Counter
from datetime import date, datetime, time, timedelta, timezone

from backend.simulation_clock import SimulationClock
from backend.flight_scheduler import FlightScheduler, DATA_FILE
from backend.gate_allocator import GateAllocator, OSM_FILE
from backend.runway_manager import RunwayManager


class AirportOperationsEngine:

    def __init__(self, simulation_date):

        self.simulation_date = simulation_date

        # 1. Simulation clock
        start_time = datetime.combine(
            simulation_date,
            time.min,
            tzinfo=timezone.utc
        )

        self.clock = SimulationClock(start_time)

        # 2. Load flights
        self.scheduler = FlightScheduler(DATA_FILE)

        self.flights = self.scheduler.load_flights(
            simulation_date
        )

        # 3. Runway scheduling
        self.runway_manager = RunwayManager()

        runway_results = self.runway_manager.schedule_flights(
            self.flights
        )

        self.runway_assignments = {
            result.flight_id: result
            for result in runway_results
        }

        # 4. Gate allocation
        self.gate_allocator = GateAllocator(OSM_FILE)

        self.gate_assignments = {}

        self.allocate_gates()

        print("Airport Operations Engine initialized!")

    def occupancy_window(self, flight):

        runway_time = self.runway_assignments[
            flight.flight_id
        ].assigned_time

        if flight.direction == "DEPARTURE":

            start = flight.planned_time - timedelta(
                minutes=90
            )

            end = runway_time + timedelta(
                minutes=15
            )

        else:

            start = runway_time - timedelta(
                minutes=15
            )

            end = runway_time + timedelta(
                minutes=90
            )

        return start, end

    def allocate_gates(self):

        flights = sorted(
            self.flights,
            key=lambda f: (
                self.occupancy_window(f)[0],
                f.flight_id
            )
        )

        for flight in flights:

            start, end = self.occupancy_window(flight)

            assigned_stand = None

            for stand_id in self.gate_allocator.stands:

                if self.gate_allocator.is_available(
                    stand_id, start, end
                ):

                    self.gate_allocator.occupancy[
                        stand_id
                    ].append(
                        (start, end, flight.flight_id)
                    )

                    assigned_stand = stand_id

                    break

            self.gate_assignments[
                flight.flight_id
            ] = assigned_stand

    def get_flight_status(self, flight):

        current_time = self.clock.now()

        runway_time = self.runway_assignments[
            flight.flight_id
        ].assigned_time

        if flight.direction == "DEPARTURE":

            if current_time < flight.planned_time - timedelta(minutes=90):
                return "SCHEDULED"

            if current_time < flight.planned_time - timedelta(minutes=30):
                return "BOARDING"

            if current_time < flight.planned_time:
                return "READY"

            if current_time < runway_time:
                return "HOLDING"

            if current_time < runway_time + timedelta(minutes=5):
                return "TAKING_OFF"

            return "DEPARTED"

        else:

            if current_time < flight.planned_time - timedelta(minutes=30):
                return "SCHEDULED"

            if current_time < runway_time:
                return "APPROACHING"

            if current_time < runway_time + timedelta(minutes=5):
                return "LANDING"

            return "ARRIVED"

    def get_airport_summary(self):

        statuses = Counter(
            self.get_flight_status(flight)
            for flight in self.flights
        )

        assigned_gates = sum(
            stand is not None
            for stand in self.gate_assignments.values()
        )

        total_delay = sum(
            assignment.delay_minutes
            for assignment in self.runway_assignments.values()
        )

        return {
            "simulation_time": self.clock.now(),
            "total_flights": len(self.flights),
            "assigned_gates": assigned_gates,
            "unassigned_gates": len(self.flights) - assigned_gates,
            "total_simulated_delay_minutes": round(total_delay, 2),
            "flight_statuses": dict(statuses),
            "gate_conflicts": self.gate_allocator.validate_conflicts(),
            "runway_conflicts": self.runway_manager.validate_conflicts()
        }


# ====================================
# TEST AIRPORT OPERATIONS ENGINE
# ====================================

if __name__ == "__main__":

    print("\n===== AEROOPS AI AIRPORT OPERATIONS =====")

    engine = AirportOperationsEngine(
        date(2025, 1, 1)
    )

    print("\n===== AIRPORT RESOURCES =====")

    print("Total flights:", len(engine.flights))

    print(
        "Available stands:",
        len(engine.gate_allocator.stands)
    )

    print(
        "Available runways:",
        len(engine.runway_manager.runways)
    )

    # Simulate different times of the day
    for hour in [8, 12, 18]:

        simulation_time = datetime(
            2025, 1, 1,
            hour, 0,
            tzinfo=timezone.utc
        )

        engine.clock.jump_to(simulation_time)

        summary = engine.get_airport_summary()

        print(f"\n===== {hour:02d}:00 UTC =====")

        print("Simulation time:", summary["simulation_time"])

        print("Flight statuses:")

        for status, count in sorted(
            summary["flight_statuses"].items()
        ):

            print(f"  {status}: {count}")

    print("\n===== FINAL VALIDATION =====")

    summary = engine.get_airport_summary()

    print("Assigned stands:", summary["assigned_gates"])
    print("Unassigned stands:", summary["unassigned_gates"])
    print("Gate conflicts:", summary["gate_conflicts"])
    print("Runway conflicts:", summary["runway_conflicts"])

    print(
        "Total simulated runway delay:",
        summary["total_simulated_delay_minutes"],
        "minutes"
    )

    assert summary["gate_conflicts"] == 0
    assert summary["runway_conflicts"] == 0

    print("\nAeroOps AI Operations Engine test completed!")