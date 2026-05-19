import pytest
from unittest.mock import Mock
from datetime import datetime, timedelta
from application.command.create_booking_command import CreateBookingCommand
from application.command.handlers.create_booking_handler import CreateBookingHandler
from domain.exceptions.domain_exception import DomainException

class TestCreateBookingHandler:
    def setup_method(self):
        self.booking_repo = Mock()
        self.slot_repo = Mock()
        self.notification = Mock()
        self.handler = CreateBookingHandler(
            self.booking_repo, self.slot_repo, self.notification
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
        self.slot_repo.find_free_slots_by_auditorium.return_value = [mock_slot]
        
        booking_id = self.handler.handle(command)
        
        assert booking_id.startswith("BK-")
        self.booking_repo.save.assert_called_once()
        self.slot_repo.lock_slot.assert_called_once()
        self.notification.send_booking_confirmed.assert_called_once()
    
    def test_create_booking_slot_not_available(self):
        start = datetime.now() + timedelta(days=1, hours=10)
        end = start + timedelta(hours=1, minutes=30)
        command = CreateBookingCommand(
            user_email="student@bstu.by",
            auditorium_id="A407",
            start_time=start,
            end_time=end
        )
        
        self.slot_repo.find_free_slots_by_auditorium.return_value = []
        
        with pytest.raises(DomainException) as exc:
            self.handler.handle(command)
        
        assert "Слот уже занят" in str(exc.value)
    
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