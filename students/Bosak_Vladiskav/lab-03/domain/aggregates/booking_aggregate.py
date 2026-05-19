from domain.models.booking import Booking
from domain.events.domain_event import DomainEvent
from typing import List

class BookingAggregate:
    def __init__(self, booking: Booking):
        self._booking = booking
    
    def confirm(self) -> None:
        self._booking.confirm()
    
    def cancel(self, reason: str) -> None:
        self._booking.cancel(reason)
    
    def get_events(self) -> List[DomainEvent]:
        return self._booking.events
    
    @property
    def status(self):
        return self._booking.status