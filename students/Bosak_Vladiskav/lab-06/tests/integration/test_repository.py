import pytest
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from infrastructure.adapter.out.postgres_booking_repository import PostgresBookingRepository
from infrastructure.adapter.out.postgres_slot_repository import PostgresSlotRepository
from infrastructure.orm.models import Base, SlotModel
from domain.value_objects.user_email import UserEmail
from domain.value_objects.time_interval import TimeInterval
from domain.models.booking import Booking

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

class TestPostgresBookingRepository:
    def test_save_and_find_by_id(self, db_session):
        repo = PostgresBookingRepository(db_session)
        
        email = UserEmail("student@bstu.by")
        interval = TimeInterval(
            start_time=datetime.now() + timedelta(days=1, hours=10),
            end_time=datetime.now() + timedelta(days=1, hours=11, minutes=30)
        )
        booking = Booking("test-id-001", email, "A407", interval, "Тест")
        
        repo.save(booking)
        found = repo.find_by_id("test-id-001")
        
        assert found is not None
        assert found.id == "test-id-001"
        assert found._user_email.email == "student@bstu.by"
    
    def test_find_by_id_not_found(self, db_session):
        repo = PostgresBookingRepository(db_session)
        found = repo.find_by_id("non-existent-id")
        assert found is None
    
    def test_find_by_user_email(self, db_session):
        repo = PostgresBookingRepository(db_session)
        
        email = UserEmail("test@bstu.by")
        interval = TimeInterval(
            start_time=datetime.now() + timedelta(days=1, hours=10),
            end_time=datetime.now() + timedelta(days=1, hours=11, minutes=30)
        )
        booking = Booking("test-id-002", email, "A407", interval)
        repo.save(booking)
        
        found_list = repo.find_by_user_email("test@bstu.by")
        
        assert len(found_list) >= 1
        assert found_list[0]._user_email.email == "test@bstu.by"


class TestPostgresSlotRepository:
    def test_find_free_slots_by_auditorium(self, db_session):
        repo = PostgresSlotRepository(db_session)
        
        slot = SlotModel(
            id="slot-001",
            auditorium_id="A407",
            start_time=datetime.now() + timedelta(days=1, hours=10),
            end_time=datetime.now() + timedelta(days=1, hours=11, minutes=30),
            status="free"
        )
        db_session.add(slot)
        db_session.commit()
        
        target_date = (datetime.now() + timedelta(days=1)).date()
        slots = repo.find_free_slots_by_auditorium("A407", target_date)
        
        assert len(slots) >= 1
    
    def test_lock_slot(self, db_session):
        repo = PostgresSlotRepository(db_session)
        
        slot = SlotModel(
            id="slot-002",
            auditorium_id="A407",
            start_time=datetime.now() + timedelta(days=1, hours=10),
            end_time=datetime.now() + timedelta(days=1, hours=11, minutes=30),
            status="free"
        )
        db_session.add(slot)
        db_session.commit()
        
        result = repo.lock_slot("slot-002", "booking-001", 15)
        
        assert result is True
        
        locked_slot = db_session.query(SlotModel).filter_by(id="slot-002").first()
        assert locked_slot.status == "locked"
        assert locked_slot.locked_by == "booking-001"
    
    def test_unlock_slot(self, db_session):
        repo = PostgresSlotRepository(db_session)
        
        slot = SlotModel(
            id="slot-003",
            auditorium_id="A407",
            start_time=datetime.now() + timedelta(days=1, hours=10),
            end_time=datetime.now() + timedelta(days=1, hours=11, minutes=30),
            status="locked",
            locked_by="booking-001",
            locked_until=datetime.now() + timedelta(minutes=15)
        )
        db_session.add(slot)
        db_session.commit()
        
        repo.unlock_slot("slot-003")
        
        unlocked_slot = db_session.query(SlotModel).filter_by(id="slot-003").first()
        assert unlocked_slot.status == "free"
        assert unlocked_slot.locked_by is None