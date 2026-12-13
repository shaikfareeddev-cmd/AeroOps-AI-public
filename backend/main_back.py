from datetime import datetime, timedelta, timezone
from backend.recovery_integration import preview_recovery

import asyncio
from contextlib import suppress

from backend.flight_events import FlightEventEngine


from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from threading import RLock
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, Request
from pydantic import BaseModel

from backend.operations_engine import AirportOperationsEngine
from backend.decision_agent import AeroOpsAgent


# ======================================
# SHARED SIMULATION STATE
# ======================================

LOCK = RLock()


@asynccontextmanager
async def lifespan(app: FastAPI):

    print("Starting AeroOps AI Backend...")

    engine = AirportOperationsEngine(
        date(2025, 1, 1)
    )

    agent = AeroOpsAgent(
        engine,
        mode="advisory"
    )

    app.state.engine = engine
    app.state.agent = agent

    print("AeroOps AI Backend Ready!")

    yield

    print("AeroOps AI Backend Stopped.")


app = FastAPI(
    title="AeroOps AI",
    description="Airport Operations Intelligence System",
    version="1.0.0",
    lifespan=lifespan
)


# ======================================
# REQUEST MODELS
# ======================================

class SpeedRequest(BaseModel):
    speed: Literal[1, 2, 5, 10]


class TimeRequest(BaseModel):
    timestamp: datetime


class RewindRequest(BaseModel):
    minutes: int


class ModeRequest(BaseModel):
    mode: Literal["advisory", "autonomous"]


class DisruptionRequest(BaseModel):
    runway: Literal["06L/24R", "06R/24L"]
    start: datetime
    end: datetime


# ======================================
# HELPERS
# ======================================

def get_engine(request: Request):
    return request.app.state.engine


def get_agent(request: Request):
    return request.app.state.agent


def validate_time(timestamp, engine):

    if timestamp.tzinfo is None:
        raise HTTPException(
            status_code=400,
            detail="Timestamp must include a timezone"
        )

    timestamp = timestamp.astimezone(timezone.utc)

    if timestamp.date() != engine.simulation_date:
        raise HTTPException(
            status_code=400,
            detail="This prototype supports January 1, 2025 only"
        )

    return timestamp


# ======================================
# 1. HEALTH CHECK
# ======================================

@app.get("/health")
def health():

    return {
        "system": "AeroOps AI",
        "status": "running",
        "airport": "Case-study airport",
        "mode": "simulation"
    }


# ======================================
# 2. AIRPORT OPERATIONS STATUS
# ======================================

@app.get("/simulation/status")
def simulation_status(request: Request):

    with LOCK:
        engine = get_engine(request)
        agent = get_agent(request)

        return {
            "airport": "Case-study airport",
            "operations": engine.get_airport_summary(),
            "ai_mode": agent.mode,
            "active_scenario": agent.active_scenario
        }


# ======================================
# 3. FLIGHT INFORMATION
# ======================================

@app.get("/flights")
def get_flights(
    request: Request,
    limit: int = Query(default=20, ge=1, le=100)
):

    with LOCK:
        engine = get_engine(request)

        results = []

        for flight in engine.flights[:limit]:

            runway = engine.runway_assignments[
                flight.flight_id
            ]

            stand_id = engine.gate_assignments.get(
                flight.flight_id
            )

            results.append({
                "flight_id": flight.flight_id,
                "flight_number": flight.flight_number,
                "origin": flight.origin,
                "destination": flight.destination,
                "direction": flight.direction,
                "simulated_planned_time": flight.planned_time,
                "simulated_status": engine.get_flight_status(flight),
                "runway": runway.runway,
                "runway_slot": runway.assigned_time,
                "stand": stand_id,
                "simulated_runway_delay_minutes": runway.delay_minutes
            })

        return results


# ======================================
# 4. PAUSE SIMULATION
# ======================================

@app.post("/simulation/pause")
def pause_simulation(request: Request):

    with LOCK:
        engine = get_engine(request)
        engine.clock.pause()

        return {
            "status": "paused",
            "simulation_time": engine.clock.now()
        }


# ======================================
# 5. RESUME SIMULATION
# ======================================

@app.post("/simulation/resume")
def resume_simulation(request: Request):

    with LOCK:
        engine = get_engine(request)
        engine.clock.resume()

        return {
            "status": "running",
            "simulation_time": engine.clock.now()
        }


# ======================================
# 6. SIMULATION SPEED
# ======================================

@app.post("/simulation/speed")
def change_speed(
    request: Request,
    data: SpeedRequest
):

    with LOCK:
        engine = get_engine(request)

        engine.clock.set_speed(data.speed)

        return {
            "speed": engine.clock.speed,
            "simulation_time": engine.clock.now()
        }


# ======================================
# 7. JUMP TO TIME
# ======================================

@app.post("/simulation/jump")
def jump_time(
    request: Request,
    data: TimeRequest
):

    with LOCK:
        engine = get_engine(request)

        timestamp = validate_time(
            data.timestamp,
            engine
        )

        engine.clock.jump_to(timestamp)

        return {
            "simulation_time": engine.clock.now()
        }


# ======================================
# 8. REWIND CLOCK
# ======================================

@app.post("/simulation/rewind")
def rewind_time(
    request: Request,
    data: RewindRequest
):

    with LOCK:
        engine = get_engine(request)

        if data.minutes < 0:
            raise HTTPException(
                status_code=400,
                detail="Minutes must be non-negative"
            )

        target = engine.clock.now() - timedelta(
            minutes=data.minutes
        )

        validate_time(target, engine)

        engine.clock.rewind(data.minutes)

        return {
            "simulation_time": engine.clock.now(),
            "note": "Clock-only rewind; operational states are not restored"
        }


# ======================================
# 9. AI OPERATING MODE
# ======================================

@app.post("/agent/mode")
def change_agent_mode(
    request: Request,
    data: ModeRequest
):

    with LOCK:
        agent = get_agent(request)

        agent.mode = data.mode

        return {
            "ai_mode": agent.mode
        }


# ======================================
# 10. DISRUPTION RECOMMENDATIONS
# ======================================

@app.post("/disruptions/recommend")
def recommend_disruption(
    request: Request,
    data: DisruptionRequest
):

    with LOCK:
        engine = get_engine(request)
        agent = get_agent(request)

        start = validate_time(data.start, engine)
        end = validate_time(data.end, engine)

        if end <= start:
            raise HTTPException(
                status_code=400,
                detail="End must be after start"
            )

        if agent.active_scenario is not None:
            raise HTTPException(
                status_code=409,
                detail="A scenario is already active"
            )

        try:
            return agent.recommend(
                data.runway,
                start,
                end
            )

        except (ValueError, RuntimeError) as error:
            raise HTTPException(
                status_code=400,
                detail=str(error)
            )


# ======================================
# 11. APPROVE AI DECISION
# ======================================

@app.post("/disruptions/approve/{proposal_id}")
def approve_decision(
    request: Request,
    proposal_id: str
):

    with LOCK:
        agent = get_agent(request)

        try:
            return agent.approve(proposal_id)

        except (ValueError, RuntimeError) as error:
            raise HTTPException(
                status_code=409,
                detail=str(error)
            )


# ======================================
# 12. REJECT AI DECISION
# ======================================

@app.post("/disruptions/reject/{proposal_id}")
def reject_decision(
    request: Request,
    proposal_id: str
):

    with LOCK:
        agent = get_agent(request)

        try:
            agent.reject(proposal_id)

        except ValueError as error:
            raise HTTPException(
                status_code=404,
                detail=str(error)
            )

        return {
            "status": "rejected",
            "proposal_id": proposal_id
        }
# ==========================================
# AEROOPS AI — RUNWAY RECOVERY PREVIEW
# ==========================================

@app.get("/recovery/preview")
async def recovery_preview(request: Request):

    with LOCK:
        engine = request.app.state.engine

        closure_start = datetime.combine(
            engine.simulation_date,
            datetime.min.time(),
            tzinfo=timezone.utc
        ).replace(hour=9)

        closure_end = closure_start + timedelta(minutes=30)

        result = preview_recovery(
            engine=engine,
            closed_runway="06L/24R",
            closure_start=closure_start,
            closure_end=closure_end
        )

        return result    