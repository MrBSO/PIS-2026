import grpc
from concurrent import futures
import uuid
from datetime import datetime, timedelta
import time
import threading

import booking_service_pb2
import booking_service_pb2_grpc

bookings_db = {}
status_update_queues = {}

def generate_slots(auditorium_id: str, target_date: str):
    date_obj = datetime.strptime(target_date, "%Y-%m-%d")
    slots = []
    for hour in range(9, 18):
        start_time = datetime(date_obj.year, date_obj.month, date_obj.day, hour, 0)
        end_time = datetime(date_obj.year, date_obj.month, date_obj.day, hour + 1, 30)
        slot_id = f"SLOT-{auditorium_id}-{start_time.isoformat()}"
        slots.append({
            "id": slot_id,
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "status": "free"
        })
    return slots

def publish_status_update(booking_id: str, old_status: str, new_status: str):
    update = booking_service_pb2.BookingStatusUpdate(
        booking_id=booking_id,
        old_status=old_status,
        new_status=new_status,
        updated_at=datetime.now().isoformat(),
        message=f"Status changed from {old_status} to {new_status}"
    )
    
    for queue in status_update_queues.get(booking_id, []):
        queue.append(update)

class BookingServicer(booking_service_pb2_grpc.BookingServiceServicer):
    
    def CreateBooking(self, request, context):
        booking_id = f"BK-{uuid.uuid4().hex[:8].upper()}"
        
        bookings_db[booking_id] = {
            "id": booking_id,
            "user_email": request.user_email,
            "auditorium_id": request.auditorium_id,
            "start_time": request.start_time,
            "end_time": request.end_time,
            "purpose": request.purpose,
            "status": "pending",
            "created_at": datetime.now().isoformat(),
            "confirmed_at": None,
            "cancelled_at": None
        }
        
        publish_status_update(booking_id, "", "pending")
        
        return booking_service_pb2.CreateBookingResponse(
            booking_id=booking_id,
            status="pending",
            message="Booking created successfully"
        )
    
    def GetBooking(self, request, context):
        booking = bookings_db.get(request.booking_id)
        
        if not booking:
            context.set_code(grpc.StatusCode.NOT_FOUND)
            context.set_details("Booking not found")
            return booking_service_pb2.Booking()
        
        return booking_service_pb2.Booking(
            id=booking["id"],
            user_email=booking["user_email"],
            auditorium_id=booking["auditorium_id"],
            start_time=booking["start_time"],
            end_time=booking["end_time"],
            status=booking["status"],
            purpose=booking.get("purpose", ""),
            created_at=booking["created_at"],
            confirmed_at=booking.get("confirmed_at", ""),
            cancelled_at=booking.get("cancelled_at", "")
        )
    
    def ConfirmBooking(self, request, context):
        booking = bookings_db.get(request.booking_id)
        
        if not booking:
            return booking_service_pb2.ConfirmBookingResponse(
                success=False,
                message="Booking not found"
            )
        
        if booking["status"] != "pending":
            return booking_service_pb2.ConfirmBookingResponse(
                success=False,
                message=f"Cannot confirm booking with status {booking['status']}"
            )
        
        created_at = datetime.fromisoformat(booking["created_at"])
        elapsed = (datetime.now() - created_at).total_seconds() / 60
        
        if elapsed > 15:
            booking["status"] = "expired"
            publish_status_update(request.booking_id, "pending", "expired")
            return booking_service_pb2.ConfirmBookingResponse(
                success=False,
                message="Confirmation time expired (15 minutes)"
            )
        
        old_status = booking["status"]
        booking["status"] = "confirmed"
        booking["confirmed_at"] = datetime.now().isoformat()
        publish_status_update(request.booking_id, old_status, "confirmed")
        
        return booking_service_pb2.ConfirmBookingResponse(
            success=True,
            message="Booking confirmed"
        )
    
    def CancelBooking(self, request, context):
        booking = bookings_db.get(request.booking_id)
        
        if not booking:
            return booking_service_pb2.CancelBookingResponse(
                success=False,
                message="Booking not found"
            )
        
        if booking["status"] == "cancelled":
            return booking_service_pb2.CancelBookingResponse(
                success=False,
                message="Booking already cancelled"
            )
        
        if booking["status"] == "confirmed":
            start_time = datetime.fromisoformat(booking["start_time"])
            time_until_start = (start_time - datetime.now()).total_seconds() / 3600
            
            if time_until_start < 1:
                return booking_service_pb2.CancelBookingResponse(
                    success=False,
                    message="Cannot cancel booking less than 1 hour before start"
                )
        
        old_status = booking["status"]
        booking["status"] = "cancelled"
        booking["cancelled_at"] = datetime.now().isoformat()
        publish_status_update(request.booking_id, old_status, "cancelled")
        
        return booking_service_pb2.CancelBookingResponse(
            success=True,
            message=f"Cancelled: {request.reason}"
        )
    
    def GetAvailableSlots(self, request, context):
        slots = generate_slots(request.auditorium_id, request.target_date)
        
        response_slots = []
        for slot in slots:
            response_slots.append(booking_service_pb2.Slot(
                id=slot["id"],
                start_time=slot["start_time"],
                end_time=slot["end_time"],
                status=slot["status"]
            ))
        
        return booking_service_pb2.GetAvailableSlotsResponse(slots=response_slots)
    
    def StreamBookingStatus(self, request, context):
        booking_id = request.booking_id
        
        if booking_id not in status_update_queues:
            status_update_queues[booking_id] = []
        
        queue = status_update_queues[booking_id]
        
        booking = bookings_db.get(booking_id)
        if booking:
            yield booking_service_pb2.BookingStatusUpdate(
                booking_id=booking_id,
                new_status=booking["status"],
                updated_at=datetime.now().isoformat(),
                message=f"Current status: {booking['status']}"
            )
        
        while context.is_active():
            if queue:
                yield queue.pop(0)
            time.sleep(0.5)
    
    def BatchCreateBookings(self, request_iterator, context):
        total = 0
        succeeded = 0
        failed = 0
        booking_ids = []
        errors = []
        
        for request in request_iterator:
            total += 1
            try:
                booking_id = f"BK-{uuid.uuid4().hex[:8].upper()}"
                bookings_db[booking_id] = {
                    "id": booking_id,
                    "user_email": request.user_email,
                    "auditorium_id": request.auditorium_id,
                    "start_time": request.start_time,
                    "end_time": request.end_time,
                    "purpose": request.purpose,
                    "status": "pending",
                    "created_at": datetime.now().isoformat(),
                    "confirmed_at": None,
                    "cancelled_at": None
                }
                succeeded += 1
                booking_ids.append(booking_id)
            except Exception as e:
                failed += 1
                errors.append(str(e))
        
        return booking_service_pb2.BatchCreateBookingsResponse(
            total=total,
            succeeded=succeeded,
            failed=failed,
            booking_ids=booking_ids,
            errors=errors
        )

def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    booking_service_pb2_grpc.add_BookingServiceServicer_to_server(
        BookingServicer(), server
    )
    server.add_insecure_port('[::]:50051')
    print("gRPC server starting on port 50051...")
    server.start()
    server.wait_for_termination()

if __name__ == '__main__':
    serve()