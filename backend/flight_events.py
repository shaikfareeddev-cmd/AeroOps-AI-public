from datetime import timedelta


class FlightEventEngine:

    def __init__(self, operations_engine):

        self.engine = operations_engine
        self.events = []
        self.flight_states = {}
        self.recent_events = []

        self.current_time = None
        self.cursor = 0

        self.generate_events()

    def generate_events(self):

        for flight in self.engine.flights:

            assignment = self.engine.runway_assignments[
                flight.flight_id
            ]

            runway_time = assignment.assigned_time

            if flight.direction == "DEPARTURE":

                phases = [
                    ("BOARDING", -55),
                    ("READY", -20),
                    ("TAXIING", -12),
                    ("TAKEOFF", 0),
                    ("AIRBORNE", 3)
                ]

            else:

                phases = [
                    ("APPROACHING", -25),
                    ("LANDING", 0),
                    ("TAXIING_TO_GATE", 5),
                    ("ARRIVED", 20)
                ]

            for status, minutes in phases:

                event = {
                    "flight_id": flight.flight_id,
                    "flight_number": flight.flight_number,
                    "status": status,
                    "simulation_time": runway_time
                    + timedelta(minutes=minutes),
                    "runway": assignment.runway,
                    "stand": self.engine.gate_assignments.get(
                        flight.flight_id
                    )
                }

                self.events.append(event)

        self.events.sort(
            key=lambda event: (
                event["simulation_time"],
                event["flight_id"]
            )
        )

        print(
            f"Generated {len(self.events)} flight events"
        )

    def advance_to(self, simulation_time):

        # Reconstruct states if simulation time goes backwards
        if (
            self.current_time is not None
            and simulation_time < self.current_time
        ):
            self.seek(simulation_time)
            return

        new_events = []

        while self.cursor < len(self.events):

            event = self.events[self.cursor]

            if event["simulation_time"] > simulation_time:
                break

            self.flight_states[
                event["flight_id"]
            ] = event["status"]

            new_events.append(event)
            self.cursor += 1

        self.recent_events = (
            self.recent_events + new_events
        )[-100:]

        self.current_time = simulation_time

    def seek(self, simulation_time):

        self.flight_states.clear()
        self.recent_events.clear()

        self.cursor = 0
        self.current_time = None

        self.advance_to(simulation_time)

    def get_status(self, flight_id):

        return self.flight_states.get(
            flight_id,
            "SCHEDULED"
        )

    def get_recent_events(self, limit=20):

        return self.recent_events[-limit:]