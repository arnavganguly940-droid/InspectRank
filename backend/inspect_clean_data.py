import pandas as pd

FILE = "../InspectRank/data/interim/clean_inspections.csv"

df = pd.read_csv(FILE)

print("DATASET SHAPE:", df.shape)

print("\nCOLUMNS:")
print(df.columns.tolist())

print("\nUNIQUE ESTABLISHMENTS:")
print(df["establishment_id"].nunique())

print("\nDATE RANGE:")
print(df["inspection_date"].min(), "to", df["inspection_date"].max())

print("\nINSPECTION TYPES:")
print(df["type_group"].value_counts(dropna=False))

print("\nVALID OUTCOMES:")
print(df["valid_outcome"].value_counts(dropna=False))

print("\nMISSING VALUES:")
print(df.isna().sum().sort_values(ascending=False).head(15))

print("\nSAMPLE:")
print(df.head(3).to_string())