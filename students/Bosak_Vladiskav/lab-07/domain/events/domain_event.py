from abc import ABC, abstractmethod
from datetime import datetime

class DomainEvent(ABC):
    @abstractmethod
    def occurred_at(self) -> datetime:
        pass
    
    @abstractmethod
    def event_name(self) -> str:
        pass