from pathlib import Path
import pandas as pd

DATA = Path("data/processed/ml")


def evaluate_runway():

    print("\n===== RUNWAY OPTIMISATION =====")

    df = pd.read_csv(DATA / "dynamic_optimization.csv")

    baseline = df["baseline_delay"].sum()
    optimised = df["optimised_delay"].sum()
    saved = baseline - optimised

    print("Scenarios:", len(df))
    print("Minutes saved:", round(saved, 2))

    print(
        "Reduction %:",
        round(saved / baseline * 100, 2)
        if baseline else 0
    )

    print("Illustrative savings EUR:", saved * 130)


def evaluate_validation():

    print("\n===== STRONGER BASELINE VALIDATION =====")

    file = DATA / "validated_optimization.csv"

    if not file.exists():
        print("Validation results missing.")
        return

    df = pd.read_csv(file)

    for separation, group in df.groupby("separation"):

        baseline = group["closure_aware_delay"].sum()
        dynamic = group["dynamic_delay"].sum()

        saved = baseline - dynamic

        print("\nSeparation:", separation)
        print("Minutes saved:", round(saved, 2))

        print(
            "Reduction %:",
            round(saved / baseline * 100, 2)
            if baseline else 0
        )


def evaluate_integrated():

    print("\n===== INTEGRATED OPERATIONS =====")

    df = pd.read_csv(
        DATA / "airport_intelligence_results.csv"
    )

    print(df.to_string(index=False))


def evaluate_mixed():

    print("\n===== MIXED TRAFFIC EVALUATION =====")

    df = pd.read_csv(
        DATA / "mixed_traffic_results.csv"
    )

    # Protect arrivals, departures and punctuality
    eligible = (
        (df["minutes_saved"] > 0) &
        (df["arrival_minutes_saved"] >= -1e-8) &
        (df["departure_minutes_saved"] >= -1e-8) &
        (df["lateness_saved"] >= -1e-8) &
        (df["dynamic_on_time"] >= df["baseline_on_time"])
    )

    df["recommended_strategy"] = "closure_aware"

    df.loc[
        eligible,
        "recommended_strategy"
    ] = "dynamic"

    df["approved_minutes_saved"] = (
        df["minutes_saved"].where(eligible, 0)
    )

    print("Scenarios tested:", len(df))
    print("Improved scenarios:",
          (df["minutes_saved"] > 0).sum())

    print("Approved interventions:", eligible.sum())

    print("\n", df.round(2).to_string(index=False))

    df.to_csv(
        DATA / "final_strategy_evaluation.csv",
        index=False
    )


if __name__ == "__main__":

    evaluate_runway()
    evaluate_validation()
    evaluate_integrated()
    evaluate_mixed()

    print("\n===== EVALUATION COMPLETE =====")