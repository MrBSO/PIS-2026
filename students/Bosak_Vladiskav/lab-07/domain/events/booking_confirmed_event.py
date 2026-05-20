from datetime import datetime
from domain.events.domain_event import DomainEvent

class BookingConfirmedEvent(DomainEvent):
    def __init__(self, booking_id: str, user_email: str, auditorium_id: str, start_time: datetime):
        self._booking_id = booking_id
        self._user_email = user_email
        self._auditorium_id = auditorium_id
        self._start_time = start_time
        self._occurred_at = datetime.now()
    
    def occurred_at(self) -> datetime:
        return self._occurred_at
    
    def event_name(self) -> str:
        return "booking.confirmed"