import json
import time
import pandas as pd

from pathlib import Path
from datetime import datetime, timezone
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/processed/ml"
AUDIT = ROOT / "data/processed/audit"

AUDIT.mkdir(parents=True, exist_ok=True)

MODEL = "qwen3:4b"
INTERVAL = 60
CLOSURE = 60


def ask_ai(context):

    prompt = f"""
    You are AeroOps AI, an airport research assistant.

    Analyse these verified simulation calculations:

    {json.dumps(context, indent=2)}

    Explain:
    1. Current traffic conditions.
    2. Recommended scheduling strategy.
    3. Expected simulated benefit.
    4. Operational limitations.

    Do not invent statistics or change the recommendation.
    This is a research simulation, not live airport operations.
    Keep the response concise.
    """

    payload = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "think": False,
        "options": {
            "temperature": 0.1,
            "num_predict": 350
        }
    }

    request = Request(
        "http://localhost:11434/api/generate",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"}
    )

    with urlopen(request, timeout=180) as response:
        return json.load(response)["response"]


def run_agent():

    predictions = pd.read_csv(
        DATA / "test_predictions.csv",
        parse_dates=["hour"]
    )

    # Exclude known data-quality issues
    predictions = predictions[
        ~predictions["hour"].dt.day.isin([26, 27, 28])
    ].dropna(subset=["predicted"])

    scenarios = pd.read_csv(
        DATA / "mixed_traffic_results.csv"
    )

    scenarios = scenarios[
        scenarios["closure_minutes"] == CLOSURE
    ]

    if predictions.empty or scenarios.empty:
        raise ValueError("Required simulation data unavailable")

    print("\nAEROOPS AI AGENT ONLINE")
    print("Model:", MODEL)
    print("Mode: Historical replay")

    index = 0

    while True:

        forecast = predictions.iloc[
            index % len(predictions)
        ]

        predicted = float(forecast["predicted"])

        # Approximate half of traffic as arrivals
        estimated_arrivals = predicted * 0.5

        closest = (
            scenarios["arrivals_per_hour"]
            - estimated_arrivals
        ).abs().idxmin()

        scenario = scenarios.loc[closest]

        # Protect operational performance
        approved = bool(
            scenario["minutes_saved"] > 0
            and scenario["arrival_minutes_saved"] >= -1e-8
            and scenario["departure_minutes_saved"] >= -1e-8
            and scenario["lateness_saved"] >= -1e-8
            and scenario["dynamic_on_time"]
            >= scenario["baseline_on_time"]
        )

        context = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "replay_hour": str(forecast["hour"]),
            "predicted_movements": round(predicted, 2),
            "estimated_arrivals": round(estimated_arrivals, 2),
            "synthetic_arrival_rate":
                int(scenario["arrivals_per_hour"]),
            "simulated_closure_minutes": CLOSURE,
            "recommendation":
                "dynamic" if approved else "closure_aware",
            "simulated_minutes_saved":
                round(float(scenario["minutes_saved"]), 2)
                if approved else 0
        }

        try:

            context["ai_analysis"] = ask_ai(context)

        except Exception as error:

            context["ai_analysis"] = (
                f"Local LLM unavailable: {error}"
            )

        # Store latest decision
        temporary = AUDIT / "latest_agent.tmp"

        temporary.write_text(
            json.dumps(context, indent=2),
            encoding="utf-8"
        )

        temporary.replace(AUDIT / "latest_agent.json")

        # Maintain decision history
        with open(
            AUDIT / "agent_history.jsonl",
            "a",
            encoding="utf-8"
        ) as file:

            file.write(json.dumps(context) + "\n")

        print("\n" + "=" * 50)
        print(json.dumps(context, indent=2))
        print("=" * 50)

        index += 1

        time.sleep(INTERVAL)


if __name__ == "__main__":

    try:
        run_agent()

    except KeyboardInterrupt:
        print("\nAeroOps AI Agent stopped.")