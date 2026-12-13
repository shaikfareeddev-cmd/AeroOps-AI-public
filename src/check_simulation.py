from datetime import date
from contextlib import redirect_stdout

import io
import pandas as pd

from backend.operations_engine import AirportOperationsEngine

traffic = pd.read_csv(
    "data/processed/ml/test_predictions.csv",
    parse_dates=["hour"]
)

for day in range(25, 32):

    current_date = date(2025, 1, day)

    observed = traffic[
        traffic["hour"].dt.date == current_date
    ]["target"].sum()

    with redirect_stdout(io.StringIO()):
        engine = AirportOperationsEngine(current_date)

    print(
        current_date,
        "| Observed movements:", observed,
        "| Simulated flights:", len(engine.flights),
        "| Runway assignments:",
        len(engine.runway_assignments)
    )