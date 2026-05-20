from dataclasses import dataclass
from datetime import datetime

@dataclass(frozen=True)
class TimeInterval:
    start_time: datetime
    end_time: datetime
    
    def __post_init__(self):
        if self.start_time >= self.end_time:
            raise ValueError("start_time должен быть раньше end_time")
        if self.start_time < datetime.now():
            raise ValueError("Нельзя бронировать время в прошлом")
        duration = (self.end_time - self.start_time).total_seconds() / 60
        if duration < 15:
            raise ValueError("Минимальная длительность бронирования — 15 минут")
        if duration > 240:
            raise ValueError("Максимальная длительность бронирования — 4 часа")
    
    def overlaps_with(self, other: 'TimeInterval') -> bool:
        return not (self.end_time <= other.start_time or self.start_time >= other.end_time)