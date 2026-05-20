from sqlalchemy import Column, String, DateTime, Enum, Boolean, Integer
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.dialects.postgresql import UUID
import uuid
from datetime import datetime

Base = declarative_base()

class BookingModel(Base):
    __tablename__ = "bookings"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_email = Column(String(255), nullable=False)
    auditorium_id = Column(String(50), nullable=False)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    status = Column(Enum("pending", "confirmed", "cancelled", "expired", name="booking_status"), nullable=False)
    purpose = Column(String(500))
    created_at = Column(DateTime, default=datetime.now)

class SlotModel(Base):
    __tablename__ = "slots"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    auditorium_id = Column(String(50), nullable=False)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    status = Column(Enum("free", "locked", "booked", name="slot_status"), nullable=False)
    locked_by = Column(UUID(as_uuid=True), nullable=True)
    locked_until = Column(DateTime, nullable=True)

class AuditoriumModel(Base):
    __tablename__ = "auditoriums"
    
    id = Column(String(50), primary_key=True)
    building = Column(String(50), nullable=False)
    floor = Column(Integer, nullable=False)
    capacity = Column(Integer, nullable=False)
    has_projector = Column(Boolean, default=False)