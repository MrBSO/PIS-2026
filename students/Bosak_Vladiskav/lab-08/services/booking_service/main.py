from fastapi import FastAPI, HTTPException
from sqlalchemy import create_engine, Column, String, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import uuid
from datetime import datetime
import pika
import json

app = FastAPI(title="Booking Service")

DATABASE_URL = "postgresql://user:pass@postgres_bookings:5432/bookings"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

class BookingModel(Base):
    __tablename__ = "bookings"
    id = Column(String, primary_key=True)
    user_email = Column(String, nullable=False)
    auditorium_id = Column(String, nullable=False)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    status = Column(String, nullable=False)
    created_at = Column(DateTime, nullable=False)
    confirmed_at = Column(DateTime, nullable=True)

Base.metadata.create_all(engine)

def publish_event(event_type: str, data: dict):
    try:
        connection = pika.BlockingConnection(pika.ConnectionParameters('rabbitmq'))
        channel = connection.channel()
        channel.queue_declare(queue='notifications', durable=True)
        
        message = json.dumps({
            "event_type": event_type,
            "data": data,
            "timestamp": str(datetime.now())
        })
        
        channel.basic_publish(
            exchange='',
            routing_key='notifications',
            body=message,
            properties=pika.BasicProperties(delivery_mode=2)
        )
        connection.close()
    except Exception as e:
        print(f"Failed to publish event: {e}")

@app.post("/api/bookings")
def create_booking(user_email: str, auditorium_id: str, start_time: datetime, end_time: datetime):
    session = SessionLocal()
    booking_id = str(uuid.uuid4())
    booking = BookingModel(
        id=booking_id,
        user_email=user_email,
        auditorium_id=auditorium_id,
        start_time=start_time,
        end_time=end_time,
        status="pending",
        created_at=datetime.now()
    )
    session.add(booking)
    session.commit()
    session.close()
    
    publish_event("booking.created", {
        "booking_id": booking_id,
        "user_email": user_email,
        "auditorium_id": auditorium_id,
        "start_time": start_time.isoformat()
    })
    
    return {"booking_id": booking_id, "status": "pending"}

@app.post("/api/bookings/{booking_id}/confirm")
def confirm_booking(booking_id: str):
    session = SessionLocal()
    booking = session.query(BookingModel).filter_by(id=booking_id).first()
    
    if not booking:
        raise HTTPException(404, "Booking not found")
    
    booking.status = "confirmed"
    booking.confirmed_at = datetime.now()
    session.commit()
    session.close()
    
    publish_event("booking.confirmed", {
        "booking_id": booking_id,
        "user_email": booking.user_email,
        "auditorium_id": booking.auditorium_id
    })
    
    return {"booking_id": booking_id, "status": "confirmed"}

@app.post("/api/bookings/{booking_id}/cancel")
def cancel_booking(booking_id: str, reason: str):
    session = SessionLocal()
    booking = session.query(BookingModel).filter_by(id=booking_id).first()
    
    if not booking:
        raise HTTPException(404, "Booking not found")
    
    booking.status = "cancelled"
    session.commit()
    session.close()
    
    publish_event("booking.cancelled", {
        "booking_id": booking_id,
        "user_email": booking.user_email,
        "auditorium_id": booking.auditorium_id,
        "reason": reason
    })
    
    return {"booking_id": booking_id, "status": "cancelled"}

@app.get("/api/bookings/{booking_id}")
def get_booking(booking_id: str):
    session = SessionLocal()
    booking = session.query(BookingModel).filter_by(id=booking_id).first()
    session.close()
    
    if not booking:
        raise HTTPException(404, "Booking not found")
    
    return {
        "id": booking.id,
        "user_email": booking.user_email,
        "auditorium_id": booking.auditorium_id,
        "start_time": booking.start_time,
        "end_time": booking.end_time,
        "status": booking.status,
        "created_at": booking.created_at
    }

@app.get("/health")
def health():
    return {"status": "ok"}