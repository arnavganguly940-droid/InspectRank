from sqlalchemy import Column, BigInteger, String, Date, DateTime
from sqlalchemy import ForeignKey, Text, Integer, DECIMAL
from backend.database import Base


class Establishment(Base):

    __tablename__ = "establishments"

    establishment_id = Column(BigInteger, primary_key=True)
    name = Column(String(255))
    facility_type = Column(String(100))
    risk_level = Column(String(50))
    address = Column(String(255))
    latitude = Column(DECIMAL(10, 7))
    longitude = Column(DECIMAL(10, 7))


class Inspection(Base):

    __tablename__ = "inspections"

    inspection_id = Column(BigInteger, primary_key=True)
    establishment_id = Column(
        BigInteger,
        ForeignKey("establishments.establishment_id"),
        nullable=False
    )
    inspection_date = Column(Date)
    inspection_type = Column(String(100))
    result = Column(String(100))
    violations = Column(Text)


class Prediction(Base):

    __tablename__ = "predictions"

    prediction_id = Column(BigInteger, primary_key=True, autoincrement=True)
    establishment_id = Column(
        BigInteger,
        ForeignKey("establishments.establishment_id"),
        nullable=False
    )
    prediction_date = Column(DateTime)
    predicted_for_date = Column(Date)
    failure_probability = Column(DECIMAL(6, 5))
    model_version = Column(String(50))


class InspectionPlan(Base):

    __tablename__ = "inspection_plans"

    plan_id = Column(BigInteger, primary_key=True, autoincrement=True)
    plan_date = Column(Date)
    inspector_capacity = Column(Integer)
    created_at = Column(DateTime)