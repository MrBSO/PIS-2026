class GetBookingHandler:
    def __init__(self, booking_repository):
        self._booking_repo = booking_repository
    
    def handle(self, query) -> dict:
        booking = self._booking_repo.find_by_id(query.booking_id)
        
        if not booking:
            return None
        
        return {
            "id": booking.id,
            "user_email": booking._user_email.email,
            "auditorium_id": booking._auditorium_id,
            "start_time": booking._time_interval.start_time.isoformat(),
            "end_time": booking._time_interval.end_time.isoformat(),
            "status": booking.status.value,
            "purpose": booking._purpose,
            "created_at": booking._created_at.isoformat()
        }