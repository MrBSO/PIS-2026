from abc import ABC, abstractmethod

class CancelBookingUseCase(ABC):
    @abstractmethod
    def cancel_booking(self, booking_id: str, reason: str) -> bool:
        pass