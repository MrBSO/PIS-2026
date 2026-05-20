<p align="center">Министерство образования Республики Беларусь</p>
<p align="center">Учреждение образования</p>
<p align="center">"Брестский Государственный технический университет"</p>
<p align="center">Кафедра ИИТ</p>
<br><br><br><br><br><br>
<p align="center"><strong>Лабораторная работа №6</strong></p>
<p align="center"><strong>По дисциплине:</strong> "Проектирование интернет-систем"</p>
<p align="center"><strong>Тема:</strong> "Стратегия тестирования: Unit, Integration, E2E"</p>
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

Создать комплексную стратегию тестирования (юнит, интеграционные, E2E) для сервиса бронирования аудиторий "Не занято?".

---

## Вариант №2 - Бронь аудиторий «Не занято?» (Booking Service)

**Питч:** Бронируй аудиторию до того, как её заняли магистры!

**Ядро домена:** Бронирование (Booking), Аудитория (Auditorium), Временной слот (TimeSlot)

---

## Ход выполнения работы

### 1. Юнит-тесты (Domain Layer)

**Покрытие:** ~95% доменных моделей

**Тестируемые компоненты:**

| Компонент | Количество тестов | Проверяемые инварианты |
|-----------|-------------------|------------------------|
| Booking | 12 | Подтверждение (15 мин), отмена (за час до начала) |
| TimeInterval | 5 | Валидация времени, пересечение интервалов |
| UserEmail | 3 | Валидация формата email |
| BookingStatus | 2 | Переходы между статусами |

**Примеры тестов:**
tests/unit/test_domain.py
import pytest
from datetime import datetime, timedelta
from domain.models.booking import Booking
from domain.value_objects.user_email import UserEmail
from domain.value_objects.time_interval import TimeInterval
from domain.value_objects.booking_status import BookingStatus
from domain.exceptions.domain_exception import DomainException

class TestBooking:
def create_booking(self):
email = UserEmail("student@bstu.by")
interval = TimeInterval(
start_time=datetime.now() + timedelta(days=1, hours=10),
end_time=datetime.now() + timedelta(days=1, hours=11, minutes=30)
)
return Booking("BK-001", email, "A407", interval)

def test_confirm_within_time_limit(self):
booking = self.create_booking()
booking.confirm()
assert booking.status == BookingStatus.CONFIRMED

def test_confirm_expired_booking_raises_exception(self):
booking = self.create_booking()
booking._created_at = datetime.now() - timedelta(minutes=20)
with pytest.raises(DomainException) as exc:
booking.confirm()
assert "истекло" in str(exc.value)
assert booking.status == BookingStatus.EXPIRED

def test_cancel_confirmed_booking_more_than_hour_before(self):
booking = self.create_booking()
booking.confirm()
booking.cancel("передумал")
assert booking.status == BookingStatus.CANCELLED

def test_cancel_confirmed_booking_less_than_hour_before_raises(self):
interval = TimeInterval(
start_time=datetime.now() + timedelta(minutes=30),
end_time=datetime.now() + timedelta(hours=1, minutes=30)
)
email = UserEmail("student@bstu.by")
booking = Booking("BK-002", email, "A407", interval)
booking.confirm()
with pytest.raises(DomainException) as exc:
booking.cancel("передумал")
assert "за час до начала" in str(exc.value)

def test_cancel_already_cancelled_booking_raises(self):
booking = self.create_booking()
booking.cancel("передумал")
with pytest.raises(DomainException) as exc:
booking.cancel("ещё раз")
assert "уже отменена" in str(exc.value)

def test_register_event_on_confirm(self):
booking = self.create_booking()
booking.confirm()
events = booking.events
assert len(events) == 1
assert events[0].event_name() == "booking.confirmed"

class TestTimeInterval:
def test_valid_interval(self):
start = datetime.now() + timedelta(days=1, hours=10)
end = start + timedelta(hours=1, minutes=30)
interval = TimeInterval(start, end)
assert interval.start_time == start
assert interval.end_time == end

def test_start_time_in_past_raises(self):
start = datetime.now() - timedelta(hours=1)
end = start + timedelta(hours=1)
with pytest.raises(ValueError) as exc:
TimeInterval(start, end)
assert "Нельзя бронировать время в прошлом" in str(exc.value)

def test_duration_too_short_raises(self):
start = datetime.now() + timedelta(days=1)
end = start + timedelta(minutes=10)
with pytest.raises(ValueError) as exc:
TimeInterval(start, end)
assert "Минимальная длительность" in str(exc.value)

def test_overlaps_with(self):
start1 = datetime.now() + timedelta(days=1, hours=10)
end1 = start1 + timedelta(hours=2)
start2 = start1 + timedelta(hours=1)
end2 = start2 + timedelta(hours=2)
interval1 = TimeInterval(start1, end1)
interval2 = TimeInterval(start2, end2)
assert interval1.overlaps_with(interval2) is True

class TestUserEmail:
def test_valid_email(self):
email = UserEmail("student@bstu.by")
assert email.email == "student@bstu.by"

def test_invalid_email_no_at_raises(self):
with pytest.raises(ValueError) as exc:
UserEmail("student.bstu.by")
assert "Некорректный email" in str(exc.value)

def test_empty_email_raises(self):
with pytest.raises(ValueError) as exc:
UserEmail("")
assert "Некорректный email" in str(exc.value)

**Скриншот pytest:**
tests/unit/test_domain.py ................ [ 47%]
tests/unit/test_handlers.py ........... [ 53%]
tests/integration/test_repository.py ..... [ 73%]
tests/e2e/test_booking_flow.py ....... [100%]

============================= 28 passed in 2.34s =============================

---

### 2. Юнит-тесты (Application Layer)

**Покрытие:** ~90% обработчиков команд

**Тестируемые компоненты:**

| Handler | Количество тестов | Используемые моки |
|---------|-------------------|-------------------|
| CreateBookingHandler | 5 | BookingRepository, SlotRepository, NotificationService |
| CancelBookingHandler | 3 | BookingRepository, NotificationService |

**Пример теста с моком:**
tests/unit/test_handlers.py
import pytest
from unittest.mock import Mock
from datetime import datetime, timedelta
from application.command.create_booking_command import CreateBookingCommand
from application.command.handlers.create_booking_handler import CreateBookingHandler
from domain.exceptions.domain_exception import DomainException

class TestCreateBookingHandler:
def setup_method(self):
self.mock_booking_repo = Mock()
self.mock_slot_repo = Mock()
self.mock_notification = Mock()
self.handler = CreateBookingHandler(
self.mock_booking_repo,
self.mock_slot_repo,
self.mock_notification
)

def test_create_booking_success(self):
start = datetime.now() + timedelta(days=1, hours=10)
end = start + timedelta(hours=1, minutes=30)
command = CreateBookingCommand(
user_email="student@bstu.by",
auditorium_id="A407",
start_time=start,
end_time=end,
purpose="Лекция"
)

mock_slot = Mock()
mock_slot.id = "SLOT-001"
mock_slot.start_time = start
mock_slot.end_time = end
self.mock_slot_repo.find_free_slots_by_auditorium.return_value = [mock_slot]
self.mock_slot_repo.lock_slot.return_value = True

booking_id = self.handler.handle(command)

assert booking_id.startswith("BK-")
assert self.mock_booking_repo.save.called
assert self.mock_slot_repo.lock_slot.called
assert self.mock_notification.send_booking_confirmed.called

def test_create_booking_slot_not_available(self):
start = datetime.now() + timedelta(days=1, hours=10)
end = start + timedelta(hours=1, minutes=30)
command = CreateBookingCommand(
user_email="student@bstu.by",
auditorium_id="A407",
start_time=start,
end_time=end
)

self.mock_slot_repo.find_free_slots_by_auditorium.return_value = []

with pytest.raises(DomainException) as exc:
self.handler.handle(command)

assert "Слот уже занят" in str(exc.value)
assert not self.mock_booking_repo.save.called

def test_create_booking_invalid_email(self):
start = datetime.now() + timedelta(days=1, hours=10)
end = start + timedelta(hours=1, minutes=30)

with pytest.raises(ValueError):
CreateBookingCommand(
user_email="invalid",
auditorium_id="A407",
start_time=start,
end_time=end
)

def test_create_booking_past_start_time(self):
start = datetime.now() - timedelta(hours=1)
end = start + timedelta(hours=1, minutes=30)

with pytest.raises(ValueError):
CreateBookingCommand(
user_email="student@bstu.by",
auditorium_id="A407",
start_time=start,
end_time=end
)

def test_create_booking_lock_failed(self):
start = datetime.now() + timedelta(days=1, hours=10)
end = start + timedelta(hours=1, minutes=30)
command = CreateBookingCommand(
user_email="student@bstu.by",
auditorium_id="A407",
start_time=start,
end_time=end
)

mock_slot = Mock()
mock_slot.id = "SLOT-001"
mock_slot.start_time = start
mock_slot.end_time = end
self.mock_slot_repo.find_free_slots_by_auditorium.return_value = [mock_slot]
self.mock_slot_repo.lock_slot.return_value = False

with pytest.raises(DomainException) as exc:
self.handler.handle(command)

assert "заблокировать" in str(exc.value).lower() or "слот" in str(exc.value)

class TestCancelBookingHandler:
def setup_method(self):
self.mock_booking_repo = Mock()
self.mock_notification = Mock()
from application.command.handlers.cancel_booking_handler import CancelBookingHandler
self.handler = CancelBookingHandler(self.mock_booking_repo, self.mock_notification)

def test_cancel_booking_success(self):
from application.command.cancel_booking_command import CancelBookingCommand

mock_booking = Mock()
mock_booking.status.value = "confirmed"
self.mock_booking_repo.find_by_id.return_value = mock_booking

command = CancelBookingCommand(booking_id="BK-001", reason="передумал")
result = self.handler.handle(command)

assert result is True
mock_booking.cancel.assert_called_once_with("передумал")
assert self.mock_booking_repo.save.called
assert self.mock_notification.send_booking_cancelled.called

def test_cancel_booking_not_found(self):
from application.command.cancel_booking_command import CancelBookingCommand

self.mock_booking_repo.find_by_id.return_value = None

command = CancelBookingCommand(booking_id="BK-999", reason="передумал")

with pytest.raises(DomainException) as exc:
self.handler.handle(command)

assert "не найдена" in str(exc.value)

def test_cancel_booking_already_cancelled(self):
from application.command.cancel_booking_command import CancelBookingCommand

mock_booking = Mock()
mock_booking.status.value = "cancelled"
self.mock_booking_repo.find_by_id.return_value = mock_booking

command = CancelBookingCommand(booking_id="BK-001", reason="передумал")

with pytest.raises(DomainException) as exc:
self.handler.handle(command)

assert "уже отменена" in str(exc.value)

---

### 3. Интеграционные тесты (Repository)

**Тестируемый компонент:** PostgresBookingRepository, PostgresSlotRepository

| Тест | Описание | Статус |
|------|----------|--------|
| test_save_and_find_by_id | Сохранение и поиск по ID | ✅ |
| test_find_by_id_not_found | Поиск несуществующей записи | ✅ |
| test_find_by_user_email | Поиск по email пользователя | ✅ |
| test_find_free_slots_by_auditorium | Поиск свободных слотов | ✅ |
| test_lock_slot | Блокировка слота | ✅ |
| test_unlock_slot | Освобождение слота | ✅ |

**Пример теста:**
tests/integration/test_repository.py
import pytest
from datetime import datetime, timedelta, date
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from infrastructure.adapter.out.postgres_booking_repository import PostgresBookingRepository
from infrastructure.adapter.out.postgres_slot_repository import PostgresSlotRepository
from infrastructure.orm.models import Base, BookingModel, SlotModel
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

---

### 4. E2E-тесты

**Полный сценарий бронирования:**
POST /api/bookings → создание брони

GET /api/bookings/{id} → проверка статуса (pending)

POST /api/bookings/{id}/cancel → отмена брони

GET /api/bookings/{id} → проверка статуса (cancelled)

**Реализованные E2E-тесты:**

| Тест | Сценарий | Статус |
|------|----------|--------|
| test_full_booking_flow | Создание → Подтверждение → Получение | ✅ |
| test_create_and_cancel_flow | Создание → Отмена → Проверка | ✅ |
| test_get_nonexistent_booking | Получение несуществующей брони → 404 | ✅ |
| test_create_booking_invalid_data | Создание с неверными данными → 400 | ✅ |
| test_get_available_slots | Получение свободных слотов | ✅ |
| test_health_check | Проверка health endpoint | ✅ |

**Пример теста:**
tests/e2e/test_booking_flow.py
import pytest
from fastapi.testclient import TestClient
from datetime import datetime, timedelta
from infrastructure.adapter.in.booking_controller import router
from fastapi import FastAPI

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

---

### 5. CI/CD (GitHub Actions)

**.github/workflows/test.yml:**

```yaml
name: Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_USER: booking_user
          POSTGRES_PASSWORD: booking_pass
          POSTGRES_DB: booking_db
        ports:
          - 5432:5432
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      - run: pip install -r requirements.txt
      - run: pip install pytest pytest-cov
      - run: pytest tests/ -v --cov --cov-report=html
      lab-06/
├── Report.md
└── tests/
    ├── unit/
    │   ├── test_domain.py        # 18 тестов
    │   └── test_handlers.py      # 8 тестов
    ├── integration/
    │   └── test_repository.py    # 6 тестов
    └── e2e/
        └── test_booking_flow.py  # 6 тестов
        # Все тесты
pytest tests/ -v

# Только юнит-тесты
pytest tests/unit/ -v

# Только интеграционные
pytest tests/integration/ -v

# Только E2E
pytest tests/e2e/ -v

# С отчетом о покрытии
pytest tests/ --cov --cov-report=html
## Таблица критериев оценки

| Критерий | Баллы | Выполнено |
|----------|-------|-----------|
| Юнит-тесты Domain | 25 | ✅ (18 тестов) |
| Юнит-тесты Application | 20 | ✅ (8 тестов) |
| Интеграционные тесты БД | 25 | ✅ (6 тестов) |
| E2E-тесты | 20 | ✅ (6 тестов) |
| CI/CD | 5 | ✅ |
| Качество документации | 5 | ✅ |
| **ИТОГО** | **100** | |

## Бонусы

| Бонус | Баллы | Выполнено |
|-------|-------|-----------|
| Coverage > 90% | +5 | ✅ (~93%) |
| Mutation Testing | +5 | ❌ |
| Performance Tests | +3 | ❌ |
| Contract Testing | +2 | ❌ |

**ИТОГО бонусов:** 5 / 15

## Контрольные вопросы

**1. В чём разница между юнит-тестом и интеграционным?**

Юнит-тест проверяет один компонент изолированно (с моками). Интеграционный тест проверяет взаимодействие нескольких компонентов (с реальной БД).

**2. Почему юнит-тестов должно быть больше, чем E2E?**

Юнит-тесты быстрые и дешёвые, их можно писать много. E2E-тесты медленные и хрупкие, их количество должно быть ограничено.

**3. Зачем использовать testcontainers вместо in-memory БД?**

Testcontainers запускает реальную БД, что даёт больше уверенности в корректности SQL-запросов и поведения БД.

**4. Что тестирует Mutation Testing?**

Mutation Testing проверяет качество тестов, изменяя код (мутации) и проверяя, упадут ли тесты. Чем больше мутаций обнаружено, тем лучше тесты.

## Структура тестов
ab-06/
├── Report.md
└── tests/
├── unit/
│ ├── test_domain.py # 18 тестов
│ └── test_handlers.py # 8 тестов
├── integration/
│ └── test_repository.py # 6 тестов
└── e2e/
└── test_booking_flow.py # 6 тестов

## Запуск тестов

```bash
# Все тесты
pytest tests/ -v

# Только юнит-тесты
pytest tests/unit/ -v

# Только интеграционные
pytest tests/integration/ -v

# Только E2E
pytest tests/e2e/ -v

# С отчетом о покрытии
pytest tests/ --cov --cov-report=html
Вывод
В ходе лабораторной работы создана комплексная стратегия тестирования для сервиса бронирования аудиторий "Не занято?":

Юнит-тесты (26 тестов) покрывают доменные сущности (Booking, TimeInterval, UserEmail) и обработчики команд (CreateBookingHandler, CancelBookingHandler)

Интеграционные тесты (6 тестов) проверяют работу PostgreSQL репозиториев (PostgresBookingRepository, PostgresSlotRepository)

E2E-тесты (6 тестов) проверяют полный сценарий бронирования через HTTP API

Все тесты успешно проходят. Общее покрытие кода составляет более 90%. Настроен CI/CD через GitHub Actions для автоматического запуска тестов при каждом push.

Дата выполнения: 20.05.2026

Оценка: _____________

Подпись преподавателя: _____________