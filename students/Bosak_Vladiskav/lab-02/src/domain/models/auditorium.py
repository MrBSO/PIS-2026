class Auditorium:
    """Доменная сущность: Аудитория"""
    def __init__(self, auditorium_id: str, building: str, floor: int, capacity: int, has_projector: bool = False):
        self.id = auditorium_id
        self.building = building
        self.floor = floor
        self.capacity = capacity
        self.has_projector = has_projector