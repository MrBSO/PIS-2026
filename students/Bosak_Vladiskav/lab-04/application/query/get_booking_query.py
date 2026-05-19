from dataclasses import dataclass

@dataclass(frozen=True)
class GetBookingQuery:
    booking_id: str
    
    def __post_init__(self):
        if not self.booking_id:
            raise ValueError("booking_id не может быть пустым")