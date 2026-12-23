import pandas as pd
from sqlalchemy import text

from backend.database import engine


# STEP 1: Load dataset
file_path = r"C:\Users\JAYA GANGULY\Documents\InspectRank\data\processed\model_table.csv"

data = pd.read_csv(file_path)
print("Maximum ID length:", data["establishment_id"].astype(str).str.len().max())

print("Longest ID:", data.loc[
    data["establishment_id"].astype(str).str.len().idxmax(),
    "establishment_id"
])

print("Dataset loaded:", data.shape)


# --------------------------------
# 1. Prepare establishments table
# --------------------------------

establishments = data[
    [
        "establishment_id",
        "facility_group",
        "risk_level",
        "latitude",
        "longitude"
    ]
].copy()

# Rename column to match MySQL
establishments.rename(
    columns={"facility_group": "facility_type"},
    inplace=True
)

# Keep one row per establishment
establishments.drop_duplicates(
    subset=["establishment_id"],
    inplace=True
)

# Convert missing values to SQL NULL
establishments = establishments.astype(object).where(
    pd.notna(establishments), None
)


# --------------------------------
# 2. Prepare inspections table
# --------------------------------

inspections = data[
    [
        "inspection_id",
        "establishment_id",
        "inspection_date",
        "is_fail"
    ]
].copy()

# Convert date
inspections["inspection_date"] = pd.to_datetime(
    inspections["inspection_date"]
).dt.date

# Convert model target into readable result
inspections["result"] = inspections["is_fail"].map({
    0: "Pass",
    1: "Fail"
})

# These fields are unavailable in model_table.csv
inspections["inspection_type"] = None
inspections["violations"] = None

# Remove original target column
inspections.drop(columns=["is_fail"], inplace=True)

inspections = inspections.astype(object).where(
    pd.notna(inspections), None
)


# --------------------------------
# 3. Import into MySQL
# --------------------------------

establishments.to_sql(
    "establishments",
    con=engine,
    if_exists="append",
    index=False,
    chunksize=5000
)

print("Establishments imported successfully!")

inspections.to_sql(
    "inspections",
    con=engine,
    if_exists="append",
    index=False,
    chunksize=5000
)

print("Inspections imported successfully!")


# --------------------------------
# 4. Verify import
# --------------------------------

with engine.connect() as connection:
    establishment_count = connection.execute(
        text("SELECT COUNT(*) FROM establishments")
    ).scalar()

    inspection_count = connection.execute(
        text("SELECT COUNT(*) FROM inspections")
    ).scalar()

print("Total establishments:", establishment_count)
print("Total inspections:", inspection_count)