from datetime import datetime
from domain.events.domain_event import DomainEvent

class BookingCancelledEvent(DomainEvent):
    def __init__(self, booking_id: str, reason: str, user_email: str):
        self._booking_id = booking_id
        self._reason = reason
        self._user_email = user_email
        self._occurred_at = datetime.now()
    
    def occurred_at(self) -> datetime:
        return self._occurred_at
    
    def event_name(self) -> str:
        return "booking.cancelled"