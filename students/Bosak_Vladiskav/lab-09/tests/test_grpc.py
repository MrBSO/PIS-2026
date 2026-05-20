import pytest
import grpc
from datetime import datetime, timedelta
import booking_service_pb2
import booking_service_pb2_grpc
from server import BookingServicer, bookings_db

@pytest.fixture
def stub():
    server = grpc.server(grpc.ThreadPoolExecutor(max_workers=1))
    booking_service_pb2_grpc.add_BookingServiceServicer_to_server(
        BookingServicer(), server
    )
    port = server.add_insecure_port('[::]:0')
    server.start()
    
    channel = grpc.insecure_channel(f'localhost:{port}')
    stub = booking_service_pb2_grpc.BookingServiceStub(channel)
    
    yield stub
    
    server.stop(None)

def test_create_booking(stub):
    tomorrow = datetime.now() + timedelta(days=1)
    request = booking_service_pb2.CreateBookingRequest(
        user_email="test@test.com",
        auditorium_id="A101",
        start_time=tomorrow.isoformat(),
        end_time=(tomorrow + timedelta(hours=1, minutes=30)).isoformat()
    )
    response = stub.CreateBooking(request)
    assert response.booking_id.startswith("BK-")
    assert response.status == "pending"

def test_get_booking(stub):
    tomorrow = datetime.now() + timedelta(days=1)
    create_request = booking_service_pb2.CreateBookingRequest(
        user_email="test@test.com",
        auditorium_id="A101",
        start_time=tomorrow.isoformat(),
        end_time=(tomorrow + timedelta(hours=1, minutes=30)).isoformat()
    )
    create_response = stub.CreateBooking(create_request)
    
    get_request = booking_service_pb2.GetBookingRequest(booking_id=create_response.booking_id)
    get_response = stub.GetBooking(get_request)
    
    assert get_response.id == create_response.booking_id
    assert get_response.status == "pending"

def test_confirm_booking(stub):
    tomorrow = datetime.now() + timedelta(days=1)
    create_request = booking_service_pb2.CreateBookingRequest(
        user_email="test@test.com",
        auditorium_id="A101",
        start_time=tomorrow.isoformat(),
        end_time=(tomorrow + timedelta(hours=1, minutes=30)).isoformat()
    )
    create_response = stub.CreateBooking(create_request)
    
    confirm_request = booking_service_pb2.ConfirmBookingRequest(booking_id=create_response.booking_id)
    confirm_response = stub.ConfirmBooking(confirm_request)
    
    assert confirm_response.success == True

def test_cancel_booking(stub):
    tomorrow = datetime.now() + timedelta(days=2)
    create_request = booking_service_pb2.CreateBookingRequest(
        user_email="test@test.com",
        auditorium_id="A101",
        start_time=tomorrow.isoformat(),
        end_time=(tomorrow + timedelta(hours=1, minutes=30)).isoformat()
    )
    create_response = stub.CreateBooking(create_request)
    
    confirm_request = booking_service_pb2.ConfirmBookingRequest(booking_id=create_response.booking_id)
    stub.ConfirmBooking(confirm_request)
    
    cancel_request = booking_service_pb2.CancelBookingRequest(
        booking_id=create_response.booking_id,
        reason="testing"
    )
    cancel_response = stub.CancelBooking(cancel_request)
    
    assert cancel_response.success == True