import pandas as pd
import numpy as np

from pathlib import Path
from backend.services.feature_engineering import generate_current_features


# --------------------------------------------------
# SETTINGS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]

MODEL_PATH = (
    Path.home()
    / "Documents"
    / "InspectRank"
    / "data"
    / "processed"
    / "model_table.csv"
)


# --------------------------------------------------
# LOAD ORIGINAL MODEL TABLE
# --------------------------------------------------

print("\nLoading original model table...")

original = pd.read_csv(MODEL_PATH)

original["inspection_date"] = pd.to_datetime(
    original["inspection_date"]
)

# Select a date in 2024 or 2025 with the maximum
# number of routine inspections.

recent = original[
    original["inspection_date"].dt.year.isin([2024, 2025])
]

date_counts = recent.groupby("inspection_date").size()

test_date = date_counts.idxmax()

print("Selected historical date:", test_date.date())
print("Original inspections on this date:", date_counts.max())


# --------------------------------------------------
# GENERATE BACKEND FEATURES FOR SAME DATE
# --------------------------------------------------

print("\nGenerating backend features...")

backend = generate_current_features(test_date)

if not isinstance(backend, pd.DataFrame):
    raise TypeError(
        "generate_current_features() must return a pandas DataFrame."
    )

backend = backend.copy()

if "establishment_id" not in backend.columns:
    backend = backend.reset_index()

backend["establishment_id"] = (
    backend["establishment_id"].astype(str)
)

original["establishment_id"] = (
    original["establishment_id"].astype(str)
)


# --------------------------------------------------
# SELECT ORIGINAL ROWS FROM THE SAME DATE
# --------------------------------------------------

original_day = original[
    original["inspection_date"] == test_date
].copy()

original_day = original_day.drop_duplicates(
    subset="establishment_id"
)

backend = backend.drop_duplicates(
    subset="establishment_id"
)

comparison = original_day.merge(
    backend,
    on="establishment_id",
    how="inner",
    suffixes=("_original", "_backend")
)

print("\nOriginal establishments:", len(original_day))
print("Backend establishments:", len(backend))
print("Matched establishments:", len(comparison))


# --------------------------------------------------
# COMPARE FEATURES
# --------------------------------------------------

feature_columns = [
    "prev_n_inspections",
    "prev_n_fails",
    "prev_fail_rate_smooth",
    "prev_n_canvass",
    "prev_canvass_fails",
    "last_was_fail",
    "last_canvass_failed",
    "is_first_inspection",
    "avg_violations_past",
    "past_pest_share",
    "past_temperature_share",
    "past_handwash_share",
    "past_sanitize_share",
    "past_dirty_share",
    "past_plumbing_share",
    "is_chain",
    "chain_size",
    "latitude",
    "longitude",
    "nb_density",
    "risk_level",
    "facility_group",
]

print("\nFEATURE COMPARISON")
print("-" * 55)

for feature in feature_columns:

    original_col = feature + "_original"
    backend_col = feature + "_backend"

    if original_col not in comparison.columns:
        print(feature, "-> missing from original data")
        continue

    if backend_col not in comparison.columns:
        print(feature, "-> missing from backend data")
        continue

    original_values = comparison[original_col]
    backend_values = comparison[backend_col]

    if feature == "facility_group":

        mismatch = (
            original_values.fillna("MISSING").astype(str)
            != backend_values.fillna("MISSING").astype(str)
        )

        print(
            f"{feature} -> mismatches: {mismatch.sum()}"
        )

    else:

        original_values = pd.to_numeric(
            original_values, errors="coerce"
        )

        backend_values = pd.to_numeric(
            backend_values, errors="coerce"
        )

        valid = (
            original_values.notna()
            & backend_values.notna()
        )

        if valid.sum() == 0:
            print(feature, "-> no comparable values")
            continue

        differences = (
            original_values[valid] - backend_values[valid]
        ).abs()

        mismatch = differences > 0.0001

        print(
            f"{feature} -> mismatches: {mismatch.sum()} "
            f"| max difference: {differences.max():.6f}"
        )


print("\nCOMPARISON COMPLETED")