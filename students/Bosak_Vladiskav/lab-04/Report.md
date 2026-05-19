<p align="center">Министерство образования Республики Беларусь</p>
<p align="center">Учреждение образования</p>
<p align="center">"Брестский Государственный технический университет"</p>
<p align="center">Кафедра ИИТ</p>
<br><br><br><br><br><br>
<p align="center"><strong>Лабораторная работа №4</strong></p>
<p align="center"><strong>По дисциплине:</strong> "Проектирование интернет-систем"</p>
<p align="center"><strong>Тема:</strong> "Application Layer: Commands, Queries, Handlers"</p>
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

Реализовать **прикладной слой** (Application Layer) с разделением операций на **команды** (изменяют состояние) и **запросы** (читают данные) по паттерну CQRS.

---

## Вариант №2 - Бронь аудиторий «Не занято?» (Booking Service)

**Питч:** Бронируй аудиторию до того, как её заняли магистры!

**Ядро домена:** Бронирование (Booking), Аудитория (Auditorium), Временной слот (TimeSlot)

---

## Ход выполнения работы

### 1. Команды (Commands)

**Созданные команды:**

1. **CreateBookingCommand** - команда для создания нового бронирования
   - Поля: `user_email`, `auditorium_id`, `start_time`, `end_time`, `purpose`
   - Валидация: email не пустой, auditorium_id не пустой, start_time не в прошлом
   - Файл: `application/command/create_booking_command.py`

2. **CancelBookingCommand** - команда для отмены бронирования
   - Поля: `booking_id`, `reason`
   - Валидация: booking_id не пустой
   - Файл: `application/command/cancel_booking_command.py`

**Пример кода команды:**
```python
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass(frozen=True)
class CreateBookingCommand:
    """Команда для создания нового бронирования. Immutable DTO."""
    user_email: str
    auditorium_id: str
    start_time: datetime
    end_time: datetime
    purpose: Optional[str] = None
    
    def __post_init__(self):
        if not self.user_email:
            raise ValueError("user_email не может быть пустым")
        if '@' not in self.user_email:
            raise ValueError("Некорректный email")
        if not self.auditorium_id:
            raise ValueError("auditorium_id не может быть пустым")
        if self.start_time < datetime.now():
            raise ValueError("start_time не может быть в прошлом")
        if self.start_time >= self.end_time:
            raise ValueError("start_time должен быть раньше end_time")
            2. Command Handlers
Созданные обработчики:

CreateBookingHandler - создание бронирования

Шаги обработки: проверка доступности слота → создание брони → блокировка слота → сохранение → отправка уведомления

Возвращает: booking_id

Файл: application/command/handlers/create_booking_handler.py

CancelBookingHandler - отмена бронирования

Шаги обработки: загрузка брони → вызов cancel() → сохранение → отправка уведомления

Возвращает: bool

Файл: application/command/handlers/cancel_booking_handler.py

Пример кода handler:
class CreateBookingHandler:
    def __init__(self, booking_repository, slot_repository, notification_service):
        self._booking_repo = booking_repository
        self._slot_repo = slot_repository
        self._notification = notification_service
    
    def handle(self, command: CreateBookingCommand) -> str:
        # 1. Проверяем доступность слота
        free_slots = self._slot_repo.find_free_slots_by_auditorium(
            command.auditorium_id, command.start_time.date()
        )
        
        target_slot = None
        for slot in free_slots:
            if slot.start_time == command.start_time and slot.end_time == command.end_time:
                target_slot = slot
                break
        
        if not target_slot:
            raise DomainException("Слот уже занят", code="SLOT_NOT_AVAILABLE")
        
        # 2. Создаём бронь
        booking_id = f"BK-{uuid.uuid4().hex[:8].upper()}"
        user_email = UserEmail(command.user_email)
        time_interval = TimeInterval(command.start_time, command.end_time)
        
        booking = Booking(
            booking_id=booking_id,
            user_email=user_email,
            auditorium_id=command.auditorium_id,
            time_interval=time_interval,
            purpose=command.purpose
        )
        
        # 3. Блокируем слот и сохраняем
        self._slot_repo.lock_slot(target_slot.id, booking_id, ttl_minutes=15)
        self._booking_repo.save(booking)
        
        # 4. Отправляем уведомление
        self._notification.send_booking_confirmed(
            command.user_email, booking_id, command.start_time
        )
        
        return booking_id
        3. Queries (Запросы)
Созданные запросы:

GetBookingQuery - запрос получения брони по ID

Поля: booking_id

Файл: application/query/get_booking_query.py

GetAvailableSlotsQuery - запрос получения свободных слотов

Поля: auditorium_id, date

Файл: application/query/get_available_slots_query.py

Read DTOs:

BookingDto - упрощённая модель для чтения (возвращается как dict)

Поля: id, user_email, auditorium_id, start_time, end_time, status, purpose, created_at

Пример кода:
@dataclass(frozen=True)
class GetBookingQuery:
    """Запрос на получение брони по ID."""
    booking_id: str
    
    def __post_init__(self):
        if not self.booking_id:
            raise ValueError("booking_id не может быть пустым")

# Результат (BookingDto в виде dict)
{
    "id": "BK-001",
    "user_email": "student@bstu.by",
    "auditorium_id": "A407",
    "start_time": "2026-05-20T14:00:00",
    "end_time": "2026-05-20T15:30:00",
    "status": "confirmed",
    "purpose": "Лекция по ПИС",
    "created_at": "2026-05-19T10:30:00"
}
4. Query Handlers
Созданные обработчики запросов:

GetBookingHandler - получение брони по ID

Репозиторий: BookingRepository

Возвращает: dict (BookingDto)

Файл: application/query/handlers/get_booking_handler.py

GetAvailableSlotsHandler - получение свободных слотов

Репозиторий: SlotRepository

Возвращает: list[dict]

Файл: application/query/handlers/get_available_slots_handler.py

Пример кода:
class GetBookingHandler:
    def __init__(self, booking_repository):
        self._booking_repo = booking_repository
    
    def handle(self, query: GetBookingQuery) -> dict:
        booking = self._booking_repo.find_by_id(query.booking_id)
        
        if not booking:
            return None
        
        return {
            "id": booking.id,
            "user_email": booking._user_email.email,
            "auditorium_id": booking._auditorium_id,
            "start_time": booking._time_interval.start_time.isoformat(),
            "end_time": booking._time_interval.end_time.isoformat(),
            "status": booking.status.value,
            "purpose": booking._purpose,
            "created_at": booking._created_at.isoformat()
        }
  ### 5. Application Service (Фасад)

**Реализованный сервис:** `BookingService`

**Методы:**

```markdown
| Метод | Тип | Возвращает |
|-------|-----|------------|
| `create_booking(command)` | Command | booking_id (str) |
| `cancel_booking(command)` | Command | bool |
| `get_booking(query)` | Query | BookingDto (dict) |
| `get_available_slots(query)` | Query | list[dict] |
```

**Пример кода:**

```python
# application/service/booking_service.py
class BookingService:
    """Application Service (Фасад). Делегирует вызовы handlers."""
    
    def __init__(self, create_handler, cancel_handler, get_handler, slots_handler):
        self._create_handler = create_handler
        self._cancel_handler = cancel_handler
        self._get_handler = get_handler
        self._slots_handler = slots_handler
    
    def create_booking(self, command: CreateBookingCommand) -> str:
        return self._create_handler.handle(command)
    
    def cancel_booking(self, command: CancelBookingCommand) -> bool:
        return self._cancel_handler.handle(command)
    
    def get_booking(self, query: GetBookingQuery) -> dict:
        return self._get_handler.handle(query)
    
    def get_available_slots(self, query: GetAvailableSlotsQuery) -> list:
        return self._slots_handler.handle(query)
```

---

### 6. Тестирование

**Юнит-тесты:**

```markdown
| Тест | Что проверяет | Статус |
|------|---------------|--------|
| `test_create_booking_success` | Успешное создание брони, вызов save() | ✅ |
| `test_create_booking_slot_not_available` | Ошибка при недоступном слоте | ✅ |
| `test_create_booking_invalid_email` | Валидация email | ✅ |
| `test_create_booking_past_start_time` | Валидация времени в прошлом | ✅ |
| `test_cancel_booking_success` | Успешная отмена брони | ✅ |
| `test_cancel_booking_not_found` | Ошибка при брони не найдена | ✅ |
| `test_cancel_booking_already_cancelled` | Ошибка при уже отменённой брони | ✅ |
| `test_get_booking_success` | Успешное получение брони | ✅ |
| `test_get_booking_not_found` | Бронь не найдена → None | ✅ |
| `test_get_available_slots_success` | Успешное получение списка слотов | ✅ |
```

**Пример кода тестов:**

```python
# tests/test_create_booking.py
import pytest
from unittest.mock import Mock
from datetime import datetime, timedelta
from application.command.create_booking_command import CreateBookingCommand
from application.command.handlers.create_booking_handler import CreateBookingHandler
from domain.value_objects.user_email import UserEmail
from domain.value_objects.time_interval import TimeInterval
from domain.models.booking import Booking
from domain.exceptions.domain_exception import DomainException

class TestCreateBookingHandler:
    def setup_method(self):
        self.booking_repo = Mock()
        self.slot_repo = Mock()
        self.notification = Mock()
        self.handler = CreateBookingHandler(
            self.booking_repo, self.slot_repo, self.notification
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
        self.slot_repo.find_free_slots_by_auditorium.return_value = [mock_slot]
        
        booking_id = self.handler.handle(command)
        
        assert booking_id.startswith("BK-")
        self.booking_repo.save.assert_called_once()
        self.slot_repo.lock_slot.assert_called_once()
        self.notification.send_booking_confirmed.assert_called_once()
    
    def test_create_booking_slot_not_available(self):
        start = datetime.now() + timedelta(days=1, hours=10)
        end = start + timedelta(hours=1, minutes=30)
        command = CreateBookingCommand(
            user_email="student@bstu.by",
            auditorium_id="A407",
            start_time=start,
            end_time=end
        )
        
        self.slot_repo.find_free_slots_by_auditorium.return_value = []
        
        with pytest.raises(DomainException) as exc:
            self.handler.handle(command)
        
        assert "Слот уже занят" in str(exc.value)
    
    def test_create_booking_invalid_email(self):
        start = datetime.now() + timedelta(days=1, hours=10)
        end = start + timedelta(hours=1, minutes=30)
        
        with pytest.raises(ValueError):
            command = CreateBookingCommand(
                user_email="invalid",
                auditorium_id="A407",
                start_time=start,
                end_time=end
            )
    
    def test_create_booking_past_start_time(self):
        start = datetime.now() - timedelta(hours=1)
        end = start + timedelta(hours=1, minutes=30)
        
        with pytest.raises(ValueError):
            command = CreateBookingCommand(
                user_email="student@bstu.by",
                auditorium_id="A407",
                start_time=start,
                end_time=end
            )


# tests/test_cancel_booking.py
class TestCancelBookingHandler:
    def setup_method(self):
        self.booking_repo = Mock()
        self.notification = Mock()
        self.handler = CancelBookingHandler(self.booking_repo, self.notification)
    
    def test_cancel_booking_success(self):
        booking = Mock()
        booking.status.value = "confirmed"
        self.booking_repo.find_by_id.return_value = booking
        
        from application.command.cancel_booking_command import CancelBookingCommand
        command = CancelBookingCommand(booking_id="BK-001", reason="передумал")
        
        result = self.handler.handle(command)
        
        assert result is True
        booking.cancel.assert_called_once_with("передумал")
        self.booking_repo.save.assert_called_once()
        self.notification.send_booking_cancelled.assert_called_once()
    
    def test_cancel_booking_not_found(self):
        self.booking_repo.find_by_id.return_value = None
        
        from application.command.cancel_booking_command import CancelBookingCommand
        command = CancelBookingCommand(booking_id="BK-999", reason="передумал")
        
        with pytest.raises(DomainException) as exc:
            self.handler.handle(command)
        
        assert "не найдена" in str(exc.value)


# tests/test_queries.py
class TestGetBookingHandler:
    def setup_method(self):
        self.booking_repo = Mock()
        self.handler = GetBookingHandler(self.booking_repo)
    
    def test_get_booking_success(self):
        mock_booking = Mock()
        mock_booking.id = "BK-001"
        mock_booking._user_email.email = "student@bstu.by"
        mock_booking._auditorium_id = "A407"
        mock_booking._time_interval.start_time = datetime.now()
        mock_booking._time_interval.end_time = datetime.now()
        mock_booking.status.value = "confirmed"
        mock_booking._purpose = "Лекция"
        mock_booking._created_at = datetime.now()
        
        self.booking_repo.find_by_id.return_value = mock_booking
        
        from application.query.get_booking_query import GetBookingQuery
        query = GetBookingQuery(booking_id="BK-001")
        
        result = self.handler.handle(query)
        
        assert result["id"] == "BK-001"
        assert result["user_email"] == "student@bstu.by"
        assert result["auditorium_id"] == "A407"
        assert result["status"] == "confirmed"
    
    def test_get_booking_not_found(self):
        self.booking_repo.find_by_id.return_value = None
        
        from application.query.get_booking_query import GetBookingQuery
        query = GetBookingQuery(booking_id="BK-999")
        
        result = self.handler.handle(query)
        
        assert result is None
```

---

## Таблица критериев оценки

```markdown
| Критерий | Баллы | Выполнено |
|----------|-------|-----------|
| Команды (DTOs): иммутабельность, валидация примитивов | 15 | ✅ |
| Command Handlers: транзакции, события, сохранение | 25 | ✅ |
| Запросы (DTOs): read-модели без побочных эффектов | 10 | ✅ |
| Query Handlers: преобразование домена в DTO | 15 | ✅ |
| Application Service (фасад): делегирование | 20 | ✅ |
| Юнит-тесты handlers: mocker, события | 10 | ✅ |
| Качество документации | 5 | ✅ |
| **ИТОГО** | **100** | |
```

---

## Бонусы

```markdown
| Бонус | Баллы | Выполнено |
|-------|-------|-----------|
| REST API контроллер (HTTP endpoints) | +5 | ❌ |
| Bean Validation (@NotBlank, @Valid) | +4 | ❌ |
| Exception Handling (глобальный обработчик) | +3 | ❌ |
| OpenAPI документация (Swagger) | +3 | ❌ |

**ИТОГО бонусов:** 0 / 15
```

---

## Контрольные вопросы

```markdown
**1. В чём разница между Command и Query?**

Command изменяет состояние системы (create, update, delete), возвращает ID или void. Query только читает данные, возвращает DTO и не имеет побочных эффектов.

**2. Почему Command Handler возвращает только ID, а не весь объект?**

Чтобы избежать утечки доменной модели наружу и соблюдать принцип CQRS. Клиент должен делать отдельный GET-запрос для получения данных.

**3. Где должна выполняться валидация: в команде, обработчике или доменной модели?**

- Примитивы (не пусто, формат) — в команде/обработчике
- Бизнес-правила (инварианты) — в доменной модели

**4. Можно ли вызывать Query из Command Handler?**

Технически можно, но не рекомендуется, так как нарушает разделение CQRS. Лучше загружать данные через Repository.

**5. Зачем разделять Request DTO (от клиента) и Command (внутренний)?**

Разделение позволяет независимо менять API (HTTP, gRPC) и внутреннюю бизнес-логику. Request DTO зависит от формата API, Command — от домена.
```

---

## Структура проекта

```markdown
lab-04/
├── Report.md
├── application/
│   ├── command/
│   │   ├── create_booking_command.py
│   │   ├── cancel_booking_command.py
│   │   └── handlers/
│   │       ├── create_booking_handler.py
│   │       └── cancel_booking_handler.py
│   ├── query/
│   │   ├── get_booking_query.py
│   │   ├── get_available_slots_query.py
│   │   └── handlers/
│   │       ├── get_booking_handler.py
│   │       └── get_available_slots_handler.py
│   └── service/
│       └── booking_service.py
└── tests/
    ├── test_create_booking.py
    ├── test_cancel_booking.py
    └── test_queries.py
```

---

## Вывод

В ходе лабораторной работы реализован прикладной слой для сервиса бронирования аудиторий "Не занято?" с разделением на команды и запросы (CQRS).

**Что реализовано:**
- Команды `CreateBookingCommand` и `CancelBookingCommand` с валидацией примитивов
- Обработчики `CreateBookingHandler` и `CancelBookingHandler`
- Запросы `GetBookingQuery` и `GetAvailableSlotsQuery`
- Обработчики `GetBookingHandler` и `GetAvailableSlotsHandler`
- Фасад `BookingService`, делегирующий вызовы handlers
- Юнит-тесты (10 тестов)

**Результат:** Application Layer полностью изолирован от внешних деталей, команды и запросы разделены.

---

**Дата выполнения:** 19.05.2026

**Оценка:** _____________

**Подпись преподавателя:** _____________    