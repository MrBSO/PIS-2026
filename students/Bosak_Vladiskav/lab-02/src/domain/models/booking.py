class Booking:
    """Доменная сущность: Бронирование аудитории"""
    def __init__(self, booking_id: str, user_email: str, auditorium_id: str, start_time: str, end_time: str):
        self.id = booking_id
        self.user_email = user_email
        self.auditorium_id = auditorium_id
        self.start_time = start_time
        self.end_time = end_time
        self.status = "PENDING"
    
    def confirm(self):
        self.status = "CONFIRMED"
    
    def cancel(self, reason: str):
        self.status = "CANCELLED"