import uuid
from datetime import datetime
from domain.value_objects.user_email import UserEmail
from domain.value_objects.time_interval import TimeInterval
from domain.models.booking import Booking
from domain.exceptions.domain_exception import DomainException

class CreateBookingHandler:
    def __init__(self, booking_repository, slot_repository, notification_service):
        self._booking_repo = booking_repository
        self._slot_repo = slot_repository
        self._notification = notification_service
    
    def handle(self, command) -> str:
        # 1. Проверяем доступность слота
        free_slots = self._slot_repo.find_free_slots_by_auditorium(
            command.auditorium_id, command.start_time.date()
        )
        
        target_slot = None
        for slot in free_slots:
            if slot.start_time == command.start_time and slot.end_time == command.end_time:
                target_slot = slot
                break
        
        if not target_slot:
            raise DomainException("Слот уже занят", code="SLOT_NOT_AVAILABLE")
        
        # 2. Создаём бронь
        booking_id = f"BK-{uuid.uuid4().hex[:8].upper()}"
        user_email = UserEmail(command.user_email)
        time_interval = TimeInterval(command.start_time, command.end_time)
        
        booking = Booking(
            booking_id=booking_id,
            user_email=user_email,
            auditorium_id=command.auditorium_id,
            time_interval=time_interval,
            purpose=command.purpose
        )
        
        # 3. Блокируем слот и сохраняем
        self._slot_repo.lock_slot(target_slot.id, booking_id, ttl_minutes=15)
        self._booking_repo.save(booking)
        
        # 4. Отправляем уведомление
        self._notification.send_booking_confirmed(
            command.user_email, booking_id, command.start_time
        )
        
        return booking_id