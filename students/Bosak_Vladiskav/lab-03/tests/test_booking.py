import pytest
from datetime import datetime, timedelta
from domain.models.booking import Booking
from domain.value_objects.time_interval import TimeInterval
from domain.value_objects.user_email import UserEmail
from domain.value_objects.booking_status import BookingStatus
from domain.exceptions.domain_exception import DomainException

class TestBooking:
    def create_booking(self):
        interval = TimeInterval(
            start_time=datetime.now() + timedelta(hours=2),
            end_time=datetime.now() + timedelta(hours=3, minutes=30)
        )
        email = UserEmail("student@bstu.by")
        return Booking("B001", email, "A407", interval)
    
    def test_confirm_within_time_limit(self):
        booking = self.create_booking()
        booking.confirm()
        assert booking.status == BookingStatus.CONFIRMED
    
    def test_confirm_expired_booking_raises_exception(self):
        booking = self.create_booking()
        booking._created_at = datetime.now() - timedelta(minutes=20)
        with pytest.raises(DomainException):
            booking.confirm()
    
    def test_cancel_confirmed_booking_less_than_hour_before(self):
        interval = TimeInterval(
            start_time=datetime.now() + timedelta(minutes=30),
            end_time=datetime.now() + timedelta(hours=1, minutes=30)
        )
        email = UserEmail("student@bstu.by")
        booking = Booking("B002", email, "A407", interval)
        booking.confirm()
        with pytest.raises(DomainException):
            booking.cancel("changed mind")
    
    def test_register_event_on_confirm(self):
        booking = self.create_booking()
        booking.confirm()
        events = booking.events
        assert len(events) == 1
        assert events[0].event_name() == "booking.confirmed"