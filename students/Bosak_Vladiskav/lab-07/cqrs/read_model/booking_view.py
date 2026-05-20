from dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass
class BookingView:
    id: str
    user_email: str
    auditorium_id: str
    auditorium_building: Optional[str]
    auditorium_floor: Optional[int]
    auditorium_capacity: Optional[int]
    start_time: datetime
    end_time: datetime
    status: str
    purpose: Optional[str]
    created_at: datetime
    confirmed_at: Optional[datetime]
    cancelled_at: Optional[datetime]
    cancelled_reason: Optional[str]
    can_be_cancelled: bool
    time_until_start_hours: float