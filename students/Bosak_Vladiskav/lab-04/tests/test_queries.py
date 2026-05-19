from unittest.mock import Mock
from datetime import datetime
from application.query.get_booking_query import GetBookingQuery
from application.query.handlers.get_booking_handler import GetBookingHandler

class TestGetBookingHandler:
    def setup_method(self):
        self.booking_repo = Mock()
        self.handler = GetBookingHandler(self.booking_repo)
    
    def test_get_booking_success(self):
        mock_booking = Mock()
        mock_booking.id = "BK-001"
        mock_booking._user_email.email = "student@bstu.by"
        mock_booking._auditorium_id = "A407"
        mock_booking._time_interval.start_time = datetime.now()
        mock_booking._time_interval.end_time = datetime.now()
        mock_booking.status.value = "confirmed"
        mock_booking._purpose = "Лекция"
        mock_booking._created_at = datetime.now()
        
        self.booking_repo.find_by_id.return_value = mock_booking
        
        query = GetBookingQuery(booking_id="BK-001")
        
        result = self.handler.handle(query)
        
        assert result["id"] == "BK-001"
        assert result["user_email"] == "student@bstu.by"
        assert result["auditorium_id"] == "A407"
        assert result["status"] == "confirmed"
    
    def test_get_booking_not_found(self):
        self.booking_repo.find_by_id.return_value = None
        
        query = GetBookingQuery(booking_id="BK-999")
        
        result = self.handler.handle(query)
        
        assert result is None