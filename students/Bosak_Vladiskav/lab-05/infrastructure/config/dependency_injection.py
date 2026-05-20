from infrastructure.config.database import get_db
from infrastructure.adapter.out.postgres_booking_repository import PostgresBookingRepository
from infrastructure.adapter.out.postgres_slot_repository import PostgresSlotRepository
from infrastructure.adapter.out.console_notification_service import ConsoleNotificationService
from application.command.handlers.create_booking_handler import CreateBookingHandler
from application.command.handlers.cancel_booking_handler import CancelBookingHandler
from application.query.handlers.get_booking_handler import GetBookingHandler
from application.query.handlers.get_available_slots_handler import GetAvailableSlotsHandler
from application.service.booking_service import BookingService

def get_booking_service():
    db = next(get_db())
    booking_repo = PostgresBookingRepository(db)
    slot_repo = PostgresSlotRepository(db)
    notification = ConsoleNotificationService()
    
    create_handler = CreateBookingHandler(booking_repo, slot_repo, notification)
    cancel_handler = CancelBookingHandler(booking_repo, notification)
    get_handler = GetBookingHandler(booking_repo)
    slots_handler = GetAvailableSlotsHandler(slot_repo)
    
    return BookingService(create_handler, cancel_handler, get_handler, slots_handler)