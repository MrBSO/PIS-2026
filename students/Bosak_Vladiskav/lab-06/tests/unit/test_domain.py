import pytest
from datetime import datetime, timedelta
from domain.models.booking import Booking
from domain.value_objects.user_email import UserEmail
from domain.value_objects.time_interval import TimeInterval
from domain.value_objects.booking_status import BookingStatus
from domain.exceptions.domain_exception import DomainException

class TestBooking:
    def create_booking(self):
        email = UserEmail("student@bstu.by")
        interval = TimeInterval(
            start_time=datetime.now() + timedelta(days=1, hours=10),
            end_time=datetime.now() + timedelta(days=1, hours=11, minutes=30)
        )
        return Booking("BK-001", email, "A407", interval)
    
    def test_confirm_within_time_limit(self):
        booking = self.create_booking()
        booking.confirm()
        assert booking.status == BookingStatus.CONFIRMED
    
    def test_confirm_expired_booking_raises_exception(self):
        booking = self.create_booking()
        booking._created_at = datetime.now() - timedelta(minutes=20)
        with pytest.raises(DomainException) as exc:
            booking.confirm()
        assert "истекло" in str(exc.value)
        assert booking.status == BookingStatus.EXPIRED
    
    def test_cancel_confirmed_booking_more_than_hour_before(self):
        booking = self.create_booking()
        booking.confirm()
        booking.cancel("передумал")
        assert booking.status == BookingStatus.CANCELLED
    
    def test_cancel_confirmed_booking_less_than_hour_before_raises(self):
        interval = TimeInterval(
            start_time=datetime.now() + timedelta(minutes=30),
            end_time=datetime.now() + timedelta(hours=1, minutes=30)
        )
        email = UserEmail("student@bstu.by")
        booking = Booking("BK-002", email, "A407", interval)
        booking.confirm()
        with pytest.raises(DomainException) as exc:
            booking.cancel("передумал")
        assert "за час до начала" in str(exc.value)
    
    def test_cancel_already_cancelled_booking_raises(self):
        booking = self.create_booking()
        booking.cancel("передумал")
        with pytest.raises(DomainException) as exc:
            booking.cancel("ещё раз")
        assert "уже отменена" in str(exc.value)
    
    def test_register_event_on_confirm(self):
        booking = self.create_booking()
        booking.confirm()
        events = booking.events
        assert len(events) == 1
        assert events[0].event_name() == "booking.confirmed"


class TestTimeInterval:
    def test_valid_interval(self):
        start = datetime.now() + timedelta(days=1, hours=10)
        end = start + timedelta(hours=1, minutes=30)
        interval = TimeInterval(start, end)
        assert interval.start_time == start
        assert interval.end_time == end
    
    def test_start_time_in_past_raises(self):
        start = datetime.now() - timedelta(hours=1)
        end = start + timedelta(hours=1)
        with pytest.raises(ValueError) as exc:
            TimeInterval(start, end)
        assert "Нельзя бронировать время в прошлом" in str(exc.value)
    
    def test_duration_too_short_raises(self):
        start = datetime.now() + timedelta(days=1)
        end = start + timedelta(minutes=10)
        with pytest.raises(ValueError) as exc:
            TimeInterval(start, end)
        assert "Минимальная длительность" in str(exc.value)
    
    def test_overlaps_with(self):
        start1 = datetime.now() + timedelta(days=1, hours=10)
        end1 = start1 + timedelta(hours=2)
        start2 = start1 + timedelta(hours=1)
        end2 = start2 + timedelta(hours=2)
        interval1 = TimeInterval(start1, end1)
        interval2 = TimeInterval(start2, end2)
        assert interval1.overlaps_with(interval2) is True


class TestUserEmail:
    def test_valid_email(self):
        email = UserEmail("student@bstu.by")
        assert email.email == "student@bstu.by"
    
    def test_invalid_email_no_at_raises(self):
        with pytest.raises(ValueError) as exc:
            UserEmail("student.bstu.by")
        assert "Некорректный email" in str(exc.value)
    
    def test_empty_email_raises(self):
        with pytest.raises(ValueError) as exc:
            UserEmail("")
        assert "Некорректный email" in str(exc.value)