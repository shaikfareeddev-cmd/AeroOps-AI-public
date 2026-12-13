from datetime import date, datetime, timedelta, timezone

from backend.operations_engine import AirportOperationsEngine
from backend.disruption_engine import DisruptionEngine


class AirportOptimizer:

    def __init__(self, engine):

        self.engine = engine

        # Multi-objective optimisation weights
        self.weights = {
            "delay": 0.30,
            "cost": 0.20,
            "passengers": 0.35,
            "capacity": 0.15
        }

        # Prototype assumptions, not measured costs
        self.cost_per_delay_minute = 85
        self.estimated_passengers_per_flight = 130

    def generate_strategies(self, start, end):

        # Select flights affected by the disruption window
        affected = [
            flight
            for flight in self.engine.flights
            if start - timedelta(minutes=30)
            <= flight.planned_time
            <= end + timedelta(minutes=30)
        ]

        departures = sorted(
            [f for f in affected if f.direction == "DEPARTURE"],
            key=lambda f: f.planned_time
        )

        arrivals = sorted(
            [f for f in affected if f.direction == "ARRIVAL"],
            key=lambda f: f.planned_time
        )

        return {
            "No intervention": {},

            "Stagger departures": {
                f.flight_id: 15
                for f in departures[:5]
            },

            "Stagger arrivals": {
                f.flight_id: 15
                for f in arrivals[:5]
            },

            "Prioritise departures": {
                f.flight_id: 20
                for f in arrivals[:5]
            },

            "Reduce peak congestion": {
                f.flight_id: 10 * (i + 1)
                for i, f in enumerate(
                    sorted(
                        affected,
                        key=lambda f: f.planned_time
                    )[:5]
                )
            }
        }

    def evaluate_strategy(
        self,
        name,
        delays,
        runway,
        start,
        end
    ):

        # Create an independent disruption scenario
        disruption = DisruptionEngine(self.engine)

        disruption.close_runway(
            runway,
            start,
            end
        )

        for flight_id, minutes in delays.items():
            disruption.delay_flight(
                flight_id,
                minutes
            )

        result = disruption.simulate()

        # Mandatory feasibility constraints
        if (
            result["runway_conflicts"] > 0
            or result["gate_conflicts"] > 0
        ):
            return None

        delay = max(
            0,
            result["additional_delay_minutes"]
        )

        # Illustrative cost estimate
        estimated_cost = (
            delay * self.cost_per_delay_minute
        )

        # Passenger-delay proxy, not actual passenger data
        passenger_impact = (
            delay * self.estimated_passengers_per_flight
        )

        capacity_pressure = result["unassigned_stands"]

        return {
            "strategy": name,
            "delay": delay,
            "cost": estimated_cost,
            "passengers": passenger_impact,
            "capacity": capacity_pressure,
            "delayed_flights": result["delayed_flights"],
            "affected_flights": result["affected_flights"]
        }

    def optimise(self, runway, start, end):

        print("\n===== AEROOPS AI OPTIMISATION =====")

        strategies = self.generate_strategies(
            start,
            end
        )

        evaluations = []

        for name, delays in strategies.items():

            print(f"\nEvaluating: {name}")

            evaluation = self.evaluate_strategy(
                name,
                delays,
                runway,
                start,
                end
            )

            if evaluation is not None:
                evaluations.append(evaluation)

        if not evaluations:
            raise RuntimeError(
                "No feasible operational strategy found"
            )

        # Normalise objectives so large numerical values
        # do not automatically dominate smaller ones.
        objectives = [
            "delay",
            "cost",
            "passengers",
            "capacity"
        ]

        minimums = {
            key: min(e[key] for e in evaluations)
            for key in objectives
        }

        maximums = {
            key: max(e[key] for e in evaluations)
            for key in objectives
        }

        for evaluation in evaluations:

            score = 0

            for objective in objectives:

                minimum = minimums[objective]
                maximum = maximums[objective]

                if maximum == minimum:
                    normalised = 0
                else:
                    normalised = (
                        evaluation[objective] - minimum
                    ) / (maximum - minimum)

                score += (
                    self.weights[objective] * normalised
                )

            evaluation["score"] = round(score, 4)

        # Lower score means lower estimated impact
        evaluations.sort(key=lambda e: e["score"])

        return evaluations


# ========================================
# TEST MULTI-OBJECTIVE OPTIMISATION
# ========================================

if __name__ == "__main__":

    print("\n===== AEROOPS AI DECISION ENGINE =====")

    engine = AirportOperationsEngine(
        date(2025, 1, 1)
    )

    optimizer = AirportOptimizer(engine)

    closure_start = datetime(
        2025, 1, 1, 9, 0,
        tzinfo=timezone.utc
    )

    closure_end = datetime(
        2025, 1, 1, 12, 0,
        tzinfo=timezone.utc
    )

    results = optimizer.optimise(
        runway="06L/24R",
        start=closure_start,
        end=closure_end
    )

    print("\n===== STRATEGY COMPARISON =====")

    for result in results:

        print("\nStrategy:", result["strategy"])

        print(
            "Additional delay:",
            result["delay"],
            "minutes"
        )

        print(
            "Estimated cost: €",
            round(result["cost"], 2)
        )

        print(
            "Passenger impact proxy:",
            round(result["passengers"], 2)
        )

        print(
            "Unassigned stands:",
            result["capacity"]
        )

        print(
            "Optimisation score:",
            result["score"]
        )

    best = results[0]

    print("\n=================================")
    print("RECOMMENDED OPERATIONAL STRATEGY")
    print("=================================")

    print("Strategy:", best["strategy"])

    print("Score:", best["score"])

    print(
        "Additional delay:",
        best["delay"],
        "minutes"
    )

    print("\nRecommendation generated successfully!")