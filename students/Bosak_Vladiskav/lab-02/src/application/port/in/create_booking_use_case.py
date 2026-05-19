from abc import ABC, abstractmethod

class CreateBookingCommand:
    def __init__(self, user_email: str, auditorium_id: str, start_time: str, end_time: str):
        self.user_email = user_email
        self.auditorium_id = auditorium_id
        self.start_time = start_time
        self.end_time = end_time

class CreateBookingUseCase(ABC):
    @abstractmethod
    def create_booking(self, command: CreateBookingCommand) -> str:
        pass