import pandas as pd
from datetime import date
from sqlalchemy import text
from backend.database import engine

INSPECTOR_CAPACITY = 72
NUMBER_OF_ZONES = 12
MINIMUM_PER_ZONE = 2
RISK_SAMPLE_SIZE = 20


def create_inspection_plan(plan_date=None):

    if plan_date is None:
        plan_date = date.today()

    print("\nLoading predictions and geographical zones...")

    query = text("""
        SELECT
            p.establishment_id,
            p.failure_probability,
            r.zone_id
        FROM predictions p
        INNER JOIN establishment_regions r
            ON p.establishment_id = r.establishment_id
        WHERE p.predicted_for_date = :plan_date
    """)

    with engine.connect() as connection:
        predictions = pd.read_sql(
            query,
            connection,
            params={"plan_date": plan_date}
        )

    if predictions.empty:
        print("No predictions or geographical assignments found!")
        return

    print("Establishments available:", len(predictions))

    # Check whether the minimum allocation is possible.
    minimum_required = NUMBER_OF_ZONES * MINIMUM_PER_ZONE

    if INSPECTOR_CAPACITY < minimum_required:
        print("Inspector capacity is too small for minimum zone coverage.")
        return

    print("\nCalculating risk score for each zone...")

    zone_scores = {}

    for zone in range(NUMBER_OF_ZONES):

        zone_data = predictions[
            predictions["zone_id"] == zone
        ]

        zone_data = zone_data.sort_values(
            "failure_probability",
            ascending=False
        )

        if len(zone_data) < MINIMUM_PER_ZONE:
            print(f"Zone {zone} does not have enough establishments.")
            return

        top_candidates = zone_data.head(RISK_SAMPLE_SIZE)

        average_risk = top_candidates[
            "failure_probability"
        ].mean()

        zone_scores[zone] = average_risk

    # Reserve minimum inspections for every zone.
    remaining_slots = (
        INSPECTOR_CAPACITY - minimum_required
    )

    total_risk = sum(zone_scores.values())

    if total_risk <= 0:
        print("Invalid zone risk scores.")
        return

    print("\nCalculating risk-based inspection quotas...")

    extra_allocations = {}
    fractional_remainders = {}

    allocated_extra = 0

    for zone in range(NUMBER_OF_ZONES):

        exact_allocation = (
            remaining_slots * zone_scores[zone] / total_risk
        )

        whole_allocation = int(exact_allocation)

        extra_allocations[zone] = whole_allocation

        fractional_remainders[zone] = (
            exact_allocation - whole_allocation
        )

        allocated_extra += whole_allocation

    # Distribute leftover slots using largest remainders.
    leftover_slots = remaining_slots - allocated_extra

    zones_by_remainder = sorted(
        fractional_remainders,
        key=fractional_remainders.get,
        reverse=True
    )

    for i in range(leftover_slots):
        zone = zones_by_remainder[i]
        extra_allocations[zone] += 1

    # Combine minimum and additional allocations.
    zone_quotas = {}

    for zone in range(NUMBER_OF_ZONES):
        zone_quotas[zone] = (
            MINIMUM_PER_ZONE + extra_allocations[zone]
        )

    print("\nRISK-WEIGHTED ZONE ALLOCATION")
    print("--------------------------------")

    selected_regions = []

    for zone in range(NUMBER_OF_ZONES):

        zone_data = predictions[
            predictions["zone_id"] == zone
        ]

        zone_data = zone_data.sort_values(
            "failure_probability",
            ascending=False
        )

        quota = zone_quotas[zone]

        selected = zone_data.head(quota)

        if len(selected) < quota:
            print(f"Zone {zone} does not have enough candidates.")
            return

        selected_regions.append(selected)

        print(
            f"Zone {zone}: "
            f"Risk score = {zone_scores[zone]:.4f}, "
            f"Inspections = {quota}"
        )

    # Combine selected establishments.
    inspection_plan = pd.concat(
        selected_regions,
        ignore_index=True
    )

    # Rank all selected establishments globally.
    inspection_plan = inspection_plan.sort_values(
        "failure_probability",
        ascending=False
    ).reset_index(drop=True)

    inspection_plan["priority_rank"] = range(
        1, len(inspection_plan) + 1
    )

    if len(inspection_plan) != INSPECTOR_CAPACITY:
        print("Allocation error: total does not match capacity.")
        return

    print("\nALLOCATION COMPLETE")
    print("-------------------")
    print("Total selected:", len(inspection_plan))
    print("Inspector capacity:", INSPECTOR_CAPACITY)

    # Save the inspection plan to MySQL.
    with engine.begin() as connection:

        existing_plan = connection.execute(
            text("""
                SELECT plan_id
                FROM inspection_plans
                WHERE plan_date = :plan_date
                ORDER BY plan_id DESC
                LIMIT 1
            """),
            {"plan_date": plan_date}
        ).fetchone()

        if existing_plan:

            plan_id = existing_plan[0]

            connection.execute(
                text("""
                    DELETE FROM inspection_plan_items
                    WHERE plan_id = :plan_id
                """),
                {"plan_id": plan_id}
            )

            connection.execute(
                text("""
                    UPDATE inspection_plans
                    SET inspector_capacity = :capacity
                    WHERE plan_id = :plan_id
                """),
                {
                    "capacity": INSPECTOR_CAPACITY,
                    "plan_id": plan_id
                }
            )

        else:

            result = connection.execute(
                text("""
                    INSERT INTO inspection_plans
                    (plan_date, inspector_capacity)
                    VALUES (:plan_date, :capacity)
                """),
                {
                    "plan_date": plan_date,
                    "capacity": INSPECTOR_CAPACITY
                }
            )

            plan_id = result.lastrowid

        records = []

        for _, row in inspection_plan.iterrows():

            records.append({
                "plan_id": plan_id,
                "establishment_id": row["establishment_id"],
                "failure_probability": float(
                    row["failure_probability"]
                ),
                "priority_rank": int(row["priority_rank"]),
                "zone_id": int(row["zone_id"])
            })

        connection.execute(
            text("""
                INSERT INTO inspection_plan_items
                (
                    plan_id,
                    establishment_id,
                    failure_probability,
                    priority_rank,
                    zone_id
                )
                VALUES
                (
                    :plan_id,
                    :establishment_id,
                    :failure_probability,
                    :priority_rank,
                    :zone_id
                )
            """),
            records
        )

    print("\nINSPECTION PLAN SAVED SUCCESSFULLY!")
    print("Plan ID:", plan_id)
    print("Plan date:", plan_date)

    print("\nTOP 10 SELECTED ESTABLISHMENTS:")

    print(
        inspection_plan[
            [
                "priority_rank",
                "establishment_id",
                "failure_probability",
                "zone_id"
            ]
        ].head(10).to_string(index=False)
    )


if __name__ == "__main__":
    create_inspection_plan()
