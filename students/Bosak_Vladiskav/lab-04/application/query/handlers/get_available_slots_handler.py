class GetAvailableSlotsHandler:
    def __init__(self, slot_repository):
        self._slot_repo = slot_repository
    
    def handle(self, query) -> list:
        slots = self._slot_repo.find_free_slots_by_auditorium(
            query.auditorium_id, query.target_date
        )
        
        return [
            {
                "id": slot.id,
                "start_time": slot.start_time.isoformat(),
                "end_time": slot.end_time.isoformat()
            }
            for slot in slots
        ]