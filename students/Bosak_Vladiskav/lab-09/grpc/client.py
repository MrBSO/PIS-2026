import grpc
import time
from datetime import datetime, timedelta
import booking_service_pb2
import booking_service_pb2_grpc

class BookingServiceClient:
    
    def __init__(self, host: str = 'localhost:50051'):
        self.channel = grpc.insecure_channel(host)
        self.stub = booking_service_pb2_grpc.BookingServiceStub(self.channel)
    
    def create_booking(self, user_email: str, auditorium_id: str, 
                       start_time: str, end_time: str, purpose: str = ""):
        request = booking_service_pb2.CreateBookingRequest(
            user_email=user_email,
            auditorium_id=auditorium_id,
            start_time=start_time,
            end_time=end_time,
            purpose=purpose
        )
        response = self.stub.CreateBooking(request)
        return response.booking_id, response.status
    
    def get_booking(self, booking_id: str):
        request = booking_service_pb2.GetBookingRequest(booking_id=booking_id)
        try:
            return self.stub.GetBooking(request)
        except grpc.RpcError as e:
            if e.code() == grpc.StatusCode.NOT_FOUND:
                return None
            raise
    
    def confirm_booking(self, booking_id: str):
        request = booking_service_pb2.ConfirmBookingRequest(booking_id=booking_id)
        response = self.stub.ConfirmBooking(request)
        return response.success, response.message
    
    def cancel_booking(self, booking_id: str, reason: str):
        request = booking_service_pb2.CancelBookingRequest(
            booking_id=booking_id,
            reason=reason
        )
        response = self.stub.CancelBooking(request)
        return response.success, response.message
    
    def get_available_slots(self, auditorium_id: str, target_date: str):
        request = booking_service_pb2.GetAvailableSlotsRequest(
            auditorium_id=auditorium_id,
            target_date=target_date
        )
        response = self.stub.GetAvailableSlots(request)
        return response.slots
    
    def stream_booking_status(self, booking_id: str):
        request = booking_service_pb2.StreamBookingStatusRequest(booking_id=booking_id)
        print(f"\nSubscribing to status updates for {booking_id}")
        print("-" * 50)
        
        try:
            for update in self.stub.StreamBookingStatus(request):
                print(f"[UPDATE] {update.new_status}: {update.message} (at {update.updated_at})")
        except grpc.RpcError as e:
            print(f"Stream error: {e}")
    
    def batch_create_bookings(self, bookings: list):
        def request_generator():
            for booking in bookings:
                yield booking_service_pb2.CreateBookingRequest(
                    user_email=booking["user_email"],
                    auditorium_id=booking["auditorium_id"],
                    start_time=booking["start_time"],
                    end_time=booking["end_time"],
                    purpose=booking.get("purpose", "")
                )
        
        response = self.stub.BatchCreateBookings(request_generator())
        return response

def main():
    client = BookingServiceClient()
    
    print("=" * 50)
    print("gRPC Client Demo - Booking Service")
    print("=" * 50)
    
    tomorrow = datetime.now() + timedelta(days=1)
    start_time = datetime(tomorrow.year, tomorrow.month, tomorrow.day, 10, 0).isoformat()
    end_time = datetime(tomorrow.year, tomorrow.month, tomorrow.day, 11, 30).isoformat()
    
    booking_id, status = client.create_booking(
        user_email="student@bstu.by",
        auditorium_id="A407",
        start_time=start_time,
        end_time=end_time,
        purpose="Лекция по ПИС"
    )
    
    print(f"\nBooking created: {booking_id}, status: {status}")
    
    booking = client.get_booking(booking_id)
    print(f"Booking details: id={booking.id}, status={booking.status}")
    
    slots = client.get_available_slots("A407", tomorrow.strftime("%Y-%m-%d"))
    print(f"\nAvailable slots for A407 on {tomorrow.strftime('%Y-%m-%d')}: {len(slots)} slots")
    
    success, message = client.confirm_booking(booking_id)
    print(f"\nConfirm booking: success={success}, message={message}")
    
    import threading
    stream_thread = threading.Thread(
        target=client.stream_booking_status,
        args=(booking_id,),
        daemon=True
    )
    stream_thread.start()
    
    time.sleep(2)
    
    success, message = client.cancel_booking(booking_id, "передумал")
    print(f"\nCancel booking: success={success}, message={message}")
    
    time.sleep(3)
    print("\nDemo completed!")

if __name__ == '__main__':
    main()