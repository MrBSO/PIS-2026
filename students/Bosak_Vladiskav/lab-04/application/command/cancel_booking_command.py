from dataclasses import dataclass

@dataclass(frozen=True)
class CancelBookingCommand:
    booking_id: str
    reason: str
    
    def __post_init__(self):
        if not self.booking_id:
            raise ValueError("booking_id не может быть пустым")
        if not self.reason:
            raise ValueError("reason не может быть пустым")