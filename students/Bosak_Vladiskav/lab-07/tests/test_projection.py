import pytest
from unittest.mock import Mock
from datetime import datetime, timedelta
from domain.events.booking_created_event import BookingCreatedEvent
from domain.events.booking_confirmed_event import BookingConfirmedEvent
from domain.events.booking_cancelled_event import BookingCancelledEvent
from cqrs.projection.booking_projection import BookingProjection
from cqrs.read_model.booking_view import BookingView

class TestBookingProjection:
    def setup_method(self):
        self.mock_repo = Mock()
        self.projection = BookingProjection(self.mock_repo)
    
    def test_on_booking_created_creates_view(self):
        event = BookingCreatedEvent(
            booking_id="BK-001",
            user_email="student@bstu.by",
            auditorium_id="A407",
            start_time=datetime.now()
        )
        
        self.projection.handle(event)
        
        assert self.mock_repo.save.called
        saved_view = self.mock_repo.save.call_args[0][0]
        assert saved_view.id == "BK-001"
        assert saved_view.user_email == "student@bstu.by"
        assert saved_view.auditorium_id == "A407"
        assert saved_view.status == "pending"
    
    def test_on_booking_confirmed_updates_view(self):
        existing_view = BookingView(
            id="BK-001", user_email="student@bstu.by", auditorium_id="A407",
            auditorium_building=None, auditorium_floor=None, auditorium_capacity=None,
            start_time=datetime.now(), end_time=datetime.now(), status="pending",
            purpose=None, created_at=datetime.now(), confirmed_at=None,
            cancelled_at=None, cancelled_reason=None, can_be_cancelled=False,
            time_until_start_hours=0
        )
        self.mock_repo.find_by_id.return_value = existing_view
        
        event = BookingConfirmedEvent(
            booking_id="BK-001",
            user_email="student@bstu.by",
            auditorium_id="A407",
            start_time=datetime.now()
        )
        
        self.projection.handle(event)
        
        assert existing_view.status == "confirmed"
        assert self.mock_repo.save.called
    
    def test_on_booking_cancelled_updates_view(self):
        existing_view = BookingView(
            id="BK-001", user_email="student@bstu.by", auditorium_id="A407",
            auditorium_building=None, auditorium_floor=None, auditorium_capacity=None,
            start_time=datetime.now(), end_time=datetime.now(), status="confirmed",
            purpose=None, created_at=datetime.now(), confirmed_at=datetime.now(),
            cancelled_at=None, cancelled_reason=None, can_be_cancelled=False,
            time_until_start_hours=0
        )
        self.mock_repo.find_by_id.return_value = existing_view
        
        event = BookingCancelledEvent(
            booking_id="BK-001",
            reason="передумал",
            user_email="student@bstu.by"
        )
        
        self.projection.handle(event)
        
        assert existing_view.status == "cancelled"
        assert existing_view.cancelled_reason == "передумал"
        assert self.mock_repo.save.called
    
    def test_on_booking_confirmed_booking_not_found(self):
        self.mock_repo.find_by_id.return_value = None
        
        event = BookingConfirmedEvent(
            booking_id="BK-999",
            user_email="student@bstu.by",
            auditorium_id="A407",
            start_time=datetime.now()
        )
        
        self.projection.handle(event)
        
        assert not self.mock_repo.save.called
    
    def test_on_booking_cancelled_booking_not_found(self):
        self.mock_repo.find_by_id.return_value = None
        
        event = BookingCancelledEvent(
            booking_id="BK-999",
            reason="передумал",
            user_email="student@bstu.by"
        )
        
        self.projection.handle(event)
        
        assert not self.mock_repo.save.called