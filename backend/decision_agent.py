import json
from uuid import uuid4
from pathlib import Path
from datetime import date, datetime, timezone

from backend.operations_engine import AirportOperationsEngine
from backend.optimization_engine import AirportOptimizer
from backend.disruption_engine import DisruptionEngine


PROJECT_DIR = Path(__file__).resolve().parents[1]

AUDIT_FILE = (
    PROJECT_DIR
    / "data"
    / "processed"
    / "audit"
    / "ai_decisions.jsonl"
)


class AeroOpsAgent:

    def __init__(self, engine, mode="advisory"):

        if mode not in ["advisory", "autonomous"]:
            raise ValueError("Invalid agent mode")

        self.engine = engine
        self.mode = mode
        self.optimizer = AirportOptimizer(engine)

        self.pending = {}
        self.active_scenario = None

        AUDIT_FILE.parent.mkdir(
            parents=True,
            exist_ok=True
        )

    def log_decision(self, event, details):

        record = {
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "mode": self.mode,
            "event": event,
            "details": details
        }

        with open(
            AUDIT_FILE,
            "a",
            encoding="utf-8"
        ) as file:

            file.write(
                json.dumps(record, default=str) + "\n"
            )

    def recommend(self, runway, start, end):

        if runway not in self.engine.runway_manager.runways:
            raise ValueError("Unknown runway")

        if start.tzinfo is None or end.tzinfo is None:
            raise ValueError("Use timezone-aware timestamps")

        if end <= start:
            raise ValueError("Invalid closure interval")

        results = self.optimizer.optimise(
            runway,
            start,
            end
        )

        best = results[0]

        strategies = self.optimizer.generate_strategies(
            start,
            end
        )

        proposal_id = str(uuid4())

        proposal = {
            "id": proposal_id,
            "strategy": best["strategy"],
            "score": best["score"],
            "estimated_delay_minutes": best["delay"],
            "estimated_cost": best["cost"],
            "runway": runway,
            "start": start,
            "end": end,
            "flight_delays": strategies[best["strategy"]]
        }

        self.pending[proposal_id] = proposal

        self.log_decision(
            "RECOMMENDATION_CREATED",
            proposal
        )

        print("\n===== AI RECOMMENDATION =====")
        print("Strategy:", proposal["strategy"])
        print("Score:", proposal["score"])
        print(
            "Estimated additional delay:",
            proposal["estimated_delay_minutes"]
        )

        if self.mode == "autonomous":
            return self.execute(proposal_id)

        return proposal

    def execute(self, proposal_id):

        if self.active_scenario is not None:
            raise RuntimeError(
                "A scenario is already active"
            )

        if proposal_id not in self.pending:
            raise ValueError("Unknown proposal")

        proposal = self.pending[proposal_id]

        disruption = DisruptionEngine(self.engine)

        disruption.close_runway(
            proposal["runway"],
            proposal["start"],
            proposal["end"]
        )

        for flight_id, minutes in proposal["flight_delays"].items():

            disruption.delay_flight(
                flight_id,
                minutes
            )

        result = disruption.simulate()

        # Mandatory conflict checks
        if (
            result["runway_conflicts"] != 0
            or result["gate_conflicts"] != 0
        ):
            self.log_decision(
                "EXECUTION_BLOCKED",
                {"proposal_id": proposal_id}
            )

            raise RuntimeError(
                "Operational conflicts detected"
            )

        # Activate the scenario in the agent's simulation state
        self.active_scenario = {
            "proposal": proposal,
            "result": result
        }

        del self.pending[proposal_id]

        self.log_decision(
            "SCENARIO_ACTIVATED",
            {
                "proposal_id": proposal_id,
                "strategy": proposal["strategy"],
                "additional_delay": result[
                    "additional_delay_minutes"
                ]
            }
        )

        print("\nDecision activated successfully!")

        return result

    def approve(self, proposal_id):

        if self.mode != "advisory":
            raise RuntimeError(
                "Manual approval is only used in advisory mode"
            )

        self.log_decision(
            "HUMAN_APPROVAL",
            {"proposal_id": proposal_id}
        )

        return self.execute(proposal_id)

    def reject(self, proposal_id):

        if proposal_id not in self.pending:
            raise ValueError("Unknown proposal")

        del self.pending[proposal_id]

        self.log_decision(
            "HUMAN_REJECTION",
            {"proposal_id": proposal_id}
        )

        print("Recommendation rejected")


# =========================================
# TEST AEROOPS AI AGENT
# =========================================

if __name__ == "__main__":

    print("\n===== AEROOPS AI AGENT =====")

    engine = AirportOperationsEngine(
        date(2025, 1, 1)
    )

    agent = AeroOpsAgent(
        engine,
        mode="advisory"
    )

    closure_start = datetime(
        2025, 1, 1, 9, 0,
        tzinfo=timezone.utc
    )

    closure_end = datetime(
        2025, 1, 1, 12, 0,
        tzinfo=timezone.utc
    )

    proposal = agent.recommend(
        runway="06L/24R",
        start=closure_start,
        end=closure_end
    )

    print("\nHuman approval required.")

    decision = input(
        "Approve recommendation? (y/n): "
    ).strip().lower()

    if decision == "y":

        results = agent.approve(
            proposal["id"]
        )

        print("\n===== EXECUTION RESULTS =====")

        print(
            "Delayed flights:",
            results["delayed_flights"]
        )

        print(
            "Additional delay:",
            results["additional_delay_minutes"]
        )

        print(
            "Runway conflicts:",
            results["runway_conflicts"]
        )

        print(
            "Gate conflicts:",
            results["gate_conflicts"]
        )

    else:

        agent.reject(
            proposal["id"]
        )

    print("\nAudit log:", AUDIT_FILE)