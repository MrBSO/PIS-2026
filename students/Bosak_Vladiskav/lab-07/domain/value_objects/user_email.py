from dataclasses import dataclass

@dataclass(frozen=True)
class UserEmail:
    email: str
    
    def __post_init__(self):
        if not self.email or '@' not in self.email or '.' not in self.email:
            raise ValueError(f"Некорректный email: {self.email}")