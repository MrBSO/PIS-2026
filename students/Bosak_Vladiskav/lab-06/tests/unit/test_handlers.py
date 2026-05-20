import pytest
from unittest.mock import Mock
from datetime import datetime, timedelta
from application.command.create_booking_command import CreateBookingCommand
from application.command.handlers.create_booking_handler import CreateBookingHandler
from application.command.cancel_booking_command import CancelBookingCommand
from application.command.handlers.cancel_booking_handler import CancelBookingHandler
from domain.exceptions.domain_exception import DomainException

class TestCreateBookingHandler:
    def setup_method(self):
        self.mock_booking_repo = Mock()
        self.mock_slot_repo = Mock()
        self.mock_notification = Mock()
        self.handler = CreateBookingHandler(
            self.mock_booking_repo,
            self.mock_slot_repo,
            self.mock_notification
        )
    
    def test_create_booking_success(self):
        start = datetime.now() + timedelta(days=1, hours=10)
        end = start + timedelta(hours=1, minutes=30)
        command = CreateBookingCommand(
            user_email="student@bstu.by",
            auditorium_id="A407",
            start_time=start,
            end_time=end,
            purpose="Лекция"
        )
        
        mock_slot = Mock()
        mock_slot.id = "SLOT-001"
        mock_slot.start_time = start
        mock_slot.end_time = end
        self.mock_slot_repo.find_free_slots_by_auditorium.return_value = [mock_slot]
        self.mock_slot_repo.lock_slot.return_value = True
        
        booking_id = self.handler.handle(command)
        
        assert booking_id.startswith("BK-")
        assert self.mock_booking_repo.save.called
        assert self.mock_slot_repo.lock_slot.called
        assert self.mock_notification.send_booking_confirmed.called
    
    def test_create_booking_slot_not_available(self):
        start = datetime.now() + timedelta(days=1, hours=10)
        end = start + timedelta(hours=1, minutes=30)
        command = CreateBookingCommand(
            user_email="student@bstu.by",
            auditorium_id="A407",
            start_time=start,
            end_time=end
        )
        
        self.mock_slot_repo.find_free_slots_by_auditorium.return_value = []
        
        with pytest.raises(DomainException) as exc:
            self.handler.handle(command)
        
        assert "Слот уже занят" in str(exc.value)
        assert not self.mock_booking_repo.save.called
    
    def test_create_booking_invalid_email(self):
        start = datetime.now() + timedelta(days=1, hours=10)
        end = start + timedelta(hours=1, minutes=30)
        
        with pytest.raises(ValueError):
            CreateBookingCommand(
                user_email="invalid",
                auditorium_id="A407",
                start_time=start,
                end_time=end
            )
    
    def test_create_booking_past_start_time(self):
        start = datetime.now() - timedelta(hours=1)
        end = start + timedelta(hours=1, minutes=30)
        
        with pytest.raises(ValueError):
            CreateBookingCommand(
                user_email="student@bstu.by",
                auditorium_id="A407",
                start_time=start,
                end_time=end
            )
    
    def test_create_booking_lock_failed(self):
        start = datetime.now() + timedelta(days=1, hours=10)
        end = start + timedelta(hours=1, minutes=30)
        command = CreateBookingCommand(
            user_email="student@bstu.by",
            auditorium_id="A407",
            start_time=start,
            end_time=end
        )
        
        mock_slot = Mock()
        mock_slot.id = "SLOT-001"
        mock_slot.start_time = start
        mock_slot.end_time = end
        self.mock_slot_repo.find_free_slots_by_auditorium.return_value = [mock_slot]
        self.mock_slot_repo.lock_slot.return_value = False
        
        with pytest.raises(DomainException) as exc:
            self.handler.handle(command)
        
        assert "заблокировать" in str(exc.value).lower() or "слот" in str(exc.value)


class TestCancelBookingHandler:
    def setup_method(self):
        self.mock_booking_repo = Mock()
        self.mock_notification = Mock()
        self.handler = CancelBookingHandler(self.mock_booking_repo, self.mock_notification)
    
    def test_cancel_booking_success(self):
        mock_booking = Mock()
        mock_booking.status.value = "confirmed"
        self.mock_booking_repo.find_by_id.return_value = mock_booking
        
        command = CancelBookingCommand(booking_id="BK-001", reason="передумал")
        result = self.handler.handle(command)
        
        assert result is True
        mock_booking.cancel.assert_called_once_with("передумал")
        assert self.mock_booking_repo.save.called
        assert self.mock_notification.send_booking_cancelled.called
    
    def test_cancel_booking_not_found(self):
        self.mock_booking_repo.find_by_id.return_value = None
        
        command = CancelBookingCommand(booking_id="BK-999", reason="передумал")
        
        with pytest.raises(DomainException) as exc:
            self.handler.handle(command)
        
        assert "не найдена" in str(exc.value)
    
    def test_cancel_booking_already_cancelled(self):
        mock_booking = Mock()
        mock_booking.status.value = "cancelled"
        self.mock_booking_repo.find_by_id.return_value = mock_booking
        
        command = CancelBookingCommand(booking_id="BK-001", reason="передумал")
        
        with pytest.raises(DomainException) as exc:
            self.handler.handle(command)
        
        assert "уже отменена" in str(exc.value)