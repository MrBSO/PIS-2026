import pika
import json
from datetime import datetime

RABBITMQ_HOST = "rabbitmq"

def publish_event(event_type: str, data: dict):
    try:
        connection = pika.BlockingConnection(pika.ConnectionParameters(RABBITMQ_HOST))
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
        print(f"Event published: {event_type}")
        return True
    except Exception as e:
        print(f"Failed to publish event: {e}")
        return False