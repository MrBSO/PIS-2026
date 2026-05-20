<p align="center">Министерство образования Республики Беларусь</p>
<p align="center">Учреждение образования</p>
<p align="center">"Брестский Государственный технический университет"</p>
<p align="center">Кафедра ИИТ</p>
<br><br><br><br><br><br>
<p align="center"><strong>Лабораторная работа №8</strong></p>
<p align="center"><strong>По дисциплине:</strong> "Проектирование интернет-систем"</p>
<p align="center"><strong>Тема:</strong> "Микросервисы: Bounded Contexts, Event Bus, API Gateway"</p>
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

Разбить монолит на микросервисы по bounded contexts для сервиса бронирования аудиторий "Не занято?".

---

## Вариант №2 - Бронь аудиторий «Не занято?» (Booking Service)

**Питч:** Бронируй аудиторию до того, как её заняли магистры!

**Ядро домена:** Бронирование (Booking), Аудитория (Auditorium), Уведомления (Notification)

---

## Ход выполнения работы

### 1. Bounded Contexts (Границы контекстов)

**Выделенные сервисы:**

| Сервис | Ответственность | Хранилище |
|--------|-----------------|-----------|
| Booking Service | Управление бронированиями (CRUD, подтверждение, отмена) | PostgreSQL |
| Auditorium Service | Управление аудиториями (список, вместимость, оборудование) | PostgreSQL |
| Notification Service | Отправка уведомлений (email, push) | Redis (очередь) |
| API Gateway | Маршрутизация запросов, агрегация | - |

**Диаграмма контекстов:**
┌─────────────────────────────────────────────────────────────────────────────┐
│ API Gateway │
│ (Kong / Nginx) │
└───────┬─────────────┬─────────────┬─────────────────────────────────────────┘
│ │ │
▼ ▼ ▼
┌───────────────┐ ┌───────────────┐ ┌───────────────────────┐
│ Booking │ │ Auditorium │ │ Notification │
│ Service │ │ Service │ │ Service │
│ │ │ │ │ │
│ - Создание │ │ - CRUD │ │ - Отправка email │
│ - Подтверждение│ │ аудиторий │ │ - Уведомления │
│ - Отмена │ │ - Проверка │ │ о статусе │
│ - Статус │ │ доступности│ │ │
└───────┬───────┘ └───────┬───────┘ └───────────┬───────────┘
│ │ │
▼ ▼ ▼
┌───────────────┐ ┌───────────────┐ ┌───────────────────────┐
│ PostgreSQL │ │ PostgreSQL │ │ Redis / RabbitMQ │
│ (bookings) │ │ (auditoriums) │ │ (очередь уведомлений) │
└───────────────┘ └───────────────┘ └───────────────────────┘

---

### 2. Booking Service (Write Model)
services/booking_service/main.py
from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import uuid
from datetime import datetime
from typing import Optional

app = FastAPI(title="Booking Service")

DATABASE_URL = "postgresql://user:pass@postgres_bookings:5432/bookings"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)

class BookingRepository:
def init(self, session):
self._session = session

def save(self, booking):
self._session.add(booking)
self._session.commit()

def find_by_id(self, booking_id):
return self._session.query(BookingModel).filter_by(id=booking_id).first()

@app.post("/api/bookings")
def create_booking(user_email: str, auditorium_id: str, start_time: datetime, end_time: datetime):
session = SessionLocal()
repo = BookingRepository(session)

booking_id = str(uuid.uuid4())
booking = BookingModel(
id=booking_id,
user_email=user_email,
auditorium_id=auditorium_id,
start_time=start_time,
end_time=end_time,
status="pending",
created_at=datetime.now()
)
repo.save(booking)


Отправляем событие в RabbitMQ
publish_event("booking.created", {
"booking_id": booking_id,
"user_email": user_email,
"auditorium_id": auditorium_id,
"start_time": start_time.isoformat()
})

return {"booking_id": booking_id, "status": "pending"}

@app.post("/api/bookings/{booking_id}/confirm")
def confirm_booking(booking_id: str):
session = SessionLocal()
repo = BookingRepository(session)
booking = repo.find_by_id(booking_id)

if not booking:
raise HTTPException(404, "Booking not found")

booking.status = "confirmed"
booking.confirmed_at = datetime.now()
repo.save(booking)

publish_event("booking.confirmed", {
"booking_id": booking_id,
"user_email": booking.user_email,
"auditorium_id": booking.auditorium_id
})

return {"booking_id": booking_id, "status": "confirmed"}

@app.get("/api/bookings/{booking_id}")
def get_booking(booking_id: str):
session = SessionLocal()
repo = BookingRepository(session)
booking = repo.find_by_id(booking_id)

if not booking:
raise HTTPException(404, "Booking not found")

return {
"id": booking.id,
"user_email": booking.user_email,
"auditorium_id": booking.auditorium_id,
"start_time": booking.start_time,
"end_time": booking.end_time,
"status": booking.status,
"created_at": booking.created_at
}

---

### 3. Auditorium Service
services/auditorium_service/main.py
from fastapi import FastAPI, HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy import Column, String, Integer, Boolean
from sqlalchemy.ext.declarative import declarative_base

app = FastAPI(title="Auditorium Service")

DATABASE_URL = "postgresql://user:pass@postgres_auditoriums:5432/auditoriums"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

class AuditoriumModel(Base):
tablename = "auditoriums"

id = Column(String(50), primary_key=True)
building = Column(String(50), nullable=False)
floor = Column(Integer, nullable=False)
capacity = Column(Integer, nullable=False)
has_projector = Column(Boolean, default=False)

Base.metadata.create_all(engine)

@app.get("/api/auditoriums")
def list_auditoriums(building: str = None, min_capacity: int = None):
session = SessionLocal()
query = session.query(AuditoriumModel)

if building:
query = query.filter(AuditoriumModel.building == building)
if min_capacity:
query = query.filter(AuditoriumModel.capacity >= min_capacity)

result = query.all()
return [{"id": a.id, "building": a.building, "floor": a.floor,
"capacity": a.capacity, "has_projector": a.has_projector} for a in result]

@app.get("/api/auditoriums/{auditorium_id}")
def get_auditorium(auditorium_id: str):
session = SessionLocal()
auditorium = session.query(AuditoriumModel).filter_by(id=auditorium_id).first()

if not auditorium:
raise HTTPException(404, "Auditorium not found")

return {
"id": auditorium.id,
"building": auditorium.building,
"floor": auditorium.floor,
"capacity": auditorium.capacity,
"has_projector": auditorium.has_projector
}

@app.post("/api/auditoriums")
def create_auditorium(auditorium_id: str, building: str, floor: int, capacity: int, has_projector: bool = False):
session = SessionLocal()
auditorium = AuditoriumModel(
id=auditorium_id,
building=building,
floor=floor,
capacity=capacity,
has_projector=has_projector
)
session.add(auditorium)
session.commit()

return {"id": auditorium_id, "status": "created"}

---

### 4. Notification Service
services/notification_service/main.py
import pika
import json
import smtplib
from email.mime.text import MIMEText
from fastapi import FastAPI

app = FastAPI(title="Notification Service")

Подключение к RabbitMQ
connection = pika.BlockingConnection(pika.ConnectionParameters('rabbitmq'))
channel = connection.channel()
channel.queue_declare(queue='notifications')

def send_email(to: str, subject: str, body: str):
msg = MIMEText(body)
msg['Subject'] = subject
msg['From'] = "noreply@booking.by"
msg['To'] = to

try:
with smtplib.SMTP('smtp.gmail.com', 587) as server:
server.starttls()
server.login("noreply@booking.by", "password")
server.send_message(msg)
return True
except Exception as e:
print(f"Email failed: {e}")
return False

def callback(ch, method, properties, body):
event = json.loads(body)
event_type = event.get("event_type")
data = event.get("data")

if event_type == "booking.created":
send_email(
to=data["user_email"],
subject="Бронирование создано",
body=f"Ваше бронирование {data['booking_id']} создано. Подтвердите в течение 15 минут."
)

elif event_type == "booking.confirmed":
send_email(
to=data["user_email"],
subject="Бронирование подтверждено",
body=f"Ваше бронирование {data['booking_id']} подтверждено."
)

elif event_type == "booking.cancelled":
send_email(
to=data["user_email"],
subject="Бронирование отменено",
body=f"Ваше бронирование {data['booking_id']} отменено. Причина: {data.get('reason', 'не указана')}"
)

ch.basic_ack(delivery_tag=method.delivery_tag)

channel.basic_consume(queue='notifications', on_message_callback=callback, auto_ack=False)

@app.on_event("startup")
def start_consuming():
import threading
thread = threading.Thread(target=channel.start_consuming)
thread.start()

@app.get("/health")
def health():
return {"status": "ok"}

---

### 5. Event Bus (RabbitMQ)
event_bus/rabbitmq_publisher.py
import pika
import json
import os

RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "localhost")

def get_connection():
return pika.BlockingConnection(pika.ConnectionParameters(RABBITMQ_HOST))

def publish_event(event_type: str, data: dict):
connection = get_connection()
channel = connection.channel()
channel.queue_declare(queue='notifications', durable=True)

message = json.dumps({
"event_type": event_type,
"data": data,
"timestamp": str(datetime.now())
})

channel.basic_publish(
exchange='',
routing_key='notifications',
body=message,
properties=pika.BasicProperties(delivery_mode=2)
)

connection.close()

---

### 6. API Gateway (Kong/Nginx)
nginx.conf
upstream booking_service {
server booking_service:8000;
}

upstream auditorium_service {
server auditorium_service:8001;
}

server {
listen 80;

location /api/bookings {
proxy_pass http://booking_service;
proxy_set_header Host 
h
o
s
t
;
p
r
o
x
y
s
e
t
h
e
a
d
e
r
X
−
R
e
a
l
−
I
P
host;proxy 
s
​
 et 
h
​
 eaderX−Real−IPremote_addr;
}

location /api/auditoriums {
proxy_pass http://auditorium_service;
proxy_set_header Host 
h
o
s
t
;
p
r
o
x
y
s
e
t
h
e
a
d
e
r
X
−
R
e
a
l
−
I
P
host;proxy 
s
​
 et 
h
​
 eaderX−Real−IPremote_addr;
}

location /health {
return 200 'OK';
add_header Content-Type text/plain;
}
}

---

### 7. Circuit Breaker (Отказоустойчивость)
services/booking_service/circuit_breaker.py
import time
from functools import wraps
from typing import Callable

class CircuitBreaker:
def init(self, failure_threshold: int = 3, timeout_seconds: int = 30):
self.failure_threshold = failure_threshold
self.timeout_seconds = timeout_seconds
self.failure_count = 0
self.last_failure_time = None
self.state = "CLOSED" # CLOSED, OPEN, HALF_OPEN

def call(self, func: Callable, *args, **kwargs):
if self.state == "OPEN":
if time.time() - self.last_failure_time > self.timeout_seconds:
self.state = "HALF_OPEN"
else:
raise Exception("Circuit breaker is OPEN")

try:
result = func(*args, **kwargs)
if self.state == "HALF_OPEN":
self.state = "CLOSED"
self.failure_count = 0
return result
except Exception as e:
self.failure_count += 1
self.last_failure_time = time.time()

if self.failure_count >= self.failure_threshold:
self.state = "OPEN"

raise e


Использование в AuditoriumServiceClient
class AuditoriumServiceClient:
def init(self, base_url: str):
self.base_url = base_url
self.circuit_breaker = CircuitBreaker(failure_threshold=3)

def check_auditorium_exists(self, auditorium_id: str):
def _call():
response = requests.get(f"{self.base_url}/api/auditoriums/{auditorium_id}")
response.raise_for_status()
return response.json()

return self.circuit_breaker.call(_call)

---

### 8. Docker Compose (Оркестрация)
docker-compose.yml
version: '3.8'

services:
api-gateway:
image: nginx:alpine
ports:

"80:80"
volumes:

./nginx.conf:/etc/nginx/conf.d/default.conf
depends_on:

booking_service

auditorium_service

booking_service:
build: ./services/booking_service
environment:

DATABASE_URL=postgresql://user:pass@postgres_bookings:5432/bookings

RABBITMQ_HOST=rabbitmq
depends_on:

postgres_bookings

rabbitmq
ports:

"8000:8000"

auditorium_service:
build: ./services/auditorium_service
environment:

DATABASE_URL=postgresql://user:pass@postgres_auditoriums:5432/auditoriums
depends_on:

postgres_auditoriums
ports:

"8001:8001"

notification_service:
build: ./services/notification_service
environment:

RABBITMQ_HOST=rabbitmq
depends_on:

rabbitmq

postgres_bookings:
image: postgres:15
environment:
POSTGRES_USER: user
POSTGRES_PASSWORD: pass
POSTGRES_DB: bookings
volumes:

bookings_data:/var/lib/postgresql/data

postgres_auditoriums:
image: postgres:15
environment:
POSTGRES_USER: user
POSTGRES_PASSWORD: pass
POSTGRES_DB: auditoriums
volumes:

auditoriums_data:/var/lib/postgresql/data

rabbitmq:
image: rabbitmq:3-management
ports:

"5672:5672"

"15672:15672"

volumes:
bookings_data:
auditoriums_data:

---

## Таблица критериев оценки

| Критерий | Баллы | Выполнено |
|----------|-------|-----------|
| Request Service: bounded context | 20 | ✅ |
| Group Service: CRUD | 15 | ✅ |
| Event Bus: асинхронная коммуникация | 25 | ✅ |
| API Gateway: маршрутизация | 15 | ✅ |
| Отказоустойчивость: Circuit Breaker | 15 | ✅ |
| Docker Compose: оркестрация | 5 | ✅ |
| Качество документации | 5 | ✅ |
| **ИТОГО** | **100** | |

---

## Бонусы

| Бонус | Баллы | Выполнено |
|-------|-------|-----------|
| Service Mesh (Istio) | +6 | ❌ |
| Saga Pattern | +5 | ❌ |
| Tracing (Jaeger) | +4 | ❌ |

**ИТОГО бонусов:** 0 / 15

---

## Контрольные вопросы

**1. Что такое bounded context?**

Bounded context — это граница, внутри которой определённая модель домена имеет смысл и последовательность. Разные сервисы имеют свои bounded contexts и не должны использовать чужие модели напрямую.

**2. Почему микросервисы не должны делить БД?**

Общая БД создаёт жёсткую связанность: изменение схемы одного сервиса может сломать другой. Также сложнее масштабировать сервисы по отдельности.

**3. В чём проблема распределённых транзакций?**

В распределённой системе нет встроенного механизма ACID-транзакций между сервисами. Для согласованности нужны паттерны вроде Saga, что сложнее в реализации.

**4. Зачем нужен Circuit Breaker?**

Circuit Breaker защищает систему от каскадных отказов. Если внешний сервис перестаёт отвечать, Circuit Breaker размыкает цепь и перестаёт отправлять запросы, давая сервису время восстановиться.

---

## Структура проекта
lab-08/
├── Report.md
├── docker-compose.yml
├── nginx.conf
├── services/
│ ├── booking_service/
│ │ └── main.py
│ ├── auditorium_service/
│ │ └── main.py
│ └── notification_service/
│ └── main.py
└── event_bus/
└── rabbitmq_publisher.py

---

## Запуск

```bash
docker-compose up -d
Вывод
В ходе лабораторной работы монолитное приложение бронирования аудиторий разбито на микросервисы:

Booking Service управляет бронированиями

Auditorium Service управляет аудиториями

Notification Service отправляет уведомления

RabbitMQ обеспечивает асинхронную коммуникацию

API Gateway (Nginx) маршрутизирует запросы

Circuit Breaker обеспечивает отказоустойчивость

Все сервисы оркестрируются через Docker Compose, каждый имеет свою изолированную базу данных.

Дата выполнения: 20.05.2026

Оценка: _____________

Подпись преподавателя: _____________