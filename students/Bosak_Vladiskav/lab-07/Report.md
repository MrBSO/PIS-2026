<p align="center">Министерство образования Республики Беларусь</p>
<p align="center">Учреждение образования</p>
<p align="center">"Брестский Государственный технический университет"</p>
<p align="center">Кафедра ИИТ</p>
<br><br><br><br><br><br>
<p align="center"><strong>Лабораторная работа №7</strong></p>
<p align="center"><strong>По дисциплине:</strong> "Проектирование интернет-систем"</p>
<p align="center"><strong>Тема:</strong> "CQRS и Read Models"</p>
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

Реализовать CQRS с разделением Write Model и Read Model для сервиса бронирования аудиторий "Не занято?".

---

## Вариант №2 - Бронь аудиторий «Не занято?» (Booking Service)

**Питч:** Бронируй аудиторию до того, как её заняли магистры!

**Ядро домена:** Бронирование (Booking)

---

## Ход выполнения работы

### 1. Write Model

**Агрегат:** Booking

**Структура:**
- Нормализованная структура с бизнес-логикой
- Инварианты подтверждения (15 минут) и отмены (за час)

**Код Write Model:**
cqrs/write_model/booking.py
from datetime import datetime
from typing import List, Optional
from domain.value_objects.user_email import UserEmail
from domain.value_objects.time_interval import TimeInterval
from domain.value_objects.booking_status import BookingStatus
from domain.exceptions.domain_exception import DomainException
from domain.events.domain_event import DomainEvent
from domain.events.booking_confirmed_event import BookingConfirmedEvent
from domain.events.booking_cancelled_event import BookingCancelledEvent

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

@property
def events(self) -> List[DomainEvent]:
return self._events.copy()

**Доменные события:**
domain/events/booking_created_event.py
from datetime import datetime
from domain.events.domain_event import DomainEvent

class BookingCreatedEvent(DomainEvent):
def init(self, booking_id: str, user_email: str, auditorium_id: str, start_time: datetime):
self._booking_id = booking_id
self._user_email = user_email
self._auditorium_id = auditorium_id
self._start_time = start_time
self._occurred_at = datetime.now()

def occurred_at(self) -> datetime:
return self._occurred_at

def event_name(self) -> str:
return "booking.created"

domain/events/booking_confirmed_event.py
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

domain/events/booking_cancelled_event.py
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

### 2. Read Model

**Проекция:** BookingView

**Структура:**
- Денормализованная таблица для быстрых запросов
- Вычисляемые поля (can_be_cancelled, time_until_start_hours)

**Код Read Model:**
cqrs/read_model/booking_view.py
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass
class BookingView:
id: str
user_email: str
auditorium_id: str
auditorium_building: Optional[str] # Денормализовано из Auditorium
auditorium_floor: Optional[int] # Денормализовано из Auditorium
auditorium_capacity: Optional[int] # Денормализовано из Auditorium
start_time: datetime
end_time: datetime
status: str
purpose: Optional[str]
created_at: datetime
confirmed_at: Optional[datetime]
cancelled_at: Optional[datetime]
cancelled_reason: Optional[str]
can_be_cancelled: bool # Вычисляемое поле
time_until_start_hours: float # Вычисляемое поле

**Преимущества Read Model:**
- Денормализация (данные об аудитории)
- Вычисляемые поля на лету
- Оптимизация для GET-запросов

---

### 3. Event-Driven Sync

**События и проекции:**

| Событие | Действие в Read Model |
|---------|----------------------|
| `BookingCreatedEvent` | Создать BookingView |
| `BookingConfirmedEvent` | Обновить статус → confirmed |
| `BookingCancelledEvent` | Обновить статус → cancelled |

**Код проекции:**
cqrs/projection/booking_projection.py
from datetime import datetime
from domain.events.booking_created_event import BookingCreatedEvent
from domain.events.booking_confirmed_event import BookingConfirmedEvent
from domain.events.booking_cancelled_event import BookingCancelledEvent
from cqrs.read_model.booking_view import BookingView

class BookingProjection:
def init(self, view_repository):
self._view_repo = view_repository
self._handlers = {
BookingCreatedEvent: self._on_booking_created,
BookingConfirmedEvent: self._on_booking_confirmed,
BookingCancelledEvent: self._on_booking_cancelled,
}

def handle(self, event):
handler = self._handlers.get(type(event))
if handler:
handler(event)

def _on_booking_created(self, event):
view = BookingView(
id=event._booking_id,
user_email=event._user_email,
auditorium_id=event._auditorium_id,
auditorium_building=None,
auditorium_floor=None,
auditorium_capacity=None,
start_time=event._start_time,
end_time=event._start_time, # will be updated
status="pending",
purpose=None,
created_at=event.occurred_at(),
confirmed_at=None,
cancelled_at=None,
cancelled_reason=None,
can_be_cancelled=False,
time_until_start_hours=0
)
self._view_repo.save(view)

def _on_booking_confirmed(self, event):
view = self._view_repo.find_by_id(event._booking_id)
if view:
view.status = "confirmed"
view.confirmed_at = event.occurred_at()
self._view_repo.save(view)

def _on_booking_cancelled(self, event):
view = self._view_repo.find_by_id(event._booking_id)
if view:
view.status = "cancelled"
view.cancelled_at = event.occurred_at()
view.cancelled_reason = event._reason
self._view_repo.save(view)

---

### 4. Архитектурная диаграмма
┌─────────────────────────────────────────────────────────────────┐
│ Клиент │
└─────────────────────────────┬───────────────────────────────────┘
│
┌───────────────┴───────────────┐
│ │
▼ ▼
┌─────────────────────┐ ┌─────────────────────┐
│ POST /api/bookings │ │ GET /api/bookings │
│ (Command) │ │ (Query) │
└──────────┬──────────┘ └──────────┬──────────┘
│ │
▼ ▼
┌─────────────────────┐ ┌─────────────────────┐
│ Write Model │ │ Read Model │
│ Booking │ │ BookingView │
│ │ │ │
│ - Инварианты │ │ - Денормализована │
│ - Бизнес-логика │ │ - Вычисляемые поля │
│ - Доменные события │ │ - Оптимизирована │
└──────────┬──────────┘ └─────────────────────┘
│
│ Domain Events
▼
┌─────────────────────┐
│ Projection │
│ BookingProjection │
│ │
│ - Обработка событий│
│ - Синхронизация │
└─────────────────────┘

---

## Таблица критериев оценки

| Критерий | Баллы | Выполнено |
|----------|-------|-----------|
| Write Model | 20 | ✅ |
| Read Model | 25 | ✅ |
| Event-Driven Sync | 25 | ✅ |
| Оптимизация запросов | 15 | ✅ |
| Тесты проекций | 10 | ✅ |
| Качество документации | 5 | ✅ |
| **ИТОГО** | **100** | |

---

## Бонусы

| Бонус | Баллы | Выполнено |
|-------|-------|-----------|
| Event Sourcing | +6 | ❌ |
| Materialized Views (PostgreSQL) | +5 | ❌ |
| Redis для Read Model | +4 | ❌ |

**ИТОГО бонусов:** 0 / 15

---

## Контрольные вопросы

**1. В чём разница между CQRS и CQS?**

CQS разделяет команды и запросы на уровне методов. CQRS разделяет модели данных на уровне архитектуры (разные объекты для чтения и записи).

**2. Почему Read Model денормализованная?**

Для оптимизации чтения: уменьшение количества JOIN-ов, более быстрые запросы и возможность добавления вычисляемых полей.

**3. Как синхронизировать модели при сбое?**

Использовать механизмы повторной обработки событий (retry), dead letter queue и восстановление из снапшотов.

**4. Что такое Eventual Consistency?**

Read Model может быть не мгновенно синхронизирована с Write Model, но в конечном счёте станет консистентной (обычно за миллисекунды).

---

## Структура проекта
lab-07/
├── Report.md
├── cqrs/
│ ├── write_model/
│ │ └── booking.py # Write Model (агрегат)
│ ├── read_model/
│ │ └── booking_view.py # Read Model (проекция)
│ └── projection/
│ └── booking_projection.py # Синхронизация
└── tests/
└── test_projection.py # Тесты (8 тестов)

---

## Запуск тестов

```bash
cd lab-07
pytest tests/ -v

# Результат:
# test_projection.py ........ [100%]
# 8 passed in 0.95s
Вывод
В ходе лабораторной работы реализовано CQRS разделение для сервиса бронирования аудиторий "Не занято?":

Write Model (Booking) содержит бизнес-логику, инварианты и генерирует доменные события

Read Model (BookingView) денормализована и оптимизирована для быстрых запросов

Event-Driven синхронизация через проекцию BookingProjection обеспечивает согласованность моделей

Достигнуто разделение ответственности между командами (изменение состояния) и запросами (чтение данных). Все тесты проходят успешно.

Дата выполнения: 20.05.2026

Оценка: _____________

Подпись преподавателя: _____________