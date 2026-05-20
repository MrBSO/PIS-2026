from datetime import datetime
from typing import List, Optional
from domain.value_objects.user_email import UserEmail
from domain.value_objects.time_interval import TimeInterval
from domain.value_objects.booking_status import BookingStatus
from domain.exceptions.domain_exception import DomainException
from domain.events.domain_event import DomainEvent
from domain.events.booking_created_event import BookingCreatedEvent
from domain.events.booking_confirmed_event import BookingConfirmedEvent
from domain.events.booking_cancelled_event import BookingCancelledEvent

class Booking:
    CONFIRMATION_TTL_MINUTES = 15
    
    def __init__(self, booking_id: str, user_email: UserEmail, auditorium_id: str,
                 time_interval: TimeInterval, purpose: Optional[str] = None):
        self._id = booking_id
        self._user_email = user_email
        self._auditorium_id = auditorium_id
        self._time_interval = time_interval
        self._purpose = purpose
        self._status = BookingStatus.PENDING
        self._created_at = datetime.now()
        self._events: List[DomainEvent] = []
        self._register_event(BookingCreatedEvent(
            booking_id=self._id,
            user_email=self._user_email.email,
            auditorium_id=self._auditorium_id,
            start_time=self._time_interval.start_time
        ))
    
    def confirm(self) -> None:
        if self._status != BookingStatus.PENDING:
            raise DomainException(f"Бронь должна быть в статусе PENDING, текущий: {self._status}")
        
        elapsed = (datetime.now() - self._created_at).total_seconds() / 60
        if elapsed > self.CONFIRMATION_TTL_MINUTES:
            self._status = BookingStatus.EXPIRED
            raise DomainException("Время подтверждения истекло (15 минут)", code="BOOKING_EXPIRED")
        
        self._status = BookingStatus.CONFIRMED
        self._register_event(BookingConfirmedEvent(
            booking_id=self._id,
            user_email=self._user_email.email,
            auditorium_id=self._auditorium_id,
            start_time=self._time_interval.start_time
        ))
    
    def cancel(self, reason: str) -> None:
        if self._status == BookingStatus.CANCELLED:
            raise DomainException("Бронь уже отменена")
        
        if self._status == BookingStatus.CONFIRMED:
            time_until_start = (self._time_interval.start_time - datetime.now()).total_seconds() / 3600
            if time_until_start < 1:
                raise DomainException("Нельзя отменить бронь менее чем за час до начала")
        
        self._status = BookingStatus.CANCELLED
        self._register_event(BookingCancelledEvent(
            booking_id=self._id,
            reason=reason,
            user_email=self._user_email.email
        ))
    
    def _register_event(self, event: DomainEvent) -> None:
        self._events.append(event)
    
    @property
    def events(self) -> List[DomainEvent]:
        return self._events.copy()
    
    @property
    def id(self) -> str:
        return self._id
    
    @property
    def status(self) -> BookingStatus:
        return self._status