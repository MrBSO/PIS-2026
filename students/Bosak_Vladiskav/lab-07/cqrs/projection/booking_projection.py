from datetime import datetime
from domain.events.booking_created_event import BookingCreatedEvent
from domain.events.booking_confirmed_event import BookingConfirmedEvent
from domain.events.booking_cancelled_event import BookingCancelledEvent
from cqrs.read_model.booking_view import BookingView

class BookingProjection:
    def __init__(self, view_repository):
        self._view_repo = view_repository
        self._handlers = {
            BookingCreatedEvent: self._on_booking_created,
            BookingConfirmedEvent: self._on_booking_confirmed,
            BookingCancelledEvent: self._on_booking_cancelled,
        }
    
    def handle(self, event):
        handler = self._handlers.get(type(event))
        if handler:
            handler(event)
    
    def _on_booking_created(self, event):
        view = BookingView(
            id=event._booking_id,
            user_email=event._user_email,
            auditorium_id=event._auditorium_id,
            auditorium_building=None,
            auditorium_floor=None,
            auditorium_capacity=None,
            start_time=event._start_time,
            end_time=event._start_time,
            status="pending",
            purpose=None,
            created_at=event.occurred_at(),
            confirmed_at=None,
            cancelled_at=None,
            cancelled_reason=None,
            can_be_cancelled=False,
            time_until_start_hours=0
        )
        self._view_repo.save(view)
    
    def _on_booking_confirmed(self, event):
        view = self._view_repo.find_by_id(event._booking_id)
        if view:
            view.status = "confirmed"
            view.confirmed_at = event.occurred_at()
            self._view_repo.save(view)
    
    def _on_booking_cancelled(self, event):
        view = self._view_repo.find_by_id(event._booking_id)
        if view:
            view.status = "cancelled"
            view.cancelled_at = event.occurred_at()
            view.cancelled_reason = event._reason
            self._view_repo.save(view)