import pandas as pd
from datetime import date

from backend.database import engine

from backend.services.prediction_service import (
    pipeline,
    feature_columns,
    model_name
)

from backend.services.feature_engineering import (
    update_feature_table
)


def run_predictions(plan_date=None):

    if plan_date is None:
        plan_date = date.today()

    plan_date = pd.Timestamp(plan_date).date()

    print("\n===================================")
    print("INSPECTRANK PREDICTION SYSTEM")
    print("Prediction date:", plan_date)
    print("===================================")

    # STEP 1: GENERATE FRESH FEATURES

    print("\nStep 1: Generating fresh features...")

    update_feature_table(plan_date)

    # STEP 2: LOAD UPDATED FEATURES

    print("\nStep 2: Loading updated features...")

    features = pd.read_sql(
        "SELECT * FROM establishment_features",
        engine
    )

    if features.empty:
        print("No feature records found!")
        return

    print("Establishments loaded:", len(features))

    establishment_ids = features["establishment_id"]

    X = features[feature_columns]

    # STEP 3: RUN MODEL

    print("\nStep 3: Running Random Forest predictions...")

    probabilities = pipeline.predict_proba(X)[:, 1]

    # STEP 4: PREPARE PREDICTIONS

    predictions = pd.DataFrame({
        "establishment_id": establishment_ids,
        "predicted_for_date": plan_date,
        "failure_probability": probabilities,
        "model_version": model_name
    })

    predictions = predictions.sort_values(
        "failure_probability",
        ascending=False
    )

    # STEP 5: STORE IN MYSQL

    print("\nStep 4: Saving predictions to MySQL...")

    with engine.begin() as connection:

        connection.exec_driver_sql(
            """
            DELETE FROM predictions
            WHERE predicted_for_date = %s
            """,
            (plan_date,)
        )

        predictions.to_sql(
            name="predictions",
            con=connection,
            if_exists="append",
            index=False,
            chunksize=1000
        )

    print("\n===================================")
    print("PREDICTIONS STORED SUCCESSFULLY")
    print("===================================")

    print("Prediction date:", plan_date)
    print("Total predictions:", len(predictions))

    print("\nTOP 10 HIGH-RISK ESTABLISHMENTS:")

    print(
        predictions.head(10).to_string(index=False)
    )


if __name__ == "__main__":

    run_predictions()