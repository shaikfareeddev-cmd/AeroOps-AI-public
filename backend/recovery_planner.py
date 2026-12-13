"""AeroOps AI: runway-closure recovery prototype (simulated, not operational advice).

Uses a basic 4-minute separation heuristic for a demonstration. Actual airport
separation constraints depend on many factors and are not modeled here.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

RUNWAYS = ("06L/24R", "06R/24L")


@dataclass(frozen=True)
class FlightMovement:
    flight_id: str
    runway: str
    planned_time: datetime
    direction: str = "DEPARTURE"


def plan_runway_closure(flights, closed_runway, closure_start, closure_end, separation_minutes=4):
    """Return a simulated recovery plan without changing live engine state."""
    flights = list(flights)
    if closed_runway not in RUNWAYS:
        raise ValueError(f"Unknown runway: {closed_runway}")
    if closure_start >= closure_end or separation_minutes <= 0:
        raise ValueError("Invalid closure window or separation")
    if any(f.runway not in RUNWAYS for f in flights):
        raise ValueError("Flight assigned to an unknown runway")

    affected = [f for f in flights if f.runway == closed_runway
                and closure_start <= f.planned_time < closure_end]
    unchanged = [f for f in flights if f not in affected]
    occupied = {r: sorted(f.planned_time for f in unchanged if f.runway == r)
                for r in RUNWAYS}
    separation = timedelta(minutes=separation_minutes)
    decisions = []

    def first_free_slot(runway, earliest):
        slot = earliest
        while True:
            conflicting = next((existing for existing in occupied[runway]
                                if abs(existing - slot) < separation), None)
            if conflicting is None:
                return slot
            slot = conflicting + separation

    # Process earlier movements first. Arrival-first tie-breaker is a demo heuristic.
    for flight in sorted(affected, key=lambda f: (f.planned_time,
                                                   f.direction.upper() != "ARRIVAL")):
        alternatives = []
        for runway in RUNWAYS:
            earliest = max(flight.planned_time, closure_end) if runway == closed_runway \
                else flight.planned_time
            slot = first_free_slot(runway, earliest)
            alternatives.append((slot, runway != flight.runway, runway))
        new_time, _, new_runway = min(alternatives)
        occupied[new_runway].append(new_time)
        occupied[new_runway].sort()
        delay = round((new_time - flight.planned_time).total_seconds() / 60, 1)
        decisions.append({
            "flight_id": flight.flight_id,
            "direction": flight.direction,
            "original_runway": flight.runway,
            "recovery_runway": new_runway,
            "planned_time": flight.planned_time.isoformat(),
            "recovery_time": new_time.isoformat(),
            "additional_delay_minutes": delay,
            "action": "REASSIGN_RUNWAY" if new_runway != flight.runway else "HOLD"
        })

    return {
        "closed_runway": closed_runway,
        "closure_start": closure_start.isoformat(),
        "closure_end": closure_end.isoformat(),
        "affected_flights": len(decisions),
        "total_added_delay_minutes": round(sum(d["additional_delay_minutes"]
                                                 for d in decisions), 1),
        "decisions": decisions,
        "simulation_only": True,
    }


if __name__ == "__main__":
    import json
    def t(h, m):
        return datetime(2025, 1, 1, h, m, tzinfo=timezone.utc)

    sample = [
        FlightMovement("BER001", "06L/24R", t(9, 0), "ARRIVAL"),
        FlightMovement("BER002", "06L/24R", t(9, 4)),
        FlightMovement("BER003", "06L/24R", t(9, 8)),
        FlightMovement("BER004", "06R/24L", t(9, 2)),
        FlightMovement("BER005", "06R/24L", t(9, 12)),
    ]
    result = plan_runway_closure(sample, "06L/24R", t(9, 0), t(9, 30))
    print(json.dumps(result, indent=2))
