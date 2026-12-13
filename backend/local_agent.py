import json
import time
import sys
import pandas as pd

from pathlib import Path
from datetime import datetime, timezone
from urllib.request import Request, urlopen

from backend.resource_optimizer import simulate

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/processed/ml"
AUDIT = ROOT / "data/processed/audit"

AUDIT.mkdir(parents=True, exist_ok=True)

MODEL =  "qwen3:0.6b"
INTERVAL = 60


# ==========================================
# TOOL 1: AIRPORT OPERATIONS SIMULATION
# ==========================================

def evaluate(arrival_rate, closure, ground, runway):

    flights = simulate(ground, details=True)

    movements = [
        {
            "id": f"D{f['id']}",
            "direction": "departure",
            "ready": f["runway_ready"],
            "target": f["target"]
        }
        for f in flights
    ]

    for i in range(arrival_rate * 3):

        ready = i * 60 / arrival_rate

        movements.append({
            "id": f"A{i + 1}",
            "direction": "arrival",
            "ready": ready,
            "target": ready
        })

    movements.sort(
        key=lambda f: (f["ready"], f["id"])
    )

    available = [0, 0]
    separation = 3

    closure_start = 90
    closure_end = closure_start + closure

    arrival_wait = 0
    departure_wait = 0
    lateness = 0
    on_time = 0

    for i, flight in enumerate(movements):

        ready = flight["ready"]

        options = [
            max(ready, available[0]),
            max(ready, available[1])
        ]

        blocked = (
            closure > 0
            and options[0] < closure_end
            and options[0] + separation > closure_start
        )

        if blocked:
            options[0] = closure_end

        preferred = i % 2

        if runway == "dynamic" or blocked:

            selected = min(
                range(2),
                key=lambda r: (
                    options[r], r != preferred
                )
            )

        else:
            selected = preferred

        assigned = options[selected]

        assert assigned >= ready
        assert assigned >= available[selected]

        if selected == 0 and closure > 0:

            assert (
                assigned >= closure_end
                or assigned + separation <= closure_start
            )

        available[selected] = assigned + separation

        wait = assigned - ready

        if flight["direction"] == "arrival":

            arrival_wait += wait

        else:

            departure_wait += wait

            late = max(
                0, assigned - flight["target"]
            )

            lateness += late
            on_time += int(late == 0)

    missed = 0

    for f in flights:

        groups = [
            (10, f["target"] - 40),
            (15, f["target"] - 25),
            (20, f["target"] - 10)
        ]

        for count, ready in groups:

            if ready > f["boarding_complete"]:
                missed += count

    ground_time = sum(
        f["runway_ready"] - f["arrival"]
        for f in flights
    )

    return {
        "ground_strategy": ground,
        "runway_strategy": runway,
        "movements": len(movements),
        "arrival_wait": arrival_wait,
        "departure_wait": departure_wait,
        "total_wait": arrival_wait + departure_wait,
        "ground_time": ground_time,
        "total_processing": (
            ground_time + departure_wait
        ),
        "lateness": lateness,
        "on_time": on_time,
        "missed_connections": missed,
        "passenger_delay_minutes": lateness * 130
    }


# ==========================================
# TOOL 2: STRATEGY OPTIMISATION
# ==========================================

def optimise(arrival_rate, closure):

    strategies = []

    for ground in ["FCFS", "priority"]:

        for runway in ["closure_aware", "dynamic"]:

            strategies.append(
                evaluate(
                    arrival_rate,
                    closure,
                    ground,
                    runway
                )
            )

    baseline = strategies[0]

    eligible = [
        s for s in strategies

        if s["arrival_wait"] <= baseline["arrival_wait"] + 1e-8

        and s["departure_wait"] <= baseline["departure_wait"] + 1e-8

        and s["total_processing"] <= baseline["total_processing"] + 1e-8

        and s["lateness"] <= baseline["lateness"] + 1e-8

        and s["on_time"] >= baseline["on_time"]

        and s["missed_connections"] <= baseline["missed_connections"]
    ]

    best = min(
        eligible,
        key=lambda s: (
            s["total_processing"] + s["arrival_wait"],
            s["lateness"],
            s["missed_connections"]
        )
    )

    return baseline, best, strategies


# # ==========================================
# TOOL 3: LOCAL AI REASONING
# ==========================================

def ask_ai(context):

    prompt = f"""
    You are AeroOps AI.

    Runway closure: {context['simulated_closure_minutes']} minutes
    Ground strategy: {context['ground_recommendation']}
    Runway strategy: {context['recommendation']}
    Minutes saved: {context['simulated_minutes_saved']}
    On-time aircraft: {context['on_time_aircraft']}
    Total departing aircraft: {context['selected_strategy']['movements'] - context['estimated_arrivals'] * 3}
    Missed connections: {context['missed_connections']}
    Strategies evaluated: {len(context['strategies_evaluated'])}

    Explain these simulation results briefly.
    Use the exact strategy names and numbers.
    Do not invent information.
    """

    payload = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "think": False,
        "keep_alive": "5m",
        "options": {
            "temperature": 0.1,
            "num_predict": 250,
            "num_ctx": 2048,
            "num_gpu": 0
        }
    }

    request = Request(
        "http://localhost:11434/api/generate",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"}
    )

    try:

        with urlopen(request, timeout=300) as response:
            result = json.load(response)
            analysis = result.get("response", "").strip()

        if analysis:
            return analysis

        reason = "Empty LLM response"

    except Exception as error:

        reason = str(error)

    # Reliable fallback explanation
    return (
        f"Rule-based explanation ({reason})\n"
        f"Runway closure: {context['simulated_closure_minutes']} minutes.\n"
        f"Ground strategy: {context['ground_recommendation']}.\n"
        f"Runway strategy: {context['recommendation']}.\n"
        f"Minutes saved: {context['simulated_minutes_saved']}.\n"
        f"On-time aircraft: {context['on_time_aircraft']}.\n"
        f"Missed connections: {context['missed_connections']}."
    )


# ==========================================
# AUTONOMOUS EXECUTION LOOP
# ==========================================


# ==========================================
# AUTONOMOUS EXECUTION LOOP
# ==========================================

def run_agent(once=False):

    predictions = pd.read_csv(
        DATA / "test_predictions.csv",
        parse_dates=["hour"]
    )

    predictions = predictions[
        ~predictions["hour"].dt.day.isin([26, 27, 28])
    ].dropna(subset=["predicted"])

    predictions = predictions.sort_values("hour")

    if predictions.empty:
        raise ValueError("No valid forecasts available")

    index = 0

    print("\nAEROOPS AUTONOMOUS AGENT ONLINE")
    print("Model:", MODEL)
    print("Mode: Historical replay + fresh simulations")

    while True:

        forecast = predictions.iloc[
            index % len(predictions)
        ]

        predicted = max(
            0, float(forecast["predicted"])
        )

        arrival_rate = round(predicted * 0.5)

        # Inject experimental disruption scenarios
        closure = [0, 30, 60, 90][index % 4]

        print("\nRunning fresh simulations...")

        baseline, best, strategies = optimise(
            arrival_rate,
            closure
        )

        saved = baseline["total_wait"] - best["total_wait"]

        context = {
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),

            "replay_hour": str(forecast["hour"]),

            "predicted_movements": round(predicted, 2),

            "estimated_arrivals": arrival_rate,

            "simulated_closure_minutes": closure,

            "disruption_detected": closure > 0,

            "recommendation": best["runway_strategy"],

            "ground_recommendation": best["ground_strategy"],

            "simulated_minutes_saved": round(saved, 2),

            "on_time_aircraft": best["on_time"],

            "missed_connections": best["missed_connections"],

            "baseline": baseline,

            "selected_strategy": best,

            "strategies_evaluated": strategies
        }

        try:

            context["ai_analysis"] = ask_ai(context)

        except Exception as error:

            context["ai_analysis"] = (
                f"Local LLM unavailable: {error}"
            )

        context["timestamp"] = datetime.now(
            timezone.utc
        ).isoformat()

        temporary = AUDIT / "latest_agent.tmp"

        temporary.write_text(
            json.dumps(context, indent=2),
            encoding="utf-8"
        )

        temporary.replace(
            AUDIT / "latest_agent.json"
        )

        with open(
            AUDIT / "agent_history.jsonl",
            "a",
            encoding="utf-8"
        ) as file:

            file.write(json.dumps(context) + "\n")

        print("\n===== AGENT DECISION =====")

        print("Predicted movements:", predicted)
        print("Runway closure:", closure)
        print("Ground strategy:", best["ground_strategy"])
        print("Runway strategy:", best["runway_strategy"])
        print("Minutes saved:", round(saved, 2))
        print("On-time aircraft:", best["on_time"])
        print("Strategies evaluated:", len(strategies))

        print("\n", context["ai_analysis"])

        if once:
            break

        index += 1

        time.sleep(INTERVAL)


if __name__ == "__main__":

    try:

        run_agent(once="--once" in sys.argv)

    except KeyboardInterrupt:

        print("\nAeroOps AI Agent stopped.")