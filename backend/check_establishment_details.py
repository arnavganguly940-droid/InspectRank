import pandas as pd
from backend.database import engine

CSV_PATH = (
    r"C:\Users\JAYA GANGULY\Documents"
    r"\InspectRank\Food_Inspections.csv"
)

print("Reading original dataset...")

df = pd.read_csv(CSV_PATH)

# Keep only the required columns.
df = df[["License #", "DBA Name", "Address"]].copy()

# Convert license numbers into consistent strings.
df["License #"] = pd.to_numeric(
    df["License #"], errors="coerce"
).astype("Int64").astype(str)

df["License #"] = "L" + df["License #"]

# Remove missing IDs and duplicate establishments.
df = df[df["License #"] != "<NA>"]

df = df.drop_duplicates(
    subset="License #",
    keep="first"
)

print("Unique establishments in CSV:", len(df))

print("\nLoading existing MySQL establishment IDs...")

database_data = pd.read_sql(
    "SELECT establishment_id FROM establishments",
    engine
)

database_ids = set(
    database_data["establishment_id"].astype(str)
)

csv_ids = set(df["License #"])

matched = csv_ids.intersection(database_ids)

print("\nMATCHING RESULTS")
print("----------------")
print("Establishments in MySQL:", len(database_ids))
print("Establishments in CSV:", len(csv_ids))
print("Matching establishments:", len(matched))
print("Unmatched MySQL establishments:", len(database_ids - csv_ids))

print("\nSAMPLE MATCHED RECORDS:")

print(
    df[df["License #"].isin(matched)].head(10).to_string(index=False)
)