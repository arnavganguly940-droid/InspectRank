import pandas as pd
import numpy as np
import re

from pathlib import Path
from datetime import date

from sklearn.neighbors import BallTree

from backend.database import engine
from backend.services.prediction_service import feature_columns


# --------------------------------------------------
# SETTINGS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[2]

DATA_PATH = (
    BASE_DIR.parent
    / "InspectRank"
    / "data"
    / "interim"
    / "clean_inspections.csv"
)

SMOOTH_K = 5
CHAIN_MIN_LOCATIONS = 5
RADIUS_KM = 0.5

TRAIN_END = pd.Timestamp("2022-12-31")


# --------------------------------------------------
# BRAND CLEANING
# --------------------------------------------------

def clean_brand_name(df):

    brand = df["aka_name"].fillna(df["dba_name"])
    brand = brand.fillna("")

    brand = brand.str.replace(
        r"[^A-Z0-9 ]", "", regex=True
    )

    brand = brand.str.replace(
        r"\b(INC|LLC|CORP|CO|LTD)\b",
        "",
        regex=True
    )

    brand = brand.str.replace(
        r"\s+\d+$", "", regex=True
    )

    brand = brand.str.replace(
        r"\s+", " ", regex=True
    ).str.strip()

    return brand


# --------------------------------------------------
# CONVERT INSPECTION TYPE
# --------------------------------------------------

def get_type_group(inspection_type):

    value = str(inspection_type).strip().lower()

    if value in ["canvass", "routine"]:
        return "canvass"

    if "canvass re-inspection" in value:
        return "canvass_reinspection"

    if "complaint" in value:
        return "complaint"

    if value.startswith("license"):
        return "license"

    if "food poisoning" in value or value.startswith("sfp"):
        return "food_poisoning"

    return "other"


# --------------------------------------------------
# CONVERT FACILITY TYPE
# --------------------------------------------------

def get_facility_group(facility_type):

    value = str(facility_type).lower()

    if "restaurant" in value:
        return "restaurant"

    if any(word in value for word in [
        "grocery", "convenience", "gas station"
    ]):
        return "grocery"

    if "school" in value:
        return "school"

    if any(word in value for word in [
        "daycare", "children"
    ]):
        return "daycare"

    if "bakery" in value:
        return "bakery"

    if any(word in value for word in [
        "catering", "banquet"
    ]):
        return "catering"

    if any(word in value for word in [
        "tavern", "liquor"
    ]):
        return "tavern"

    if any(word in value for word in [
        "mobile", "kiosk", "special event"
    ]):
        return "mobile"

    if any(word in value for word in [
        "hospital", "long term", "shelter"
    ]):
        return "institution"

    return "other"


# --------------------------------------------------
# PARSE RISK LEVEL
# --------------------------------------------------

def get_risk_level(value):

    match = re.search(
        r"Risk\s*(\d)",
        str(value),
        re.IGNORECASE
    )

    if match:
        return int(match.group(1))

    match = re.search(r"\b([123])\b", str(value))

    if match:
        return int(match.group(1))

    return np.nan


# --------------------------------------------------
# PARSE VIOLATIONS
# --------------------------------------------------

def parse_violations(violations):

    value = str(violations or "").upper()

    n_violations = len(
        re.findall(
            r"(?:^|\| )\d{1,2}\. ",
            value
        )
    )

    has_pest = int(bool(re.search(
        r"RODENT|INSECT|ROACH|MICE|MOUSE|FLIES|PEST|DROPPINGS",
        value
    )))

    has_temperature = int(bool(re.search(
        r"TEMPERATURE|COLD HOLD|HOT HOLD|REFRIGERAT|COOLING|THERMOMETER",
        value
    )))

    has_handwash = int(bool(re.search(
        r"HAND WASH|HANDWASH|HAND SINK",
        value
    )))

    has_sanitize = int(bool(re.search(
        r"SANITIZ",
        value
    )))

    has_dirty = int(bool(re.search(
        r"NOT CLEAN|UNCLEAN|SOILED|GREASE|DIRTY|FILTH",
        value
    )))

    has_plumbing = int(bool(re.search(
        r"PLUMB|SEWAGE|LEAK|BACKFLOW|DRAIN",
        value
    )))

    return {
        "n_violations": n_violations,
        "has_pest": has_pest,
        "has_temperature": has_temperature,
        "has_handwash": has_handwash,
        "has_sanitize": has_sanitize,
        "has_dirty": has_dirty,
        "has_plumbing": has_plumbing
    }


# --------------------------------------------------
# LOAD MANUALLY RECORDED INSPECTIONS
# --------------------------------------------------

def load_manual_inspections():

    print("Loading manually recorded MySQL inspections...")

    query = """
        SELECT
            i.inspection_id,
            i.establishment_id,
            i.inspection_date,
            i.inspection_type,
            i.result,
            i.violations,
            e.name,
            e.facility_type,
            e.risk_level,
            e.latitude,
            e.longitude
        FROM inspections i
        JOIN establishments e
            ON i.establishment_id = e.establishment_id
        WHERE i.source = 'manual'
    """

    manual = pd.read_sql(query, engine)

    if manual.empty:

        print("No manual inspections found.")

        return pd.DataFrame()

    manual["inspection_date"] = pd.to_datetime(
        manual["inspection_date"]
    )

    manual["valid_outcome"] = 1

    manual["fail"] = (
        manual["result"] == "Fail"
    ).astype(int)

    manual["type_group"] = (
        manual["inspection_type"].apply(get_type_group)
    )

    manual["aka_name"] = manual["name"]
    manual["dba_name"] = manual["name"]

    manual["risk_level"] = (
        manual["risk_level"].apply(get_risk_level)
    )

    manual["facility_group"] = (
        manual["facility_type"].apply(get_facility_group)
    )

    violation_features = manual["violations"].apply(
        parse_violations
    )

    violation_features = pd.DataFrame(
        violation_features.tolist(),
        index=manual.index
    )

    manual = pd.concat(
        [manual, violation_features],
        axis=1
    )

    required_columns = [
        "establishment_id",
        "inspection_date",
        "valid_outcome",
        "fail",
        "type_group",
        "n_violations",
        "has_pest",
        "has_temperature",
        "has_handwash",
        "has_sanitize",
        "has_dirty",
        "has_plumbing",
        "aka_name",
        "dba_name",
        "risk_level",
        "facility_group",
        "latitude",
        "longitude"
    ]

    manual = manual[required_columns].copy()

    print("Manual inspections loaded:", len(manual))

    print(
        "Manual failures:",
        int(manual["fail"].sum())
    )

    return manual


# --------------------------------------------------
# MAIN FEATURE GENERATOR
# --------------------------------------------------

def generate_current_features(plan_date=None):

    if plan_date is None:
        plan_date = pd.Timestamp(date.today())
    else:
        plan_date = pd.Timestamp(plan_date)

    print("\nGenerating features for:", plan_date.date())

    print("Loading original inspection data...")

    df = pd.read_csv(DATA_PATH)

    df["inspection_date"] = pd.to_datetime(
        df["inspection_date"]
    )

    # --------------------------------------------------
    # ADD MANUAL MYSQL INSPECTIONS
    # --------------------------------------------------

    manual = load_manual_inspections()

    if not manual.empty:

        print("Combining CSV and manual inspection history...")

        df = pd.concat(
            [df, manual],
            ignore_index=True,
            sort=False
        )

    # --------------------------------------------------
    # POINT-IN-TIME FILTER
    # --------------------------------------------------

    df_before = df[
        df["inspection_date"] < plan_date
    ].copy()

    history = df_before[
        df_before["valid_outcome"] == 1
    ].copy()

    existing = pd.read_sql(
        "SELECT establishment_id FROM establishments",
        engine
    )

    existing_ids = existing["establishment_id"].tolist()

    print("Historical records:", len(df_before))
    print("Valid historical outcomes:", len(history))
    print("Database establishments:", len(existing_ids))

    if history.empty:
        raise ValueError("No valid historical inspections available.")

    # --------------------------------------------------
    # 1. TRAINING PRIOR
    # --------------------------------------------------

    routine_history = history[
        (history["type_group"] == "canvass")
        & (history["inspection_date"] <= TRAIN_END)
    ]

    prior = routine_history["fail"].mean()

    if pd.isna(prior):
        raise ValueError(
            "Unable to calculate the training failure-rate prior."
        )

    print("Training failure-rate prior:", round(prior, 4))

    # --------------------------------------------------
    # 2. ESTABLISHMENT HISTORY
    # --------------------------------------------------

    print("Calculating establishment history...")

    grouped = history.groupby("establishment_id")

    features = grouped.agg(
        prev_n_inspections=("fail", "count"),
        prev_n_fails=("fail", "sum"),
        first_date=("inspection_date", "min"),
        last_date=("inspection_date", "max"),
        violation_total=("n_violations", "sum"),
        pest_total=("has_pest", "sum"),
        temperature_total=("has_temperature", "sum"),
        handwash_total=("has_handwash", "sum"),
        sanitize_total=("has_sanitize", "sum"),
        dirty_total=("has_dirty", "sum"),
        plumbing_total=("has_plumbing", "sum")
    )

    daily = history.groupby(
        ["establishment_id", "inspection_date"]
    ).agg(
        daily_fail=("fail", "sum")
    ).reset_index()

    daily["day_failed"] = (
        daily["daily_fail"] > 0
    ).astype(int)

    latest_daily = (
        daily.sort_values("inspection_date")
        .drop_duplicates("establishment_id", keep="last")
        .set_index("establishment_id")
    )

    features["last_was_fail"] = latest_daily["day_failed"]

    last_fail = (
        history[history["fail"] == 1]
        .groupby("establishment_id")["inspection_date"]
        .max()
    )

    features["last_fail_date"] = last_fail

    # --------------------------------------------------
    # 3. CANVASS HISTORY
    # --------------------------------------------------

    print("Calculating Canvass history...")

    canvass = history[
        history["type_group"] == "canvass"
    ].copy()

    canvass_features = canvass.groupby(
        "establishment_id"
    ).agg(
        prev_n_canvass=("fail", "count"),
        prev_canvass_fails=("fail", "sum")
    )

    canvass_daily = canvass.groupby(
        ["establishment_id", "inspection_date"]
    ).agg(
        daily_fail=("fail", "sum")
    ).reset_index()

    canvass_daily["day_failed"] = (
        canvass_daily["daily_fail"] > 0
    ).astype(int)

    latest_canvass_daily = (
        canvass_daily.sort_values("inspection_date")
        .drop_duplicates("establishment_id", keep="last")
        .set_index("establishment_id")
    )

    canvass_features["last_canvass_failed"] = (
        latest_canvass_daily["day_failed"]
    )

    canvass_features["last_canvass_date"] = (
        canvass_daily.groupby("establishment_id")["inspection_date"].max()
    )

    canvass_fail_date = (
        canvass[canvass["fail"] == 1]
        .groupby("establishment_id")["inspection_date"]
        .max()
    )

    canvass_features["last_canvass_fail_date"] = (
        canvass_fail_date
    )

    features = features.join(canvass_features)

    # --------------------------------------------------
    # 4. TIME FEATURES
    # --------------------------------------------------

    print("Calculating time features...")

    features["days_since_last_inspection"] = (
        plan_date - features["last_date"]
    ).dt.days

    features["days_since_last_fail"] = (
        plan_date - features["last_fail_date"]
    ).dt.days

    features["days_since_first_seen"] = (
        plan_date - features["first_date"]
    ).dt.days

    features["days_since_last_canvass"] = (
        plan_date - features["last_canvass_date"]
    ).dt.days

    features["days_since_last_canvass_fail"] = (
        plan_date - features["last_canvass_fail_date"]
    ).dt.days

    # --------------------------------------------------
    # 5. FAILURE RATE AND VIOLATION FEATURES
    # --------------------------------------------------

    print("Calculating failure rates and violations...")

    features["prev_fail_rate_smooth"] = (
        features["prev_n_fails"] + SMOOTH_K * prior
    ) / (
        features["prev_n_inspections"] + SMOOTH_K
    )

    features["is_first_inspection"] = (
        features["prev_n_inspections"] == 0
    ).astype(int)

    features["avg_violations_past"] = (
        features["violation_total"]
        / features["prev_n_inspections"]
    )

    issue_columns = {
        "pest": "pest_total",
        "temperature": "temperature_total",
        "handwash": "handwash_total",
        "sanitize": "sanitize_total",
        "dirty": "dirty_total",
        "plumbing": "plumbing_total"
    }

    for name, column in issue_columns.items():

        features["past_" + name + "_share"] = (
            features[column]
            / features["prev_n_inspections"]
        )

    # --------------------------------------------------
    # 6. CHAIN FEATURES
    # --------------------------------------------------

    print("Calculating chain features...")

    df["brand"] = clean_brand_name(df)

    chain_sizes = (
        df.groupby("brand")["establishment_id"]
        .nunique()
    )

    latest = (
        df_before.sort_values("inspection_date")
        .drop_duplicates("establishment_id", keep="last")
        .set_index("establishment_id")
    )

    latest["brand"] = clean_brand_name(latest)

    features["chain_size"] = (
        latest["brand"].map(chain_sizes)
    )

    features["is_chain"] = (
        features["chain_size"] >= CHAIN_MIN_LOCATIONS
    ).astype(int)

    # --------------------------------------------------
    # 7. STATIC FEATURES AND COORDINATES
    # --------------------------------------------------

    print("Loading latest establishment details...")

    features["risk_level"] = latest["risk_level"]

    features["facility_group"] = latest["facility_group"]

    features["latitude"] = latest["latitude"]

    features["longitude"] = latest["longitude"]

    # --------------------------------------------------
    # 8. NEIGHBOURHOOD DENSITY
    # --------------------------------------------------

    print("Calculating neighbourhood density...")

    location_data = (
        df[[
            "establishment_id",
            "latitude",
            "longitude"
        ]]
        .dropna(subset=["latitude", "longitude"])
        .drop_duplicates("establishment_id", keep="last")
        .copy()
    )

    location_data["latitude"] = pd.to_numeric(
        location_data["latitude"],
        errors="coerce"
    )

    location_data["longitude"] = pd.to_numeric(
        location_data["longitude"],
        errors="coerce"
    )

    location_data = location_data.dropna(
        subset=["latitude", "longitude"]
    )

    density = pd.Series(
        0.0,
        index=location_data["establishment_id"]
    )

    if len(location_data) > 1:

        coordinates = np.radians(
            location_data[["latitude", "longitude"]].values
        )

        tree = BallTree(
            coordinates,
            metric="haversine"
        )

        radius = RADIUS_KM / 6371.0

        neighbours = tree.query_radius(
            coordinates,
            r=radius,
            count_only=True
        )

        density = pd.Series(
            neighbours - 1,
            index=location_data["establishment_id"]
        )

    features["nb_density"] = density

    # --------------------------------------------------
    # 9. CALENDAR FEATURES
    # --------------------------------------------------

    print("Calculating calendar features...")

    features["month"] = plan_date.month

    features["day_of_week"] = plan_date.dayofweek

    # --------------------------------------------------
    # 10. REINDEX ALL ESTABLISHMENTS
    # --------------------------------------------------

    print("Preparing all establishment features...")

    features = features.reindex(existing_ids)

    # Fill numerical historical features for establishments
    # with no previous valid inspection.

    count_columns = [
        "prev_n_inspections",
        "prev_n_fails",
        "prev_n_canvass",
        "prev_canvass_fails",
        "violation_total",
        "pest_total",
        "temperature_total",
        "handwash_total",
        "sanitize_total",
        "dirty_total",
        "plumbing_total"
    ]

    for column in count_columns:

        if column in features.columns:
            features[column] = features[column].fillna(0)

    # Establishments with no inspection history.

    features["last_was_fail"] = (
        features["last_was_fail"].fillna(0)
    )

    features["last_canvass_failed"] = (
        features["last_canvass_failed"].fillna(0)
    )

    features["prev_fail_rate_smooth"] = (
        features["prev_fail_rate_smooth"].fillna(prior)
    )

    features["is_first_inspection"] = (
        features["is_first_inspection"].fillna(1)
    )

    features["avg_violations_past"] = (
        features["avg_violations_past"].fillna(0)
    )

    features["chain_size"] = (
        features["chain_size"].fillna(1)
    )

    features["is_chain"] = (
        features["is_chain"].fillna(0)
    )

    features["nb_density"] = (
        features["nb_density"].fillna(0)
    )

    for column in [
        "past_pest_share",
        "past_temperature_share",
        "past_handwash_share",
        "past_sanitize_share",
        "past_dirty_share",
        "past_plumbing_share"
    ]:

        features[column] = features[column].fillna(0)

    # --------------------------------------------------
    # 11. ENSURE EXACT MODEL FEATURE COLUMNS
    # --------------------------------------------------

    print("Selecting model features...")

    missing_columns = [
        column
        for column in feature_columns
        if column not in features.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing model features: {missing_columns}"
        )

    final_features = features[feature_columns].copy()

    # Replace infinite values with NaN.
    # The trained model pipeline handles missing values.

    final_features = final_features.replace(
        [np.inf, -np.inf],
        np.nan
    )

    print("Feature generation completed successfully.")

    print("Final feature shape:", final_features.shape)

    print("Number of model features:", len(feature_columns))

    return final_features



# --------------------------------------------------
# UPDATE MYSQL FEATURE TABLE
# --------------------------------------------------

def update_feature_table(plan_date=None):

    print("\nUpdating MySQL establishment_features table...")

    features = generate_current_features(plan_date)

    features_to_save = features.copy()

    features_to_save.index.name = "establishment_id"

    features_to_save = features_to_save.reset_index()

    features_to_save["feature_date"] = pd.Timestamp(
        plan_date if plan_date is not None else date.today()
    ).date()

    print("Total establishments:", len(features_to_save))
    print("Starting database insertion in batches...")

    # Delete old records and insert new records
    # within the same transaction.

    with engine.begin() as connection:

        connection.exec_driver_sql(
            "DELETE FROM establishment_features"
        )

        features_to_save.to_sql(
            "establishment_features",
            connection,
            if_exists="append",
            index=False,
            chunksize=500,
            method=None
        )

    print(
        "MySQL feature table updated successfully:",
        len(features_to_save),
        "establishments"
    )

    return features