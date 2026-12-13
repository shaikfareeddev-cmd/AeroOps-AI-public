
import asyncio
from fastapi import WebSocket, WebSocketDisconnect
from fastapi.encoders import jsonable_encoder
from contextlib import asynccontextmanager, suppress
from datetime import date, datetime, timedelta, timezone
from threading import RLock
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, Request
from pydantic import BaseModel


from backend.operations_engine import AirportOperationsEngine
from backend.decision_agent import AeroOpsAgent
from backend.flight_events import FlightEventEngine


# ======================================
# SHARED SIMULATION STATE
# ======================================

LOCK = RLock()



# ======================================
# CONTINUOUS SIMULATION WORKER
# ======================================

async def simulation_worker(app):

    while True:

        with LOCK:

            engine = app.state.engine
            events = app.state.event_engine

            current_time = engine.clock.now()

            previous_cursor = events.cursor

            events.advance_to(current_time)

            new_events = events.events[
                previous_cursor:events.cursor
            ]

            payload = {
                "type": "AIRPORT_UPDATE",
                "simulation_time": current_time.isoformat(),
                "speed": engine.clock.speed,
                "paused": engine.clock.paused,
                "processed_events": events.cursor,
                "new_events": new_events[-20:]
            }

            clients = list(app.state.clients)

        # Broadcast updates to connected frontends
        for client in clients:

            try:
                await client.send_json(
                    jsonable_encoder(payload)
                )

            except Exception:
                app.state.clients.discard(client)

        await asyncio.sleep(1)

   

# ======================================
# APPLICATION STARTUP
# ======================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    print("Starting AeroOps AI Backend...")

    # Initialize airport operations
    engine = AirportOperationsEngine(
        date(2025, 1, 1)
    )

    # Initialize decision agent
    agent = AeroOpsAgent(
        engine,
        mode="advisory"
    )

    # Initialize flight event engine
    event_engine = FlightEventEngine(engine)

    event_engine.seek(engine.clock.now())

    # Store shared state
    app.state.engine = engine
    app.state.agent = agent
    app.state.event_engine = event_engine
    app.state.clients = set()

    # Start continuous simulation
    app.state.clients = set()
    worker = asyncio.create_task(
        simulation_worker(app)
    )

    print("AeroOps AI Backend Ready!")

    try:
        yield

    finally:

        worker.cancel()

        with suppress(asyncio.CancelledError):
            await worker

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
        request.app.state.event_engine.advance_to(engine.clock.now())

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
                "simulated_status": request.app.state.event_engine.get_status(flight.flight_id),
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
        request.app.state.event_engine.seek(engine.clock.now())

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
        request.app.state.event_engine.seek(engine.clock.now())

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

# ======================================
# FLIGHT EVENTS API
# ======================================

@app.get("/simulation/events")
def get_simulation_events(
    request: Request,
    limit: int = Query(default=20, ge=1, le=100)
):

    with LOCK:

        engine = request.app.state.engine

        events = request.app.state.event_engine

        events.advance_to(engine.clock.now())

        return {
            "simulation_time": engine.clock.now(),

            "total_scheduled_events": len(events.events),

            "processed_events": events.cursor,

            "recent_events": events.get_recent_events(limit)
        }    
# ======================================
# LIVE AIRPORT OPERATIONS WEBSOCKET
# ======================================

@app.websocket("/ws/operations")
async def airport_operations_websocket(
    websocket: WebSocket
):

    await websocket.accept()

    websocket.app.state.clients.add(websocket)

    print("Airport dashboard connected!")

    try:

        while True:
            await websocket.receive_text()

    except WebSocketDisconnect:

        print("Airport dashboard disconnected!")

    finally:

        websocket.app.state.clients.discard(websocket)   