from dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass(frozen=True)
class CreateBookingCommand:
    user_email: str
    auditorium_id: str
    start_time: datetime
    end_time: datetime
    purpose: Optional[str] = None
    
    def __post_init__(self):
        if not self.user_email:
            raise ValueError("user_email не может быть пустым")
        if '@' not in self.user_email or '.' not in self.user_email:
            raise ValueError("Некорректный email")
        if not self.auditorium_id:
            raise ValueError("auditorium_id не может быть пустым")
        if self.start_time < datetime.now():
            raise ValueError("start_time не может быть в прошлом")
        if self.start_time >= self.end_time:
            raise ValueError("start_time должен быть раньше end_time")