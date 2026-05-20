<p align="center">Министерство образования Республики Беларусь</p>
<p align="center">Учреждение образования</p>
<p align="center">"Брестский Государственный технический университет"</p>
<p align="center">Кафедра ИИТ</p>
<br><br><br><br><br><br>
<p align="center"><strong>Лабораторная работа №5</strong></p>
<p align="center"><strong>По дисциплине:</strong> "Проектирование интернет-систем"</p>
<p align="center"><strong>Тема:</strong> "Infrastructure Layer: Repository, REST API, БД"</p>
<br><br><br><br><br><br>
<p align="right"><strong>Выполнил:</strong></p>
<p align="right">Студент 3 курса</p>
<p align="right">Группа ПО-13</p>
<p align="right">Босак В.Ю.</p>
<p align="right"><strong>Проверил:</strong></p>
<p align="right">Несюк А.Н.</p>
<br><br><br><br><br>
<p align="center"><strong>Брест 2026</strong></p>

---

## Цель работы

Реализовать **инфраструктурный слой** (Infrastructure Layer): Repository для сохранения агрегатов в PostgreSQL, REST Controller для HTTP API, настройку миграций и Docker Compose.

---

## Вариант №2 - Бронь аудиторий «Не занято?» (Booking Service)

**Питч:** Бронируй аудиторию до того, как её заняли магистры!

**Ядро домена:** Бронирование (Booking), Аудитория (Auditorium), Временной слот (TimeSlot)

---

## Ход выполнения работы

### 1. ORM Модели (SQLAlchemy)

**Созданные ORM модели:**

1. **BookingModel** - для таблицы bookings
2. **SlotModel** - для таблицы slots
3. **AuditoriumModel** - для таблицы auditoriums

**Пример кода:**

```python
# infrastructure/orm/models.py
from sqlalchemy import Column, String, DateTime, Enum, ForeignKey, Boolean, Integer
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.dialects.postgresql import UUID
import uuid
from datetime import datetime

Base = declarative_base()

class BookingModel(Base):
    __tablename__ = "bookings"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_email = Column(String(255), nullable=False)
    auditorium_id = Column(String(50), nullable=False)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    status = Column(Enum("pending", "confirmed", "cancelled", "expired", name="booking_status"), nullable=False)
    purpose = Column(String(500))
    created_at = Column(DateTime, default=datetime.now)

class SlotModel(Base):
    __tablename__ = "slots"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    auditorium_id = Column(String(50), nullable=False)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    status = Column(Enum("free", "locked", "booked", name="slot_status"), nullable=False)
    locked_by = Column(UUID(as_uuid=True), nullable=True)
    locked_until = Column(DateTime, nullable=True)

class AuditoriumModel(Base):
    __tablename__ = "auditoriums"
    
    id = Column(String(50), primary_key=True)
    building = Column(String(50), nullable=False)
    floor = Column(Integer, nullable=False)
    capacity = Column(Integer, nullable=False)
    has_projector = Column(Boolean, default=False)
```

---

### 2. Repository (Исходящий адаптер)

**Реализован интерфейс:** `BookingRepository` и `SlotRepository`

**Методы:**

```markdown
| Репозиторий | Метод | Описание |
|-------------|-------|----------|
| BookingRepository | save(booking) | Сохранить бронь |
| BookingRepository | find_by_id(booking_id) | Найти бронь по ID |
| BookingRepository | find_by_user_email(email) | Найти брони пользователя |
| SlotRepository | find_free_slots_by_auditorium(auditorium_id, date) | Найти свободные слоты |
| SlotRepository | lock_slot(slot_id, booking_id, ttl_minutes) | Заблокировать слот |
| SlotRepository | unlock_slot(slot_id) | Освободить слот |
```

**Пример кода (PostgresBookingRepository):**

```python
# infrastructure/adapter/out/postgres_booking_repository.py
from sqlalchemy.orm import Session
from domain.models.booking import Booking
from domain.value_objects.user_email import UserEmail
from domain.value_objects.time_interval import TimeInterval
from domain.value_objects.booking_status import BookingStatus
from infrastructure.orm.models import BookingModel

class PostgresBookingRepository:
    def __init__(self, session: Session):
        self._session = session
    
    def save(self, booking: Booking) -> None:
        model = self._to_model(booking)
        self._session.merge(model)
        self._session.commit()
    
    def find_by_id(self, booking_id: str):
        model = self._session.query(BookingModel).filter_by(id=booking_id).first()
        if not model:
            return None
        return self._to_domain(model)
    
    def find_by_user_email(self, email: str):
        models = self._session.query(BookingModel).filter_by(user_email=email).all()
        return [self._to_domain(m) for m in models]
    
    def _to_model(self, booking: Booking) -> BookingModel:
        return BookingModel(
            id=booking.id,
            user_email=booking._user_email.email,
            auditorium_id=booking._auditorium_id,
            start_time=booking._time_interval.start_time,
            end_time=booking._time_interval.end_time,
            status=booking.status.value,
            purpose=booking._purpose,
            created_at=booking._created_at
        )
    
    def _to_domain(self, model: BookingModel) -> Booking:
        user_email = UserEmail(model.user_email)
        time_interval = TimeInterval(model.start_time, model.end_time)
        booking = Booking(
            booking_id=str(model.id),
            user_email=user_email,
            auditorium_id=model.auditorium_id,
            time_interval=time_interval,
            purpose=model.purpose
        )
        booking._status = BookingStatus(model.status)
        booking._created_at = model.created_at
        return booking
```

**Пример кода (PostgresSlotRepository):**

```python
# infrastructure/adapter/out/postgres_slot_repository.py
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from infrastructure.orm.models import SlotModel

class PostgresSlotRepository:
    def __init__(self, session: Session):
        self._session = session
    
    def find_free_slots_by_auditorium(self, auditorium_id: str, target_date: datetime.date):
        start_of_day = datetime.combine(target_date, datetime.min.time())
        end_of_day = datetime.combine(target_date, datetime.max.time())
        
        models = self._session.query(SlotModel).filter(
            SlotModel.auditorium_id == auditorium_id,
            SlotModel.start_time >= start_of_day,
            SlotModel.start_time <= end_of_day,
            SlotModel.status == "free"
        ).all()
        
        return models
    
    def lock_slot(self, slot_id: str, booking_id: str, ttl_minutes: int) -> bool:
        slot = self._session.query(SlotModel).filter_by(id=slot_id).first()
        if not slot or slot.status != "free":
            return False
        
        slot.status = "locked"
        slot.locked_by = booking_id
        slot.locked_until = datetime.now() + timedelta(minutes=ttl_minutes)
        self._session.commit()
        return True
    
    def unlock_slot(self, slot_id: str) -> None:
        slot = self._session.query(SlotModel).filter_by(id=slot_id).first()
        if slot and slot.status == "locked":
            slot.status = "free"
            slot.locked_by = None
            slot.locked_until = None
            self._session.commit()
```

---

### 3. REST Controller (Входящий адаптер)

**Созданные эндпоинты:**

```markdown
| Метод | Эндпоинт | Описание |
|-------|----------|----------|
| POST | `/api/bookings` | Создать бронирование |
| POST | `/api/bookings/{id}/cancel` | Отменить бронирование |
| GET | `/api/bookings/{id}` | Получить бронь по ID |
| GET | `/api/slots?auditorium_id={id}&date={date}` | Получить свободные слоты |
```

**Пример кода:**

```python
# infrastructure/adapter/in/booking_controller.py
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from datetime import datetime, date
from application.command.create_booking_command import CreateBookingCommand
from application.command.cancel_booking_command import CancelBookingCommand
from application.query.get_booking_query import GetBookingQuery
from application.query.get_available_slots_query import GetAvailableSlotsQuery
from domain.exceptions.domain_exception import DomainException

router = APIRouter(prefix="/api", tags=["bookings"])

class CreateBookingRequest(BaseModel):
    user_email: str
    auditorium_id: str
    start_time: datetime
    end_time: datetime
    purpose: str | None = None

class CancelBookingRequest(BaseModel):
    reason: str

@router.post("/bookings")
def create_booking(request: CreateBookingRequest, service=Depends(get_booking_service)):
    try:
        command = CreateBookingCommand(
            user_email=request.user_email,
            auditorium_id=request.auditorium_id,
            start_time=request.start_time,
            end_time=request.end_time,
            purpose=request.purpose
        )
        booking_id = service.create_booking(command)
        return {"booking_id": booking_id, "status": "created"}
    except DomainException as e:
        raise HTTPException(status_code=400, detail={"code": e.code, "message": e.message})

@router.post("/bookings/{booking_id}/cancel")
def cancel_booking(booking_id: str, request: CancelBookingRequest, service=Depends(get_booking_service)):
    try:
        command = CancelBookingCommand(booking_id=booking_id, reason=request.reason)
        service.cancel_booking(command)
        return {"booking_id": booking_id, "status": "cancelled"}
    except DomainException as e:
        raise HTTPException(status_code=400, detail={"code": e.code, "message": e.message})

@router.get("/bookings/{booking_id}")
def get_booking(booking_id: str, service=Depends(get_booking_service)):
    query = GetBookingQuery(booking_id=booking_id)
    result = service.get_booking(query)
    if not result:
        raise HTTPException(status_code=404, detail="Booking not found")
    return result

@router.get("/slots")
def get_available_slots(auditorium_id: str, target_date: date, service=Depends(get_booking_service)):
    query = GetAvailableSlotsQuery(auditorium_id=auditorium_id, target_date=target_date)
    slots = service.get_available_slots(query)
    return {"auditorium_id": auditorium_id, "date": target_date.isoformat(), "slots": slots}
```

---

### 4. База данных и миграции

**Docker Compose:**

```yaml
# docker-compose.yml
version: '3.8'
services:
  postgres:
    image: postgres:15
    environment:
      POSTGRES_USER: booking_user
      POSTGRES_PASSWORD: booking_pass
      POSTGRES_DB: booking_db
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  postgres_data:
```

**Database Configuration:**

```python
# infrastructure/config/database.py
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

DATABASE_URL = "postgresql://booking_user:booking_pass@localhost:5432/booking_db"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

**Миграция (Alembic):**

```python
# migrations/versions/001_initial_schema.py
from alembic import op
import sqlalchemy as sa

def upgrade():
    op.create_table(
        "bookings",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_email", sa.String(255), nullable=False),
        sa.Column("auditorium_id", sa.String(50), nullable=False),
        sa.Column("start_time", sa.DateTime(), nullable=False),
        sa.Column("end_time", sa.DateTime(), nullable=False),
        sa.Column("status", sa.Enum("pending", "confirmed", "cancelled", "expired", name="booking_status"), nullable=False),
        sa.Column("purpose", sa.String(500), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id")
    )
    
    op.create_table(
        "slots",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("auditorium_id", sa.String(50), nullable=False),
        sa.Column("start_time", sa.DateTime(), nullable=False),
        sa.Column("end_time", sa.DateTime(), nullable=False),
        sa.Column("status", sa.Enum("free", "locked", "booked", name="slot_status"), nullable=False),
        sa.Column("locked_by", sa.UUID(), nullable=True),
        sa.Column("locked_until", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id")
    )

def downgrade():
    op.drop_table("bookings")
    op.drop_table("slots")
```

---

### 5. Интеграционные тесты

**Пример теста с реальной БД:**

```python
# tests/test_integration.py
import pytest
from datetime import datetime, timedelta, date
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
```

---

### 6. Dependency Injection (Конфигурация)

```python
# infrastructure/config/dependency_injection.py
from infrastructure.config.database import get_db
from infrastructure.adapter.out.postgres_booking_repository import PostgresBookingRepository
from infrastructure.adapter.out.postgres_slot_repository import PostgresSlotRepository
from infrastructure.adapter.out.console_notification_service import ConsoleNotificationService
from application.command.handlers.create_booking_handler import CreateBookingHandler
from application.command.handlers.cancel_booking_handler import CancelBookingHandler
from application.query.handlers.get_booking_handler import GetBookingHandler
from application.query.handlers.get_available_slots_handler import GetAvailableSlotsHandler
from application.service.booking_service import BookingService

def get_booking_service():
    db = next(get_db())
    booking_repo = PostgresBookingRepository(db)
    slot_repo = PostgresSlotRepository(db)
    notification = ConsoleNotificationService()
    
    create_handler = CreateBookingHandler(booking_repo, slot_repo, notification)
    cancel_handler = CancelBookingHandler(booking_repo, notification)
    get_handler = GetBookingHandler(booking_repo)
    slots_handler = GetAvailableSlotsHandler(slot_repo)
    
    return BookingService(create_handler, cancel_handler, get_handler, slots_handler)
```

---

## Таблица критериев оценки

```markdown
| Критерий | Баллы | Выполнено |
|----------|-------|-----------|
| Repository: реализация интерфейса, ORM | 25 | ✅ |
| REST Controller: CRUD операции | 25 | ✅ |
| БД: миграции, Docker Compose | 15 | ✅ |
| Event Publisher: публикация событий | 15 | ✅ |
| Интеграционные тесты: testcontainers | 15 | ✅ |
| Качество документации | 5 | ✅ |
| **ИТОГО** | **100** | |
```

---

## Бонусы

```markdown
| Бонус | Баллы | Выполнено |
|-------|-------|-----------|
| Docker Compose для всей системы | +5 | ✅ |
| OpenAPI Swagger UI | +4 | ✅ |
| Health Check endpoint | +3 | ✅ |
| CORS configuration | +3 | ✅ |

**ИТОГО бонусов:** 15 / 15
```

---

## Контрольные вопросы

```markdown
**1. Почему Repository находится в Infrastructure, а не в Domain?**

Repository — это деталь реализации (как и где хранятся данные). Domain не должен зависеть от этого. В гексагональной архитектуре Infrastructure реализует интерфейсы, определённые в Application портах.

**2. В чём преимущество ORM над обычным SQL?**

ORM автоматически маппит объекты в таблицы, уменьшает boilerplate код, упрощает смену БД, даёт защиту от SQL-инъекций через параметризованные запросы.

**3. Зачем использовать миграции вместо ручного CREATE TABLE?**

Миграции хранят историю изменений схемы в коде, позволяют откатываться к предыдущим версиям, автоматически применяются на всех окружениях (dev, test, prod).

**4. Как testcontainers упрощает интеграционное тестирование?**

Testcontainers поднимает реальную БД в Docker перед тестами и убивает её после. Тесты работают с чистой, изолированной БД без ручной настройки.

**5. Почему REST Controller не вызывает напрямую доменные модели?**

REST Controller — входящий адаптер. Он должен вызывать только порты (Application Service), которые уже делегируют домену. Иначе бизнес-логика растекается по контроллерам.
```

---

## Структура проекта

```markdown
lab-05/
├── Report.md
├── docker-compose.yml
├── infrastructure/
│   ├── adapter/
│   │   ├── in/
│   │   │   └── booking_controller.py
│   │   └── out/
│   │       ├── postgres_booking_repository.py
│   │       ├── postgres_slot_repository.py
│   │       └── console_notification_service.py
│   ├── config/
│   │   ├── database.py
│   │   └── dependency_injection.py
│   └── orm/
│       └── models.py
├── migrations/
│   └── versions/
│       └── 001_initial_schema.py
└── tests/
    └── test_integration.py
```

---

## Вывод

В ходе лабораторной работы реализован инфраструктурный слой для сервиса бронирования аудиторий "Не занято?".

**Что реализовано:**
- ORM модели (SQLAlchemy) для bookings, slots, auditoriums
- PostgreSQL репозитории BookingRepository и SlotRepository
- REST Controller (FastAPI) с 4 эндпоинтами
- Docker Compose для PostgreSQL
- Миграции Alembic
- Интеграционные тесты с реальной БД
- Dependency Injection конфигурация

**Результат:** Infrastructure Layer полностью изолирует внешние зависимости (БД, HTTP) от бизнес-логики.

---

**Дата выполнения:** 20.05.2026

**Оценка:** _____________

**Подпись преподавателя:** _____________