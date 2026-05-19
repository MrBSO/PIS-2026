graph TD
    subgraph Infrastructure [Infrastructure Layer]
        API[BookingController]
        DB[(InMemoryBookingRepository)]
        SlotDB[(InMemorySlotRepository)]
        NotifyAdapter[EmailNotificationAdapter]
    end

    subgraph Application [Application Layer]
        InPorts[Inbound Ports]
        Service[BookingService]
        OutPorts[Outbound Ports]
    end

    subgraph Domain [Domain Layer]
        Booking[Booking Entity]
        Slot[TimeSlot Entity]
        Auditorium[Auditorium Entity]
    end

    API --> InPorts
    InPorts --> Service
    Service --> OutPorts
    Service --> Booking
    Service --> Slot
    DB --> OutPorts
    SlotDB --> OutPorts
    NotifyAdapter --> OutPorts