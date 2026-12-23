import pandas as pd
from sqlalchemy import text

from backend.database import engine


CSV_PATH = (
    r"C:\Users\JAYA GANGULY\Documents"
    r"\InspectRank\Food_Inspections.csv"
)


def update_establishment_details():

    print("Reading original Chicago dataset...")

    df = pd.read_csv(CSV_PATH)

    # Keep only the required columns.
    df = df[["License #", "DBA Name", "Address"]].copy()

    # Convert license numbers into strings.
    df["License #"] = pd.to_numeric(
        df["License #"],
        errors="coerce"
    ).astype("Int64").astype(str)

    # Add the L prefix used in MySQL.
    df["License #"] = "L" + df["License #"]

    # Remove missing license numbers.
    df = df[df["License #"] != "L<NA>"]

    # Replace empty strings with missing values.
    df["DBA Name"] = df["DBA Name"].replace("", pd.NA)
    df["Address"] = df["Address"].replace("", pd.NA)

    # Keep one record per establishment.
    # Select the first available name and address.
    df = (
        df.groupby("License #")
        .agg({
            "DBA Name": "first",
            "Address": "first"
        })
        .reset_index()
    )

    print("Unique establishments in CSV:", len(df))

    print("\nLoading MySQL establishment IDs...")

    database_data = pd.read_sql(
        "SELECT establishment_id FROM establishments",
        engine
    )

    database_ids = set(
        database_data["establishment_id"].astype(str)
    )

    # Keep only records that exist in MySQL.
    matched_data = df[
        df["License #"].isin(database_ids)
    ].copy()

    print("Matching establishments:", len(matched_data))

    # Prepare records for bulk updating.
    records = []

    for _, row in matched_data.iterrows():

        name = row["DBA Name"]
        address = row["Address"]

        if pd.isna(name):
            name = None

        if pd.isna(address):
            address = None

        if name is not None or address is not None:

            records.append({
                "establishment_id": row["License #"],
                "name": name,
                "address": address
            })

    print("\nUpdating MySQL records...")

    update_query = text("""
        UPDATE establishments
        SET
            name = COALESCE(:name, name),
            address = COALESCE(:address, address)
        WHERE establishment_id = :establishment_id
    """)

    with engine.begin() as connection:

        connection.execute(
            update_query,
            records
        )

    print("\nESTABLISHMENT DETAILS UPDATED!")
    print("------------------------------")
    print("Records processed:", len(records))
    print("Unmatched establishments:", len(database_ids - set(df["License #"])))


if __name__ == "__main__":
    update_establishment_details()
