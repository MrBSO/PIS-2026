import pytest
from unittest.mock import Mock
from application.command.cancel_booking_command import CancelBookingCommand
from application.command.handlers.cancel_booking_handler import CancelBookingHandler
from domain.exceptions.domain_exception import DomainException

class TestCancelBookingHandler:
    def setup_method(self):
        self.booking_repo = Mock()
        self.notification = Mock()
        self.handler = CancelBookingHandler(self.booking_repo, self.notification)
    
    def test_cancel_booking_success(self):
        booking = Mock()
        booking.status.value = "confirmed"
        self.booking_repo.find_by_id.return_value = booking
        
        command = CancelBookingCommand(booking_id="BK-001", reason="передумал")
        
        result = self.handler.handle(command)
        
        assert result is True
        booking.cancel.assert_called_once_with("передумал")
        self.booking_repo.save.assert_called_once()
        self.notification.send_booking_cancelled.assert_called_once()
    
    def test_cancel_booking_not_found(self):
        self.booking_repo.find_by_id.return_value = None
        
        command = CancelBookingCommand(booking_id="BK-999", reason="передумал")
        
        with pytest.raises(DomainException) as exc:
            self.handler.handle(command)
        
        assert "не найдена" in str(exc.value)