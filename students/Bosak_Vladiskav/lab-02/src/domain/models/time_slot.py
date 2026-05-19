class TimeSlot:
    """Доменная сущность: Временной слот"""
    def __init__(self, slot_id: str, auditorium_id: str, start_time: str, end_time: str):
        self.id = slot_id
        self.auditorium_id = auditorium_id
        self.start_time = start_time
        self.end_time = end_time
        self.status = "FREE"
    
    def lock(self, booking_id: str, ttl_minutes: int = 15):
        self.status = "LOCKED"
    
    def unlock(self):
        self.status = "FREE"
    
    def is_free(self) -> bool:
        return self.status == "FREE"