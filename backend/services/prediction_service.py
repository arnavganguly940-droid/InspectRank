import joblib
import pandas as pd
from pathlib import Path

# Locate the trained model
BASE_DIR = Path(__file__).resolve().parents[2]

MODEL_PATH = BASE_DIR / "models" / "inspectrank_best_pipeline.joblib"

# Load the saved model
saved_model = joblib.load(MODEL_PATH)

# Extract pipeline and feature columns
pipeline = saved_model["pipeline"]
feature_columns = saved_model["feature_columns"]

# Model information
model_name = saved_model["selected_model"]
threshold = saved_model["operating_threshold"]


def predict_failure(establishment_data):

    # Convert input data into a DataFrame
    input_data = pd.DataFrame([establishment_data])

    # Keep exactly the features used during training
    input_data = input_data[feature_columns]

    # Predict probability of failure
    probability = pipeline.predict_proba(input_data)[0][1]

    return {
        "failure_probability": float(probability),
        "predicted_failure": bool(probability >= threshold),
        "model": model_name
    }