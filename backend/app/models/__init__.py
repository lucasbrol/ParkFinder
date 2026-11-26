"""Importa todos os modelos para registrá-los no metadata (Alembic e testes)."""
from app.models.city import City
from app.models.parking_lot import ParkingLot
from app.models.parking_record import ParkingRecord
from app.models.prediction import Prediction
from app.models.region import Region
from app.models.statistics import Statistics
from app.models.trip import Trip, TripStatus
from app.models.user import User, UserRole

__all__ = ["City", "ParkingLot", "ParkingRecord", "Trip", "TripStatus", "Prediction", "Region", "Statistics", "User", "UserRole"]
