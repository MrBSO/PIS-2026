from domain.exceptions.domain_exception import DomainException

class CancelBookingHandler:
    def __init__(self, booking_repository, notification_service):
        self._booking_repo = booking_repository
        self._notification = notification_service
    
    def handle(self, command) -> bool:
        booking = self._booking_repo.find_by_id(command.booking_id)
        
        if not booking:
            raise DomainException(f"Бронь {command.booking_id} не найдена", code="BOOKING_NOT_FOUND")
        
        booking.cancel(command.reason)
        self._booking_repo.save(booking)
        
        self._notification.send_booking_cancelled(
            booking._user_email.email, command.booking_id, command.reason
        )
        
        return True