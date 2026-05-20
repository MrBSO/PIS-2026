import pika
import json
import smtplib
import threading
from email.mime.text import MIMEText
from fastapi import FastAPI

app = FastAPI(title="Notification Service")

def send_email(to: str, subject: str, body: str):
    try:
        msg = MIMEText(body)
        msg['Subject'] = subject
        msg['From'] = "noreply@booking.by"
        msg['To'] = to
        
        print(f"[EMAIL] To: {to}, Subject: {subject}, Body: {body}")
        return True
    except Exception as e:
        print(f"Email failed: {e}")
        return False

def callback(ch, method, properties, body):
    event = json.loads(body)
    event_type = event.get("event_type")
    data = event.get("data")
    
    print(f"Received event: {event_type}")
    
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

def start_consumer():
    try:
        connection = pika.BlockingConnection(pika.ConnectionParameters('rabbitmq'))
        channel = connection.channel()
        channel.queue_declare(queue='notifications', durable=True)
        channel.basic_consume(queue='notifications', on_message_callback=callback, auto_ack=False)
        print("Started consuming notifications")
        channel.start_consuming()
    except Exception as e:
        print(f"Consumer error: {e}")

@app.on_event("startup")
def startup_event():
    thread = threading.Thread(target=start_consumer, daemon=True)
    thread.start()

@app.get("/health")
def health():
    return {"status": "ok"}