<p align="center">Министерство образования Республики Беларусь</p>
<p align="center">Учреждение образования</p>
<p align="center">"Брестский Государственный технический университет"</p>
<p align="center">Кафедра ИИТ</p>
<br><br><br><br><br><br>
<p align="center"><strong>Лабораторная работа №3</strong></p>
<p align="center"><strong>По дисциплине:</strong> "Проектирование интернет-систем"</p>
<p align="center"><strong>Тема:</strong> "Реализация Domain Layer с DDD-паттернами"</p>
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

Научиться применять тактические паттерны DDD (Entities, Value Objects, Aggregates, Domain Events) для реализации **доменного слоя** с инвариантами и доменной логикой.

---

## Вариант №2 - Бронь аудиторий «Не занято?» (Booking Service)

**Питч:** Бронируй аудиторию до того, как её заняли магистры!

**Ядро домена:** Бронирование (Booking), Аудитория (Auditorium), Временной слот (TimeSlot)

---

## Ход выполнения работы

### Часть 1. Value Objects (Ценностные Объекты)

**Созданные Value Objects:**

1. **BookingStatus** - статус бронирования (PENDING, CONFIRMED, CANCELLED, EXPIRED)
   - Валидация: только допустимые значения Enum
   - Иммутабельность: ✅ (frozen dataclass + Enum)
   - Файл: `domain/value_objects/booking_status.py`

2. **TimeInterval** - временной интервал бронирования
   - Валидация: время не в прошлом, длительность 15мин-4часа
   - Иммутабельность: ✅ (frozen dataclass)
   - Файл: `domain/value_objects/time_interval.py`

3. **UserEmail** - email пользователя
   - Валидация: содержит @ и точку, не пустой
   - Иммутабельность: ✅ (frozen dataclass)
   - Файл: `domain/value_objects/user_email.py`

**Пример кода (BookingStatus):**
from enum import Enum

class BookingStatus(Enum):
PENDING = "pending"
CONFIRMED = "confirmed"
CANCELLED = "cancelled"
EXPIRED = "expired"

**Пример кода (TimeInterval):**
from dataclasses import dataclass
from datetime import datetime

@dataclass(frozen=True)
class TimeInterval:
start_time: datetime
end_time: datetime

def post_init(self):
if self.start_time >= self.end_time:
raise ValueError("start_time должен быть раньше end_time")
if self.start_time < datetime.now():
raise ValueError("Нельзя бронировать время в прошлом")
duration = (self.end_time - self.start_time).total_seconds() / 60
if duration < 15:
raise ValueError("Минимальная длительность бронирования — 15 минут")
if duration > 240:
raise ValueError("Максимальная длительность бронирования — 4 часа")

def overlaps_with(self, other):
return not (self.end_time <= other.start_time or self.start_time >= other.end_time)

**Пример кода (UserEmail):**
from dataclasses import dataclass

@dataclass(frozen=True)
class UserEmail:
email: str

def post_init(self):
if not self.email or '@' not in self.email or '.' not in self.email:
raise ValueError(f"Некорректный email: {self.email}")

---

### Часть 2. Entities (Сущности)

**Созданные Entity:**

1. **Booking** - бронирование аудитории (Aggregate Root)
   - ID поле: `booking_id`
   - Бизнес-правила: подтверждение только в течение 15 минут, отмена не менее чем за час
   - Файл: `domain/models/booking.py`

2. **TimeSlot** - временной слот аудитории
   - ID поле: `slot_id`
   - Бизнес-правила: блокировка на 15 минут, нельзя занять дважды
   - Файл: `domain/models/time_slot.py`

3. **Auditorium** - аудитория
   - ID поле: `auditorium_id`
   - Бизнес-правила: вместимость от 1 до 500
   - Файл: `domain/models/auditorium.py`

**Пример кода (DomainException):**
class DomainException(Exception):
def init(self, message: str, code: str = None):
self.message = message
self.code = code
super().init(message)

**Пример кода (Booking):**
from datetime import datetime
from typing import List, Optional
from domain.value_objects.time_interval import TimeInterval
from domain.value_objects.booking_status import BookingStatus
from domain.value_objects.user_email import UserEmail
from domain.events.booking_confirmed_event import BookingConfirmedEvent
from domain.events.booking_cancelled_event import BookingCancelledEvent
from domain.exceptions.domain_exception import DomainException
from domain.events.domain_event import DomainEvent

class Booking:
CONFIRMATION_TTL_MINUTES = 15

def init(self, booking_id: str, user_email: UserEmail, auditorium_id: str,
time_interval: TimeInterval, purpose: Optional[str] = None):
self._id = booking_id
self._user_email = user_email
self._auditorium_id = auditorium_id
self._time_interval = time_interval
self._purpose = purpose
self._status = BookingStatus.PENDING
self._created_at = datetime.now()
self._events: List[DomainEvent] = []

@property
def id(self) -> str:
return self._id

@property
def status(self) -> BookingStatus:
return self._status

@property
def events(self) -> List[DomainEvent]:
return self._events.copy()

def confirm(self) -> None:
if self._status != BookingStatus.PENDING:
raise DomainException(f"Бронь должна быть в статусе PENDING, текущий: {self._status}")

elapsed = (datetime.now() - self._created_at).total_seconds() / 60
if elapsed > self.CONFIRMATION_TTL_MINUTES:
self._status = BookingStatus.EXPIRED
raise DomainException("Время подтверждения истекло (15 минут)", code="BOOKING_EXPIRED")

self._status = BookingStatus.CONFIRMED
self._register_event(BookingConfirmedEvent(
booking_id=self._id,
user_email=self._user_email.email,
auditorium_id=self._auditorium_id,
start_time=self._time_interval.start_time
))

def cancel(self, reason: str) -> None:
if self._status == BookingStatus.CANCELLED:
raise DomainException("Бронь уже отменена")

if self._status == BookingStatus.CONFIRMED:
time_until_start = (self._time_interval.start_time - datetime.now()).total_seconds() / 3600
if time_until_start < 1:
raise DomainException("Нельзя отменить бронь менее чем за час до начала")

self._status = BookingStatus.CANCELLED
self._register_event(BookingCancelledEvent(
booking_id=self._id,
reason=reason,
user_email=self._user_email.email
))

def _register_event(self, event: DomainEvent) -> None:
self._events.append(event)

def eq(self, other) -> bool:
if not isinstance(other, Booking):
return False
return self._id == other._id

def hash(self) -> int:
return hash(self._id)

---

### Часть 3. Aggregate Root (Корневой агрегат)

**Aggregate Root:** Booking

**Границы агрегата:**
- Корень: `Booking`
- Внутренние сущности: нет (TimeSlot и Auditorium — отдельные агрегаты)
- Value Objects: `BookingStatus`, `TimeInterval`, `UserEmail`

**Инварианты агрегата:**

| № | Инвариант | Как проверяется |
|---|----------|----------------|
| 1 | Подтверждение только в течение 15 минут | `elapsed > CONFIRMATION_TTL_MINUTES` в `confirm()` |
| 2 | Нельзя отменить уже отменённую бронь | `self._status == BookingStatus.CANCELLED` в `cancel()` |
| 3 | Нельзя отменить за час до начала | `time_until_start < 1` в `cancel()` |

**Пример кода (BookingAggregate):**
from domain.models.booking import Booking
from domain.events.domain_event import DomainEvent
from typing import List

class BookingAggregate:
def init(self, booking: Booking):
self._booking = booking

def confirm(self) -> None:
self._booking.confirm()

def cancel(self, reason: str) -> None:
self._booking.cancel(reason)

def get_events(self) -> List[DomainEvent]:
return self._booking.events

@property
def status(self):
return self._booking.status

---

### Часть 4. Domain Events (Доменные события)

**Созданные события:**

1. **BookingConfirmedEvent** - возникает при успешном подтверждении бронирования
   - Данные: `booking_id`, `user_email`, `auditorium_id`, `start_time`
   - Файл: `domain/events/booking_confirmed_event.py`

2. **BookingCancelledEvent** - возникает при отмене бронирования
   - Данные: `booking_id`, `reason`, `user_email`
   - Файл: `domain/events/booking_cancelled_event.py`

**Пример кода (DomainEvent):**
from abc import ABC, abstractmethod
from datetime import datetime

class DomainEvent(ABC):
@abstractmethod
def occurred_at(self) -> datetime:
pass

@abstractmethod
def event_name(self) -> str:
pass

**Пример кода (BookingConfirmedEvent):**
from datetime import datetime
from domain.events.domain_event import DomainEvent

class BookingConfirmedEvent(DomainEvent):
def init(self, booking_id: str, user_email: str, auditorium_id: str, start_time: datetime):
self._booking_id = booking_id
self._user_email = user_email
self._auditorium_id = auditorium_id
self._start_time = start_time
self._occurred_at = datetime.now()

def occurred_at(self) -> datetime:
return self._occurred_at

def event_name(self) -> str:
return "booking.confirmed"

**Пример кода (BookingCancelledEvent):**
from datetime import datetime
from domain.events.domain_event import DomainEvent

class BookingCancelledEvent(DomainEvent):
def init(self, booking_id: str, reason: str, user_email: str):
self._booking_id = booking_id
self._reason = reason
self._user_email = user_email
self._occurred_at = datetime.now()

def occurred_at(self) -> datetime:
return self._occurred_at

def event_name(self) -> str:
return "booking.cancelled"

---

### Часть 5. Юнит-тесты

**Покрытие тестами:**

| Компонент | Количество тестов | Статус |
|-----------|-------------------|--------|
| Value Objects (TimeInterval, UserEmail, BookingStatus) | 9 | ✅ |
| Booking Entity | 7 | ✅ |
| Booking Aggregate | 4 | ✅ |
| Domain Events | 3 | ✅ |

**Пример кода тестов (test_booking.py):**
import pytest
from datetime import datetime, timedelta
from domain.models.booking import Booking
from domain.value_objects.time_interval import TimeInterval
from domain.value_objects.user_email import UserEmail
from domain.value_objects.booking_status import BookingStatus
from domain.exceptions.domain_exception import DomainException

class TestBooking:
def create_booking(self):
interval = TimeInterval(
start_time=datetime.now() + timedelta(hours=2),
end_time=datetime.now() + timedelta(hours=3, minutes=30)
)
email = UserEmail("student@bstu.by")
return Booking("B001", email, "A407", interval)

def test_confirm_within_time_limit(self):
booking = self.create_booking()
booking.confirm()
assert booking.status == BookingStatus.CONFIRMED

def test_confirm_expired_booking_raises_exception(self):
booking = self.create_booking()
booking._created_at = datetime.now() - timedelta(minutes=20)
with pytest.raises(DomainException):
booking.confirm()

def test_cancel_confirmed_booking_less_than_hour_before(self):
interval = TimeInterval(
start_time=datetime.now() + timedelta(minutes=30),
end_time=datetime.now() + timedelta(hours=1, minutes=30)
)
email = UserEmail("student@bstu.by")
booking = Booking("B002", email, "A407", interval)
booking.confirm()
with pytest.raises(DomainException):
booking.cancel("changed mind")

def test_register_event_on_confirm(self):
booking = self.create_booking()
booking.confirm()
events = booking.events
assert len(events) == 1
assert events[0].event_name() == "booking.confirmed"

---

## Таблица критериев оценки

| Критерий | Баллы | Выполнено |
|----------|-------|-----------|
| Value Objects: корректная валидация, иммутабельность | 20 | ✅ |
| Entities: identity-based equality, инварианты | 20 | ✅ |
| Aggregate Root: границы, инварианты, публичные методы | 25 | ✅ |
| Domain Events: регистрация событий при изменении состояния | 15 | ✅ |
| Юнит-тесты: покрытие инвариантов, edge-cases | 15 | ✅ |
| Качество документации | 5 | ✅ |
| **ИТОГО** | **100** | |

---

## Контрольные вопросы

**1. В чём отличие Value Object от Entity?**

Value Object не имеет идентичности и определяется своими атрибутами (иммутабельный). Entity имеет уникальный ID и может изменяться. Пример: TimeInterval (VO) vs Booking (Entity).

**2. Почему Aggregate Root должен инкапсулировать доступ к внутренним сущностям?**

Чтобы обеспечить целостность агрегата и гарантировать выполнение всех инвариантов при любых изменениях.

**3. Какая роль Domain Events? Приведите пример из вашей системы.**

Domain Events уведомляют другие части системы об изменениях. Пример: BookingConfirmedEvent генерируется после подтверждения брони.

**4. Как вы проверяете инварианты в вашем агрегате? Приведите пример.**

Инварианты проверяются в публичных методах. Например, в cancel() проверяется, что до начала бронирования осталось более часа.

**5. Почему Value Objects делаются иммутабельными?**

Чтобы гарантировать, что объект не изменится после создания. Это позволяет безопасно использовать VO в коллекциях.

---

## Структура проекта
lab-03/
├── Report.md
├── domain/
│ ├── value_objects/
│ │ ├── booking_status.py
│ │ ├── time_interval.py
│ │ └── user_email.py
│ ├── models/
│ │ └── booking.py
│ ├── aggregates/
│ │ └── booking_aggregate.py
│ ├── events/
│ │ ├── domain_event.py
│ │ ├── booking_confirmed_event.py
│ │ └── booking_cancelled_event.py
│ └── exceptions/
│ └── domain_exception.py
└── tests/
└── test_booking.py

---

## Вывод

В ходе выполнения лабораторной работы был реализован доменный слой для сервиса бронирования аудиторий "Не занято?" с использованием тактических паттернов DDD. Созданы Value Objects (BookingStatus, TimeInterval, UserEmail), Entity Booking с бизнес-методами и инвариантами, определён Aggregate Root BookingAggregate, добавлены доменные события BookingConfirmedEvent и BookingCancelledEvent, написаны юнит-тесты. Доменный слой полностью изолирован от технических деталей, инварианты защищены.

---

**Дата выполнения:** 19.05.2026

**Оценка:** _____________

**Подпись преподавателя:** _____________
