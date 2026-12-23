import pandas as pd

from backend.services.prediction_service import (
    predict_failure,
    feature_columns
)

# Load one real row from our processed dataset
data = pd.read_csv(
    "../InspectRank/data/processed/model_table.csv",
    nrows=1
)

# Extract the 29 required features
establishment_data = data[feature_columns].iloc[0].to_dict()

# Generate prediction
result = predict_failure(establishment_data)

print("\nMODEL PREDICTION")
print("-------------------------")
print("Failure Probability:", result["failure_probability"])
print("Predicted Failure:", result["predicted_failure"])
print("Model:", result["model"])