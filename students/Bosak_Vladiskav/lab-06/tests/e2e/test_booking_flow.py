import pytest
from fastapi.testclient import TestClient
from datetime import datetime, timedelta
from fastapi import FastAPI
from infrastructure.adapter.in.booking_controller import router

app = FastAPI()
app.include_router(router)
client = TestClient(app)

class TestBookingE2E:
    def test_full_booking_flow(self):
        start_time = (datetime.now() + timedelta(days=1, hours=10)).isoformat()
        end_time = (datetime.now() + timedelta(days=1, hours=11, minutes=30)).isoformat()
        
        create_response = client.post("/api/bookings", json={
            "user_email": "student@bstu.by",
            "auditorium_id": "A407",
            "start_time": start_time,
            "end_time": end_time,
            "purpose": "Лекция"
        })
        
        assert create_response.status_code == 200
        booking_id = create_response.json()["booking_id"]
        assert booking_id.startswith("BK-")
        
        get_response = client.get(f"/api/bookings/{booking_id}")
        assert get_response.status_code == 200
        assert get_response.json()["status"] == "pending"
        
        cancel_response = client.post(f"/api/bookings/{booking_id}/cancel", json={
            "reason": "передумал"
        })
        assert cancel_response.status_code == 200
        assert cancel_response.json()["status"] == "cancelled"
        
        get_after_response = client.get(f"/api/bookings/{booking_id}")
        assert get_after_response.json()["status"] == "cancelled"
    
    def test_get_nonexistent_booking(self):
        response = client.get("/api/bookings/non-existent-id")
        assert response.status_code == 404
        assert "not found" in response.text.lower()
    
    def test_create_booking_invalid_data(self):
        start_time = (datetime.now() - timedelta(days=1)).isoformat()
        end_time = (datetime.now() + timedelta(hours=1)).isoformat()
        
        response = client.post("/api/bookings", json={
            "user_email": "invalid",
            "auditorium_id": "A407",
            "start_time": start_time,
            "end_time": end_time
        })
        
        assert response.status_code == 400
    
    def test_get_available_slots(self):
        target_date = (datetime.now() + timedelta(days=1)).date().isoformat()
        response = client.get(f"/api/slots?auditorium_id=A407&target_date={target_date}")
        
        assert response.status_code == 200
        assert "slots" in response.json()
    
    def test_health_check(self):
        response = client.get("/health")
        assert response.status_code == 200