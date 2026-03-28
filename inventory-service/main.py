import pika
import json
import time

estoque_db = {
    "prod_123": 100,
    "prod_456": 50
}

def process_inventory(ch, method, properties, body):
    event_data = json.loads(body)
    order_id = event_data['order_id']
    product_id = event_data['product_id']
    quantity = event_data['quantity']
    payment_status = event_data['payment_status']
    
    print(f"\n[Inventory Service] Recebido resultado de pagamento para o pedido: {order_id}")
    
    if payment_status == "APPROVED":
        print(f"[Inventory Service] Pagamento aprovado. Verificando estoque para {product_id}...")
        estoque_atual = estoque_db.get(product_id, 0)
        
        if estoque_atual >= quantity:
            estoque_db[product_id] -= quantity
            print(f"[Inventory Service] SUCESSO: Estoque reservado. Novo saldo de {product_id}: {estoque_db[product_id]}")
        else:
            print(f"[Inventory Service] FALHA: Estoque insuficiente para {product_id}. Saldo atual: {estoque_atual}")
    else:
        print(f"[Inventory Service] Pagamento falhou. Nenhuma ação no estoque necessária.")
    
    ch.basic_ack(delivery_tag=method.delivery_tag)

def start_consuming():
    while True:
        try:
            credentials = pika.PlainCredentials('admin', 'admin123')
            parameters = pika.ConnectionParameters('localhost', 5672, '/', credentials)
            connection = pika.BlockingConnection(parameters)
            channel = connection.channel()
            break
        except pika.exceptions.AMQPConnectionError:
            print("[Inventory Service] Aguardando RabbitMQ iniciar...")
            time.sleep(5)
            
    channel.queue_declare(queue='payment_result_queue', durable=True)
    channel.basic_consume(queue='payment_result_queue', on_message_callback=process_inventory)
    
    print('[*] [Inventory Service] Aguardando eventos na fila "payment_result_queue". Para sair pressione CTRL+C')
    channel.start_consuming()

if __name__ == '__main__':
    start_consuming()