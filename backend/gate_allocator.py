import json
from pathlib import Path
from collections import defaultdict
from datetime import date, timedelta

from backend.flight_scheduler import FlightScheduler, DATA_FILE


PROJECT_DIR = Path(__file__).resolve().parents[1]

OSM_FILE = (
    PROJECT_DIR
    / "data"
    / "raw"
    / "osm"
    / "ber_airport.json"
)


class GateAllocator:

    def __init__(self, osm_file):

        with open(osm_file, "r", encoding="utf-8") as file:
            data = json.load(file)

        self.stands = {}

        for element in data["elements"]:

            tags = element.get("tags", {})

            if tags.get("aeroway") == "parking_position":

                stand_id = f"{element['type']}-{element['id']}"

                self.stands[stand_id] = (
                    tags.get("ref")
                    or tags.get("name")
                    or f"Stand {element['id']}"
                )

        # Tracks the occupied time intervals for each stand
        self.occupancy = defaultdict(list)

    def get_occupancy_window(self, flight):

        if flight.direction == "DEPARTURE":

            start = flight.planned_time - timedelta(minutes=90)
            end = flight.planned_time + timedelta(minutes=15)

        else:

            start = flight.planned_time - timedelta(minutes=15)
            end = flight.planned_time + timedelta(minutes=90)

        return start, end

    def is_available(self, stand_id, start, end):

        for occupied_start, occupied_end, _ in self.occupancy[stand_id]:

            # Two occupancy intervals overlap
            if start < occupied_end and end > occupied_start:
                return False

        return True

    def allocate(self, flight):

        start, end = self.get_occupancy_window(flight)

        for stand_id in self.stands:

            if self.is_available(stand_id, start, end):

                self.occupancy[stand_id].append(
                    (start, end, flight.flight_id)
                )

                return stand_id

        return None

    def allocate_all(self, flights):

        assignments = {}

        # Assign flights in order of stand occupancy start
        sorted_flights = sorted(
            flights,
            key=lambda flight: self.get_occupancy_window(flight)[0]
        )

        for flight in sorted_flights:

            stand_id = self.allocate(flight)

            assignments[flight.flight_id] = stand_id

        return assignments

    def validate_conflicts(self):

        conflicts = 0

        for intervals in self.occupancy.values():

            intervals = sorted(intervals)

            for previous, current in zip(intervals, intervals[1:]):

                if current[0] < previous[1]:
                    conflicts += 1

        return conflicts


if __name__ == "__main__":

    print("\n===== AEROOPS AI GATE ALLOCATION =====")

    scheduler = FlightScheduler(DATA_FILE)

    flights = scheduler.load_flights(
        date(2025, 1, 1)
    )

    allocator = GateAllocator(OSM_FILE)

    assignments = allocator.allocate_all(flights)

    assigned = sum(
        stand_id is not None
        for stand_id in assignments.values()
    )

    unassigned = len(flights) - assigned

    print("Available parking stands:", len(allocator.stands))
    print("Total flights:", len(flights))
    print("Assigned flights:", assigned)
    print("Unassigned flights:", unassigned)
    print("Stand conflicts:", allocator.validate_conflicts())

    print("\n===== SAMPLE ASSIGNMENTS =====")

    for flight in flights[:10]:

        stand_id = assignments[flight.flight_id]

        stand_name = (
            allocator.stands[stand_id]
            if stand_id is not None
            else "NO STAND AVAILABLE"
        )

        print(
            flight.flight_number,
            "|",
            flight.direction,
            "|",
            stand_name,
            "|",
            flight.planned_time.strftime("%H:%M")
        )