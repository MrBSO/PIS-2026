class BookingService:
    def __init__(self, booking_repository, slot_repository, notification_service):
        self.booking_repository = booking_repository
        self.slot_repository = slot_repository
        self.notification_service = notification_service
    
    def create_booking(self, command):
        # TODO: реализовать в Lab #4
        raise NotImplementedError
    
    def cancel_booking(self, booking_id: str, reason: str):
        # TODO: реализовать в Lab #4
        raise NotImplementedError