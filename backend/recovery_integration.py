"""AeroOps AI: preview runway recovery using the real simulation schedule.

This module reads AirportOperationsEngine's existing assignments and calls the
simplified recovery planner. It does NOT alter live flight assignments.
Run from the AeroOps-AI project root:
    python -m backend.recovery_integration
"""

from datetime import date, datetime, timezone

from backend.operations_engine import AirportOperationsEngine
from backend.recovery_planner import FlightMovement, plan_runway_closure


def normalize_runway(value):
    """Map runway representations used by the simulator to the airport's two runways."""
    if value is None:
        raise ValueError("Runway assignment has no runway value")

    label = str(getattr(value, "name", value)).upper().replace(" ", "")
    if label in {"06L/24R", "06L", "24R", "NORTH", "RWY_NORTH"}:
        return "06L/24R"
    if label in {"06R/24L", "06R", "24L", "SOUTH", "RWY_SOUTH"}:
        return "06R/24L"
    if "06L" in label and "24R" in label:
        return "06L/24R"
    if "06R" in label and "24L" in label:
        return "06R/24L"
    raise ValueError(
        f"Unknown runway label {value!r}. "
        "Check the runway field in backend/runway_manager.py."
    )


def preview_recovery(engine, closed_runway, closure_start, closure_end):
    """Return a preview based on engine's actual assigned runway times."""
    movements = []

    for flight in engine.flights:
        assignment = engine.runway_assignments[flight.flight_id]
        runway_value = None
        for field in ("runway", "runway_id", "assigned_runway", "runway_name"):
            if hasattr(assignment, field):
                runway_value = getattr(assignment, field)
                break

        if runway_value is None:
            raise AttributeError(
                f"Can't locate the runway field in assignment: {assignment!r}. "
                "Please share backend/runway_manager.py."
            )

        movements.append(
            FlightMovement(
                flight_id=str(flight.flight_id),
                runway=normalize_runway(runway_value),
                planned_time=assignment.assigned_time,
                direction=flight.direction,
            )
        )

    return plan_runway_closure(
        movements,
        closed_runway=closed_runway,
        closure_start=closure_start,
        closure_end=closure_end,
    )


def main():
    engine = AirportOperationsEngine(date(2025, 1, 1))
    start = datetime(2025, 1, 1, 9, 0, tzinfo=timezone.utc)
    end = datetime(2025, 1, 1, 9, 30, tzinfo=timezone.utc)

    result = preview_recovery(engine, "06L/24R", start, end)
    print("\n=== AEROOPS AI | REAL-SCHEDULE RECOVERY PREVIEW ===")
    print("Date: 2025-01-01 | Closed runway: 06L/24R | 09:00–09:30 UTC")
    print("Flights loaded for this day:", len(engine.flights))
    print("Affected flights:", result["affected_flights"])
    print("Additional simulated delay (minutes):", result["total_added_delay_minutes"])
    print("\nFirst 10 proposed changes:")
    for decision in result["decisions"][:10]:
        print(
            f'{decision["flight_id"]}: '
            f'{decision["original_runway"]} -> {decision["recovery_runway"]} | '
            f'{decision["planned_time"]} -> {decision["recovery_time"]} | '
            f'+{decision["additional_delay_minutes"]} min'
        )

    print("\nPreview only: live assignments have NOT been modified.")


if __name__ == "__main__":
    main()
