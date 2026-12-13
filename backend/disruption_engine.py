from dataclasses import replace
from datetime import date, datetime, timedelta

from backend.operations_engine import AirportOperationsEngine
from backend.runway_manager import RunwayManager
from backend.gate_allocator import GateAllocator, OSM_FILE


class DisruptionEngine:

    def __init__(self, operations_engine):

        self.engine = operations_engine

        self.runway_closures = []
        self.flight_delays = {}
        self.cancelled_flights = set()
        self.closed_stands = set()

    # ==================================
    # 1. RUNWAY DISRUPTION
    # ==================================

    def close_runway(self, runway, start, end):

        self.runway_closures.append(
            (runway, start, end)
        )

        print(f"Runway closure registered: {runway}")

    # ==================================
    # 2. FLIGHT DELAY
    # ==================================

    def delay_flight(self, flight_id, minutes):

        if minutes < 0:
            raise ValueError("Delay cannot be negative")

        self.flight_delays[flight_id] = minutes

        print(
            f"Flight {flight_id} delayed by {minutes} minutes"
        )

    # ==================================
    # 3. FLIGHT CANCELLATION
    # ==================================

    def cancel_flight(self, flight_id):

        self.cancelled_flights.add(flight_id)

        print(f"Flight {flight_id} cancelled")

    # ==================================
    # 4. STAND CLOSURE
    # ==================================

    def close_stand(self, stand_id):

        self.closed_stands.add(stand_id)

        print(f"Stand {stand_id} unavailable")

    # ==================================
    # 5. REBUILD OPERATIONAL SCHEDULE
    # ==================================

    def simulate(self):

        print("\n===== DISRUPTION SIMULATION =====")

        # Create a new schedule without changing
        # the original airport operations engine.

        active_flights = []

        for flight in self.engine.flights:

            if flight.flight_id in self.cancelled_flights:
                continue

            delay = self.flight_delays.get(
                flight.flight_id, 0
            )

            updated_flight = replace(
                flight,
                planned_time=flight.planned_time
                + timedelta(minutes=delay)
            )

            active_flights.append(updated_flight)

        # Rebuild runway schedule
        runway_manager = RunwayManager()

        for runway, start, end in self.runway_closures:

            runway_manager.close_runway(
                runway, start, end
            )

        runway_results = runway_manager.schedule_flights(
            active_flights
        )

        runway_assignments = {
            result.flight_id: result
            for result in runway_results
        }

        # Rebuild stand allocations
        gate_allocator = GateAllocator(OSM_FILE)

        gate_assignments = {}

        def occupancy_window(flight):

            runway_time = runway_assignments[
                flight.flight_id
            ].assigned_time

            if flight.direction == "DEPARTURE":

                return (
                    flight.planned_time - timedelta(minutes=90),
                    runway_time + timedelta(minutes=15)
                )

            return (
                runway_time - timedelta(minutes=15),
                runway_time + timedelta(minutes=90)
            )

        for flight in sorted(
            active_flights,
            key=lambda f: (
                occupancy_window(f)[0],
                f.flight_id
            )
        ):

            start, end = occupancy_window(flight)

            assigned_stand = None

            for stand_id in gate_allocator.stands:

                if stand_id in self.closed_stands:
                    continue

                if gate_allocator.is_available(
                    stand_id, start, end
                ):

                    gate_allocator.occupancy[
                        stand_id
                    ].append(
                        (start, end, flight.flight_id)
                    )

                    assigned_stand = stand_id
                    break

            gate_assignments[
                flight.flight_id
            ] = assigned_stand

        # Compare disrupted schedule with baseline
        total_added_delay = 0
        delayed_flights = 0
        affected_flights = []

        for flight in active_flights:

            original = self.engine.runway_assignments[
                flight.flight_id
            ]

            updated = runway_assignments[
                flight.flight_id
            ]

            change_minutes = (
                updated.assigned_time - original.assigned_time
            ).total_seconds() / 60

            if change_minutes > 0:

                delayed_flights += 1
                total_added_delay += change_minutes

                affected_flights.append({
                    "flight": flight.flight_number,
                    "original_time": original.assigned_time,
                    "new_time": updated.assigned_time,
                    "additional_delay": round(
                        change_minutes, 2
                    )
                })

        results = {
            "original_flights": len(self.engine.flights),
            "active_flights": len(active_flights),
            "cancelled_flights": len(self.cancelled_flights),
            "delayed_flights": delayed_flights,
            "additional_delay_minutes": round(
                total_added_delay, 2
            ),
            "assigned_stands": sum(
                stand is not None
                for stand in gate_assignments.values()
            ),
            "unassigned_stands": sum(
                stand is None
                for stand in gate_assignments.values()
            ),
            "runway_conflicts": runway_manager.validate_conflicts(),
            "gate_conflicts": gate_allocator.validate_conflicts(),
            "affected_flights": sorted(
                affected_flights,
                key=lambda f: f["additional_delay"],
                reverse=True
            )
        }

        return results


# ==================================
# TEST DISRUPTION ENGINE
# ==================================

if __name__ == "__main__":

    print("\n===== AEROOPS AI DISRUPTION ENGINE =====")

    engine = AirportOperationsEngine(
        date(2025, 1, 1)
    )

    disruption = DisruptionEngine(engine)

    # Scenario 1: Runway closure
    disruption.close_runway(
        "06L/24R",
        datetime.fromisoformat("2025-01-01T09:00:00+00:00"),
        datetime.fromisoformat("2025-01-01T12:00:00+00:00")
    )

    # Scenario 2: Delay one flight
    if engine.flights:

        selected = engine.flights[0]

        disruption.delay_flight(
            selected.flight_id,
            45
        )

    # Scenario 3: Cancel another flight
    if len(engine.flights) > 1:

        selected = engine.flights[1]

        disruption.cancel_flight(
            selected.flight_id
        )

    # Scenario 4: Close one aircraft stand
    if engine.gate_allocator.stands:

        stand_id = next(
            iter(engine.gate_allocator.stands)
        )

        disruption.close_stand(stand_id)

    results = disruption.simulate()

    print("\n===== DISRUPTION RESULTS =====")

    for key, value in results.items():

        if key != "affected_flights":
            print(f"{key}: {value}")

    print("\n===== MOST AFFECTED FLIGHTS =====")

    for flight in results["affected_flights"][:5]:

        print(
            flight["flight"],
            "| Original:",
            flight["original_time"].strftime("%H:%M"),
            "| Updated:",
            flight["new_time"].strftime("%H:%M"),
            "| Additional delay:",
            flight["additional_delay"],
            "minutes"
        )

    assert results["runway_conflicts"] == 0
    assert results["gate_conflicts"] == 0

    print("\nDisruption simulation completed!")