import pytest
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from infrastructure.adapter.out.postgres_booking_repository import PostgresBookingRepository
from infrastructure.orm.models import Base

@pytest.fixture
def db_session():
    engine = create_engine("postgresql://booking_user:booking_pass@localhost:5432/booking_db")
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.rollback()
    session.close()
    Base.metadata.drop_all(bind=engine)

def test_save_and_find_booking(db_session):
    repo = PostgresBookingRepository(db_session)
    
    from domain.value_objects.user_email import UserEmail
    from domain.value_objects.time_interval import TimeInterval
    from domain.models.booking import Booking
    
    user_email = UserEmail("student@bstu.by")
    time_interval = TimeInterval(
        start_time=datetime.now() + timedelta(days=1, hours=10),
        end_time=datetime.now() + timedelta(days=1, hours=11, minutes=30)
    )
    booking = Booking("test-id", user_email, "A407", time_interval, "Тест")
    
    repo.save(booking)
    found = repo.find_by_id("test-id")
    
    assert found is not None
    assert found.id == "test-id"
    assert found._user_email.email == "student@bstu.by"