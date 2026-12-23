from sqlalchemy import text
from backend.database import engine


def assign_inspectors(plan_id):

    print("Loading inspection plan...")

    with engine.begin() as connection:

        # Get establishments and their geographical zones
        assignments = connection.execute(
            text("""
                SELECT
                    plan_item_id,
                    zone_id
                FROM inspection_plan_items
                WHERE plan_id = :plan_id
            """),
            {"plan_id": plan_id}
        ).mappings().all()

        # Get active inspectors
        inspectors = connection.execute(
            text("""
                SELECT inspector_id, zone_id
                FROM inspectors
                WHERE is_active = TRUE
            """)
        ).mappings().all()

        # Create zone-to-inspector mapping
        inspector_mapping = {}

        for inspector in inspectors:
            inspector_mapping[inspector["zone_id"]] = (
                inspector["inspector_id"]
            )

        print("Assigning inspectors...")

        updated_count = 0

        for item in assignments:

            zone_id = item["zone_id"]

            if zone_id not in inspector_mapping:
                continue

            inspector_id = inspector_mapping[zone_id]

            connection.execute(
                text("""
                    UPDATE inspection_plan_items
                    SET inspector_id = :inspector_id
                    WHERE plan_item_id = :plan_item_id
                """),
                {
                    "inspector_id": inspector_id,
                    "plan_item_id": item["plan_item_id"]
                }
            )

            updated_count += 1

    print("\nINSPECTOR ASSIGNMENT COMPLETE")
    print("-----------------------------")
    print("Plan ID:", plan_id)
    print("Establishments assigned:", updated_count)


if __name__ == "__main__":
    assign_inspectors(2)