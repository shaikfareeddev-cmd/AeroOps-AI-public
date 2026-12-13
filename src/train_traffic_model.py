from pathlib import Path

import duckdb
import pandas as pd
import numpy as np
import joblib

from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)

# 1. Configure paths

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/processed/silver/ber_flights.parquet"
OUTPUT = ROOT / "data/processed/ml"
MODELS = ROOT / "models"

OUTPUT.mkdir(parents=True, exist_ok=True)
MODELS.mkdir(exist_ok=True)

con = duckdb.connect()

con.read_parquet(str(DATA)).create_view("flights")

# 2. Extract airport movements

con.execute("""
    CREATE TEMP VIEW movements AS

    SELECT first_seen AS event_time
    FROM flights
    WHERE adep = 'EDDB' AND first_seen IS NOT NULL

    UNION ALL

    SELECT last_seen AS event_time
    FROM flights
    WHERE ades = 'EDDB' AND last_seen IS NOT NULL
""")

# 3. Generate hourly traffic

con.execute("""
    CREATE TEMP VIEW hourly_traffic AS
    SELECT
        h.hour,
        COUNT(m.event_time) AS total_movements
    FROM range(
        TIMESTAMP '2025-01-01',
        TIMESTAMP '2025-02-01',
        INTERVAL '1 hour'
    ) AS h(hour)
    LEFT JOIN movements m
        ON h.hour = date_trunc('hour', m.event_time)
    GROUP BY h.hour
""")

# 4. Feature engineering

df = con.execute("""
    WITH features AS (
        SELECT
            hour,
            EXTRACT(HOUR FROM hour) AS hour_of_day,
            EXTRACT(ISODOW FROM hour) AS day_of_week,

            CASE
                WHEN EXTRACT(ISODOW FROM hour) IN (6, 7)
                THEN 1 ELSE 0
            END AS is_weekend,

            LAG(total_movements, 1)
                OVER (ORDER BY hour) AS lag_1,

            LAG(total_movements, 24)
                OVER (ORDER BY hour) AS lag_24,

            LAG(total_movements, 168)
                OVER (ORDER BY hour) AS lag_168,

            AVG(total_movements) OVER (
                ORDER BY hour
                ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING
            ) AS rolling_mean_3,

            AVG(total_movements) OVER (
                ORDER BY hour
                ROWS BETWEEN 24 PRECEDING AND 1 PRECEDING
            ) AS rolling_mean_24,

            total_movements AS target

        FROM hourly_traffic
    )

    SELECT *
    FROM features
    WHERE lag_168 IS NOT NULL
    ORDER BY hour
""").df()

# 5. Chronological data splitting

train = df[df["hour"] < "2025-01-22"]

validation = df[
    (df["hour"] >= "2025-01-22") &
    (df["hour"] < "2025-01-25")
]

test = df[df["hour"] >= "2025-01-25"]

features = [
    "hour_of_day",
    "day_of_week",
    "is_weekend",
    "lag_1",
    "lag_24",
    "lag_168",
    "rolling_mean_3",
    "rolling_mean_24"
]

X_train = train[features]
y_train = train["target"]

X_val = validation[features]
y_val = validation["target"]

X_test = test[features]
y_test = test["target"]

# 6. Evaluation function

def evaluate(name, actual, predicted):
    predicted = np.maximum(predicted, 0)

    return {
        "Model": name,
        "MAE": mean_absolute_error(actual, predicted),
        "RMSE": np.sqrt(mean_squared_error(actual, predicted)),
        "R2": r2_score(actual, predicted)
    }

# 7. Statistical baselines

hourly_avg = train.groupby("hour_of_day")["target"].mean()

results = [
    evaluate(
        "Historical Average",
        y_val,
        validation["hour_of_day"].map(hourly_avg)
    ),
    evaluate(
        "Daily Seasonal Naive",
        y_val,
        validation["lag_24"]
    ),
    evaluate(
        "Weekly Seasonal Naive",
        y_val,
        validation["lag_168"]
    )
]

# 8. Machine learning models

models = {
    "Linear Regression": LinearRegression(),

    "Random Forest": RandomForestRegressor(
        n_estimators=200,
        max_depth=8,
        random_state=42,
        n_jobs=-1
    ),

    "Gradient Boosting": GradientBoostingRegressor(
        n_estimators=100,
        learning_rate=0.05,
        max_depth=3,
        random_state=42
    )
}

for name, model in models.items():
    model.fit(X_train, y_train)

    results.append(
        evaluate(name, y_val, model.predict(X_val))
    )

results_df = pd.DataFrame(results).sort_values("MAE")

print("\nVALIDATION RESULTS")
print(results_df.round(4).to_string(index=False))

# 9. Verify model selection

best_name = results_df.iloc[0]["Model"]

if best_name != "Random Forest":
    raise RuntimeError(
        f"Expected Random Forest, but {best_name} performed best."
    )

# 10. Retrain selected model

combined = pd.concat([train, validation])

rf = models["Random Forest"]

rf.fit(combined[features], combined["target"])

pred_test = np.maximum(rf.predict(X_test), 0)

# 11. Final test evaluation

baseline = combined.groupby("hour_of_day")["target"].mean()

baseline_test = test["hour_of_day"].map(baseline)

test_metrics = pd.DataFrame([
    evaluate("Random Forest", y_test, pred_test),
    evaluate("Historical Average", y_test, baseline_test)
])

print("\nFINAL TEST RESULTS")
print(test_metrics.round(4).to_string(index=False))

# 12. Feature importance

importance = pd.DataFrame({
    "Feature": features,
    "Importance": rf.feature_importances_
}).sort_values("Importance", ascending=False)

print("\nFEATURE IMPORTANCE")
print(importance.to_string(index=False))

# 13. Save results and model

results_df.to_csv(
    OUTPUT / "validation_results.csv", index=False
)

test_metrics.to_csv(
    OUTPUT / "test_metrics.csv", index=False
)

importance.to_csv(
    OUTPUT / "feature_importance.csv", index=False
)

test_results = test[["hour", "target"]].copy()
test_results["predicted"] = pred_test
test_results["baseline"] = baseline_test

test_results.to_csv(
    OUTPUT / "test_predictions.csv", index=False
)

joblib.dump(rf, MODELS / "traffic_forecast_rf.joblib")

con.close()

print("\nTraining pipeline completed successfully.")