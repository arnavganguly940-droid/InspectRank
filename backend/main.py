from fastapi import FastAPI, HTTPException
import os
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from datetime import date
from typing import Literal
from sqlalchemy import text

from backend.database import engine
from backend.run_predictions import run_predictions
from backend.create_inspection_plan import create_inspection_plan
from backend.assign_inspectors import assign_inspectors


app = FastAPI(
    title="InspectRank API",
    description="AI-powered Food Safety Inspection Planner",
    version="1.4"
)


FRONTEND_URL = os.getenv(
    "FRONTEND_URL",
    "http://localhost:5173"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        FRONTEND_URL
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# REQUEST MODELS
# --------------------------------------------------

class PlanGenerationRequest(BaseModel):
    plan_date: date


class InspectionRecordRequest(BaseModel):

    establishment_id: str = Field(min_length=1)
    inspection_date: date
    inspection_type: str = Field(min_length=1, max_length=100)

    result: Literal[
        "Pass",
        "Pass w/ Conditions",
        "Fail"
    ]

    violations: str = ""


# --------------------------------------------------
# HOME
# --------------------------------------------------

@app.get("/")
def home():

    return {
        "message": "Welcome to InspectRank!",
        "status": "Running"
    }


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.get("/health")
def health_check():

    try:

        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "database": "Connected",
            "status": "Healthy"
        }

    except Exception as e:

        return {
            "database": "Disconnected",
            "error": str(e)
        }


# --------------------------------------------------
# ESTABLISHMENTS
# --------------------------------------------------

@app.get("/establishments")
def get_establishments():

    with engine.connect() as connection:

        result = connection.execute(
            text("""
                SELECT *
                FROM establishments
                LIMIT 20
            """)
        )

        establishments = [
            dict(row)
            for row in result.mappings().all()
        ]

    return {
        "total_returned": len(establishments),
        "establishments": establishments
    }


# --------------------------------------------------
# RECORD ACTUAL INSPECTION
# --------------------------------------------------

@app.post("/record-inspection")
def record_inspection(request: InspectionRecordRequest):

    try:

        with engine.begin() as connection:

            establishment = connection.execute(
                text("""
                    SELECT establishment_id
                    FROM establishments
                    WHERE establishment_id = :establishment_id
                """),
                {
                    "establishment_id": request.establishment_id
                }
            ).first()

            if establishment is None:

                raise HTTPException(
                    status_code=404,
                    detail="Establishment not found"
                )

            if request.inspection_date > date.today():

                raise HTTPException(
                    status_code=400,
                    detail="Inspection date cannot be in the future"
                )

            duplicate = connection.execute(
                text("""
                    SELECT inspection_id
                    FROM inspections
                    WHERE establishment_id = :establishment_id
                    AND inspection_date = :inspection_date
                    AND inspection_type = :inspection_type
                    AND result = :result
                    AND COALESCE(violations, '') = :violations
                    LIMIT 1
                """),
                {
                    "establishment_id": request.establishment_id,
                    "inspection_date": request.inspection_date,
                    "inspection_type": request.inspection_type,
                    "result": request.result,
                    "violations": request.violations
                }
            ).first()

            if duplicate is not None:

                raise HTTPException(
                    status_code=409,
                    detail="This inspection record already exists"
                )

            result = connection.execute(
                text("""
                    INSERT INTO inspections (
                        establishment_id,
                        inspection_date,
                        inspection_type,
                        result,
                        violations,
                        source
                    )
                    VALUES (
                        :establishment_id,
                        :inspection_date,
                        :inspection_type,
                        :result,
                        :violations,
                        'manual'
                    )
                """),
                {
                    "establishment_id": request.establishment_id,
                    "inspection_date": request.inspection_date,
                    "inspection_type": request.inspection_type,
                    "result": request.result,
                    "violations": request.violations
                }
            )

            new_inspection_id = result.lastrowid

        return {
            "message": "Inspection recorded successfully",
            "inspection_id": new_inspection_id,
            "establishment_id": request.establishment_id,
            "inspection_date": request.inspection_date,
            "result": request.result,
            "source": "manual",
            "stored": True
        }

    except HTTPException:
        raise

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# --------------------------------------------------
# COMPLETE INSPECTION HISTORY
# --------------------------------------------------

@app.get("/establishments/{establishment_id}/inspection-history")
def get_inspection_history(establishment_id: str):

    with engine.connect() as connection:

        establishment = connection.execute(
            text("""
                SELECT
                    establishment_id,
                    name,
                    address
                FROM establishments
                WHERE establishment_id = :establishment_id
            """),
            {
                "establishment_id": establishment_id
            }
        ).mappings().first()

        if establishment is None:

            raise HTTPException(
                status_code=404,
                detail="Establishment not found"
            )

        result = connection.execute(
            text("""
                SELECT
                    inspection_id,
                    inspection_date,
                    inspection_type,
                    result,
                    violations,
                    source
                FROM inspections
                WHERE establishment_id = :establishment_id
                ORDER BY inspection_date DESC, inspection_id DESC
            """),
            {
                "establishment_id": establishment_id
            }
        )

        inspections = [
            dict(row)
            for row in result.mappings().all()
        ]

    total_imported = sum(
        1 for inspection in inspections
        if inspection["source"] == "imported"
    )

    total_manual = sum(
        1 for inspection in inspections
        if inspection["source"] == "manual"
    )

    return {
        "establishment": dict(establishment),
        "history_summary": {
            "total_inspections": len(inspections),
            "imported_inspections": total_imported,
            "manual_inspections": total_manual
        },
        "inspection_history": inspections
    }


# --------------------------------------------------
# GET INSPECTION PLAN
# --------------------------------------------------

@app.get("/inspection-plans/{plan_id}")
def get_inspection_plan(plan_id: int):

    with engine.connect() as connection:

        plan = connection.execute(
            text("""
                SELECT *
                FROM inspection_plans
                WHERE plan_id = :plan_id
            """),
            {"plan_id": plan_id}
        ).mappings().first()

        if plan is None:

            raise HTTPException(
                status_code=404,
                detail="Inspection plan not found"
            )

        result = connection.execute(
            text("""
                SELECT
                    i.priority_rank,
                    i.establishment_id,
                    e.name,
                    e.address,
                    e.latitude,
                    e.longitude,
                    i.failure_probability,
                    i.zone_id,
                    i.inspector_id,

                    CASE
                        WHEN manual_records.establishment_id IS NOT NULL
                        THEN TRUE
                        ELSE FALSE
                    END AS is_recorded,

                    manual_records.latest_manual_inspection_date,

                    COALESCE(
                        manual_records.manual_inspection_count,
                        0
                    ) AS manual_inspection_count

                FROM inspection_plan_items i

                JOIN establishments e
                    ON i.establishment_id = e.establishment_id

                LEFT JOIN (
                    SELECT
                        establishment_id,
                        MAX(inspection_date)
                            AS latest_manual_inspection_date,
                        COUNT(*) AS manual_inspection_count

                    FROM inspections

                    WHERE source = 'manual'

                    GROUP BY establishment_id

                ) manual_records

                    ON i.establishment_id =
                       manual_records.establishment_id

                WHERE i.plan_id = :plan_id

                ORDER BY i.priority_rank
            """),
            {"plan_id": plan_id}
        )

        establishments = [
            dict(row)
            for row in result.mappings().all()
        ]

    return {
        "plan_details": dict(plan),
        "total_selected": len(establishments),
        "establishments": establishments
    }


# --------------------------------------------------
# INSPECTOR SCHEDULE
# --------------------------------------------------

@app.get("/inspectors/{inspector_id}/schedule")
def get_inspector_schedule(
    inspector_id: int,
    plan_id: int
):

    with engine.connect() as connection:

        inspector = connection.execute(
            text("""
                SELECT *
                FROM inspectors
                WHERE inspector_id = :inspector_id
            """),
            {"inspector_id": inspector_id}
        ).mappings().first()

        if inspector is None:

            raise HTTPException(
                status_code=404,
                detail="Inspector not found"
            )

        result = connection.execute(
            text("""
                SELECT
                    i.priority_rank,
                    e.establishment_id,
                    e.name,
                    e.address,
                    e.latitude,
                    e.longitude,
                    i.failure_probability,
                    i.zone_id
                FROM inspection_plan_items i
                JOIN establishments e
                    ON i.establishment_id = e.establishment_id
                WHERE i.plan_id = :plan_id
                AND i.inspector_id = :inspector_id
                ORDER BY i.priority_rank
            """),
            {
                "plan_id": plan_id,
                "inspector_id": inspector_id
            }
        )

        schedule = [
            dict(row)
            for row in result.mappings().all()
        ]

    return {
        "inspector": dict(inspector),
        "plan_id": plan_id,
        "total_assigned": len(schedule),
        "schedule": schedule
    }


# --------------------------------------------------
# INSPECTOR DASHBOARD
# --------------------------------------------------

@app.get("/inspectors/dashboard")
def get_inspector_dashboard(plan_id: int):

    with engine.connect() as connection:

        plan = connection.execute(
            text("""
                SELECT plan_id, plan_date, inspector_capacity
                FROM inspection_plans
                WHERE plan_id = :plan_id
            """),
            {"plan_id": plan_id}
        ).mappings().first()

        if plan is None:

            raise HTTPException(
                status_code=404,
                detail="Inspection plan not found"
            )

        result = connection.execute(
            text("""
                SELECT
                    ins.inspector_id,
                    ins.inspector_name,
                    ins.zone_id,
                    ins.daily_capacity,
                    COUNT(i.plan_item_id) AS assigned_inspections
                FROM inspectors ins
                LEFT JOIN inspection_plan_items i
                    ON ins.inspector_id = i.inspector_id
                    AND i.plan_id = :plan_id
                WHERE ins.is_active = TRUE
                GROUP BY
                    ins.inspector_id,
                    ins.inspector_name,
                    ins.zone_id,
                    ins.daily_capacity
                ORDER BY ins.zone_id
            """),
            {"plan_id": plan_id}
        )

        inspectors = []

        for row in result.mappings().all():

            inspector = dict(row)

            inspector["remaining_capacity"] = (
                inspector["daily_capacity"]
                - inspector["assigned_inspections"]
            )

            inspector["capacity_status"] = (
                "Within capacity"
                if inspector["remaining_capacity"] >= 0
                else "Over capacity"
            )

            inspectors.append(inspector)

    total_inspectors = len(inspectors)

    total_assigned = sum(
        inspector["assigned_inspections"]
        for inspector in inspectors
    )

    total_capacity = sum(
        inspector["daily_capacity"]
        for inspector in inspectors
    )

    total_remaining = sum(
        inspector["remaining_capacity"]
        for inspector in inspectors
    )

    return {
        "plan_details": dict(plan),
        "dashboard_summary": {
            "total_inspectors": total_inspectors,
            "total_assigned_inspections": total_assigned,
            "total_capacity": total_capacity,
            "total_remaining_capacity": total_remaining
        },
        "inspectors": inspectors
    }


# --------------------------------------------------
# GENERATE INSPECTION PLAN
# --------------------------------------------------

@app.post("/generate-inspection-plan")
def generate_inspection_plan(request: PlanGenerationRequest):

    try:

        plan_date = request.plan_date

        run_predictions(plan_date)

        create_inspection_plan(plan_date)

        with engine.connect() as connection:

            result = connection.execute(
                text("""
                    SELECT plan_id
                    FROM inspection_plans
                    WHERE plan_date = :plan_date
                    ORDER BY plan_id DESC
                    LIMIT 1
                """),
                {"plan_date": plan_date}
            ).fetchone()

        if result is None:

            raise HTTPException(
                status_code=500,
                detail="Inspection plan could not be generated"
            )

        plan_id = result[0]

        assign_inspectors(plan_id)

        return get_inspection_plan(plan_id)

    except HTTPException:
        raise

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )