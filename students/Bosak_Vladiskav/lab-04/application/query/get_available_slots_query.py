from dataclasses import dataclass
from datetime import date

@dataclass(frozen=True)
class GetAvailableSlotsQuery:
    auditorium_id: str
    target_date: date
    
    def __post_init__(self):
        if not self.auditorium_id:
            raise ValueError("auditorium_id не может быть пустым")