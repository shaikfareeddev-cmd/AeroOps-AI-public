import duckdb

from pathlib import Path
from dataclasses import dataclass
from datetime import datetime, date, time, timedelta, timezone

from backend.simulation_clock import SimulationClock


PROJECT_DIR = Path(__file__).resolve().parents[1]

DATA_FILE = (
    PROJECT_DIR
    / "data"
    / "processed"
    / "silver"
    / "ber_flights.parquet"
)


@dataclass
class Flight:
    flight_id: int
    flight_number: str
    origin: str
    destination: str
    direction: str
    planned_time: datetime


class FlightScheduler:

    def __init__(self, data_file):
        self.data_file = data_file

        if not self.data_file.exists():
            raise FileNotFoundError(self.data_file)

    def load_flights(self, flight_date):

        con = duckdb.connect()

        try:
            rows = con.execute(
                """
                SELECT
                    id,
                    flt_id,
                    adep,
                    ades

                FROM read_parquet(?)

                WHERE CAST(dof AS DATE) = ?

                ORDER BY id
                """,
                [str(self.data_file), flight_date]
            ).fetchall()
        finally:
            con.close()

        flights = []

        for flight_id, number, origin, destination in rows:

            direction = (
                "DEPARTURE"
                if origin == "EDDB"
                else "ARRIVAL"
            )

            # Temporary, deterministic simulation time
            minute_offset = 360 + (
                (int(flight_id) * 7919) % 960
            )

            planned_time = datetime.combine(
                flight_date,
                time.min,
                tzinfo=timezone.utc
            ) + timedelta(minutes=minute_offset)

            flight = Flight(
                flight_id=int(flight_id),
                flight_number=number or "UNKNOWN",
                origin=origin or "UNKNOWN",
                destination=destination or "UNKNOWN",
                direction=direction,
                planned_time=planned_time
            )

            flights.append(flight)

        return sorted(
            flights,
            key=lambda flight: flight.planned_time
        )

    def get_status(self, flight, current_time):

        event_time = flight.planned_time

        if current_time < event_time - timedelta(minutes=30):
            return "SCHEDULED"

        if current_time < event_time:
            return (
                "BOARDING"
                if flight.direction == "DEPARTURE"
                else "APPROACHING"
            )

        return (
            "DEPARTED"
            if flight.direction == "DEPARTURE"
            else "ARRIVED"
        )


# =====================================
# TEST THE FLIGHT SCHEDULING ENGINE
# =====================================

if __name__ == "__main__":

    print("\n===== AEROOPS AI FLIGHT SCHEDULER =====")

    scheduler = FlightScheduler(DATA_FILE)

    selected_date = date(2025, 1, 1)

    flights = scheduler.load_flights(selected_date)

    print("Date:", selected_date)
    print("Total flights:", len(flights))

    print("\n===== FIRST 5 FLIGHTS =====")

    for flight in flights[:5]:

        print(
            flight.flight_number,
            "|",
            flight.origin,
            "→",
            flight.destination,
            "|",
            flight.direction,
            "|",
            flight.planned_time.strftime("%H:%M"),
            "UTC (simulated)"
        )

    if flights:

        selected_flight = flights[0]

        clock = SimulationClock(
            selected_flight.planned_time
            - timedelta(minutes=40)
        )

        print("\n===== FLIGHT STATUS SIMULATION =====")

        for minutes in [-40, -10, 10]:

            clock.jump_to(
                selected_flight.planned_time
                + timedelta(minutes=minutes)
            )

            print(
                "Simulation time:",
                clock.now().strftime("%H:%M"),
                "| Flight:",
                selected_flight.flight_number,
                "| Status:",
                scheduler.get_status(
                    selected_flight,
                    clock.now()
                )
            )
