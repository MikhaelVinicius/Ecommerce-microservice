from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import pika
import json
import uuid

app = FastAPI(title="Orders Service")


class OrderRequest(BaseModel):
    product_id: str
    quantity: int
    customer_email: str


def get_rabbitmq_connection():
    credentials = pika.PlainCredentials('admin', 'admin123')
    parameters = pika.ConnectionParameters('localhost', 5672, '/', credentials)
    return pika.BlockingConnection(parameters)



@app.post("/api/orders")
async def create_order(order: OrderRequest):
    order_id = str(uuid.uuid4())
    
    print(f"[Orders Service] Pedido {order_id} salvo no banco com status PENDENTE.")

    event_data = {
        "order_id": order_id,
        "product_id": order.product_id,
        "quantity": order.quantity,
        "customer_email": order.customer_email,
        "status": "PENDING"
    }

    try:
        connection = get_rabbitmq_connection()
        channel = connection.channel()
        
        channel.queue_declare(queue='order_created_queue', durable=True)
        
        channel.basic_publish(
            exchange='',
            routing_key='order_created_queue',
            body=json.dumps(event_data),
            properties=pika.BasicProperties(
                delivery_mode=2,
            )
        )
        
        print(f"[Orders Service] Evento 'pedido_criado' enviado para a fila.")
        connection.close()
        
    except Exception as e:
        print(f"Erro ao conectar no RabbitMQ: {e}")
        raise HTTPException(status_code=500, detail="Erro interno ao processar pedido")

    return {"message": "Pedido recebido e em processamento", "order_id": order_id}