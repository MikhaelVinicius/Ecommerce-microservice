import pika
import json
import stripe
import time
import threading
from dotenv import load_dotenv

load_dotenv()

# Busca a chave da variável de ambiente
stripe.api_key = os.getenv("STRIPE_API_KEY") [cite: 183]

def process_payment(ch, method, properties, body):
    event_data = json.loads(body)
    order_id = event_data['order_id']
    
    print(f"\n[Payments Service] Recebido evento para o pedido: {order_id}")

    try:
        print(f"[Payments Service] Contatando API do Stripe para cobrar o pedido {order_id}...")
        
        intent = stripe.PaymentIntent.create(
            amount=5000,
            currency="brl",
            payment_method="pm_card_visa",
            confirm=True,
            automatic_payment_methods={"enabled": True, "allow_redirects": "never"}
        )

        if intent.status == 'succeeded':
            print(f"[Payments Service] Pagamento APROVADO no Stripe para o pedido {order_id}!")
            status_pagamento = "APPROVED"
        else:
            print(f"[Payments Service] Pagamento FALHOU no Stripe para o pedido {order_id}.")
            status_pagamento = "FAILED"

    except stripe.error.CardError as e:
        print(f"[Payments Service] Erro no cartão: {e.user_message}")
        status_pagamento = "FAILED"
    except Exception as e:
        print(f"[Payments Service] Erro inesperado no Stripe: {e}")
        status_pagamento = "FAILED"

    emit_payment_result(order_id, event_data['product_id'], event_data['quantity'], status_pagamento)
    ch.basic_ack(delivery_tag=method.delivery_tag)

def emit_payment_result(order_id, product_id, quantity, status):
    credentials = pika.PlainCredentials('admin', 'admin123')
    parameters = pika.ConnectionParameters('localhost', 5672, '/', credentials)
    connection = pika.BlockingConnection(parameters)
    channel = connection.channel()

    channel.queue_declare(queue='payment_result_queue', durable=True)

    result_event = {
        "order_id": order_id,
        "product_id": product_id,
        "quantity": quantity,
        "payment_status": status
    }

    channel.basic_publish(
        exchange='',
        routing_key='payment_result_queue',
        body=json.dumps(result_event),
        properties=pika.BasicProperties(delivery_mode=2)
    )

    print(f"[Payments Service] Evento de resultado de pagamento ({status}) enviado para a fila.")
    connection.close()

def start_consuming():
    while True:
        try:
            credentials = pika.PlainCredentials('admin', 'admin123')
            parameters = pika.ConnectionParameters('localhost', 5672, '/', credentials)
            connection = pika.BlockingConnection(parameters)
            channel = connection.channel()
            break
        except pika.exceptions.AMQPConnectionError:
            print("[Payments Service] Aguardando RabbitMQ iniciar...")
            time.sleep(5)

    channel.queue_declare(queue='order_created_queue', durable=True)
    channel.basic_consume(queue='order_created_queue', on_message_callback=process_payment)

    print('[*] [Payments Service] Aguardando eventos na fila "order_created_queue". Para sair pressione CTRL+C')
    channel.start_consuming()

if __name__ == '__main__':
    start_consuming()