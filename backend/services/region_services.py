import pandas as pd

from sklearn.cluster import KMeans
from backend.database import engine


# Number of geographical zones
NUMBER_OF_ZONES = 12


def create_regions():

    print("Loading establishment locations...")

    query = """
        SELECT
            establishment_id,
            latitude,
            longitude
        FROM establishment_features
        WHERE latitude IS NOT NULL
        AND longitude IS NOT NULL
    """

    locations = pd.read_sql(query, engine)

    print("Establishments with coordinates:", len(locations))

    coordinates = locations[["latitude", "longitude"]]

    print("\nCreating geographical zones...")

    clustering = KMeans(
        n_clusters=NUMBER_OF_ZONES,
        random_state=42,
        n_init=10
    )

    locations["zone_id"] = clustering.fit_predict(coordinates)

    print("\nREGION CLUSTERING COMPLETE")
    print("--------------------------")

    print("Total geographical zones:", NUMBER_OF_ZONES)

    print("\nESTABLISHMENTS PER ZONE:")

    zone_summary = (
        locations.groupby("zone_id")
        .size()
        .sort_values(ascending=False)
    )

    print(zone_summary)

    # Save geographical assignments in MySQL
    print("\nSaving geographical zones to MySQL...")

    with engine.begin() as connection:

        connection.exec_driver_sql(
            "DELETE FROM establishment_regions"
        )

        locations[
            ["establishment_id", "zone_id"]
        ].to_sql(
            name="establishment_regions",
            con=connection,
            if_exists="append",
            index=False,
            chunksize=1000
        )

    print("\nGeographical zones saved successfully!")
    print("Total assignments:", len(locations))

    return locations


if __name__ == "__main__":
    create_regions()