class BookingService:
    def __init__(self, create_handler, cancel_handler, get_handler, slots_handler):
        self._create_handler = create_handler
        self._cancel_handler = cancel_handler
        self._get_handler = get_handler
        self._slots_handler = slots_handler
    
    def create_booking(self, command):
        return self._create_handler.handle(command)
    
    def cancel_booking(self, command):
        return self._cancel_handler.handle(command)
    
    def get_booking(self, query):
        return self._get_handler.handle(query)
    
    def get_available_slots(self, query):
        return self._slots_handler.handle(query)