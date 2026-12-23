import pandas as pd

file_path = r"C:\Users\JAYA GANGULY\Documents\InspectRank\data\processed\model_table.csv"

data = pd.read_csv(file_path)

print("Total inspection records:", len(data))

print("Unique establishments:",
      data["establishment_id"].nunique())

print("\nInspection results:")
print(data["is_fail"].value_counts())

print("\nMissing values:")
print(data[["establishment_id", "inspection_date",
            "latitude", "longitude", "risk_level"]].isnull().sum())

print("\nUnique facility groups:")
print(data["facility_group"].value_counts())