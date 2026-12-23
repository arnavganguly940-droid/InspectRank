import pandas as pd
from pathlib import Path
from sqlalchemy import text

from backend.database import engine
from backend.services.prediction_service import feature_columns


# Locate the original dataset
BASE_DIR = Path(__file__).resolve().parents[1]

CSV_PATH = (
    BASE_DIR.parent
    / "InspectRank"
    / "data"
    / "processed"
    / "model_table.csv"
)


# Load dataset
data = pd.read_csv(CSV_PATH)

print("Original records:", len(data))


# Keep only required ML features
required_columns = ["establishment_id", "inspection_date"] + feature_columns

data = data[required_columns].copy()


# Convert dates
data["inspection_date"] = pd.to_datetime(data["inspection_date"])

# Keep IDs as strings
data["establishment_id"] = data["establishment_id"].astype(str)


# Sort by inspection date
data = data.sort_values("inspection_date")

# Keep latest available record for each establishment
data = data.drop_duplicates(
    subset="establishment_id",
    keep="last"
)


# Store feature date
data["feature_date"] = data["inspection_date"].dt.date

# Remove original inspection_date column
data = data.drop(columns=["inspection_date"])


# Replace existing feature snapshots
with engine.begin() as connection:
    connection.execute(text("DELETE FROM establishment_features"))


# Insert into MySQL
data.to_sql(
    name="establishment_features",
    con=engine,
    if_exists="append",
    index=False,
    chunksize=500
)


print("\nFeature import successful!")
print("Establishments imported:", len(data))