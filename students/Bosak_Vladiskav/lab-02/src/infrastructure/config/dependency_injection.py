class DependencyContainer:
    def __init__(self):
        from infrastructure.adapter.out.in_memory_booking_repository import InMemoryBookingRepository
        from infrastructure.adapter.out.console_notification_service import ConsoleNotificationService
        from application.service.booking_service import BookingService
        
        self.booking_repository = InMemoryBookingRepository()
        self.notification_service = ConsoleNotificationService()
        
        self.booking_service = BookingService(
            booking_repository=self.booking_repository,
            slot_repository=None,
            notification_service=self.notification_service
        )