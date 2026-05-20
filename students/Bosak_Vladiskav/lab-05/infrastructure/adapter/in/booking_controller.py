from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from datetime import datetime, date
from application.command.create_booking_command import CreateBookingCommand
from application.command.cancel_booking_command import CancelBookingCommand
from application.query.get_booking_query import GetBookingQuery
from application.query.get_available_slots_query import GetAvailableSlotsQuery
from domain.exceptions.domain_exception import DomainException

router = APIRouter(prefix="/api", tags=["bookings"])

class CreateBookingRequest(BaseModel):
    user_email: str
    auditorium_id: str
    start_time: datetime
    end_time: datetime
    purpose: str | None = None

class CancelBookingRequest(BaseModel):
    reason: str

def get_booking_service():
    from infrastructure.config.dependency_injection import get_booking_service as _get_service
    return _get_service()

@router.post("/bookings")
def create_booking(request: CreateBookingRequest, service=Depends(get_booking_service)):
    try:
        command = CreateBookingCommand(
            user_email=request.user_email,
            auditorium_id=request.auditorium_id,
            start_time=request.start_time,
            end_time=request.end_time,
            purpose=request.purpose
        )
        booking_id = service.create_booking(command)
        return {"booking_id": booking_id, "status": "created"}
    except DomainException as e:
        raise HTTPException(status_code=400, detail={"code": e.code, "message": e.message})

@router.post("/bookings/{booking_id}/cancel")
def cancel_booking(booking_id: str, request: CancelBookingRequest, service=Depends(get_booking_service)):
    try:
        command = CancelBookingCommand(booking_id=booking_id, reason=request.reason)
        service.cancel_booking(command)
        return {"booking_id": booking_id, "status": "cancelled"}
    except DomainException as e:
        raise HTTPException(status_code=400, detail={"code": e.code, "message": e.message})

@router.get("/bookings/{booking_id}")
def get_booking(booking_id: str, service=Depends(get_booking_service)):
    query = GetBookingQuery(booking_id=booking_id)
    result = service.get_booking(query)
    if not result:
        raise HTTPException(status_code=404, detail="Booking not found")
    return result

@router.get("/slots")
def get_available_slots(auditorium_id: str, target_date: date, service=Depends(get_booking_service)):
    query = GetAvailableSlotsQuery(auditorium_id=auditorium_id, target_date=target_date)
    slots = service.get_available_slots(query)
    return {"auditorium_id": auditorium_id, "date": target_date.isoformat(), "slots": slots}