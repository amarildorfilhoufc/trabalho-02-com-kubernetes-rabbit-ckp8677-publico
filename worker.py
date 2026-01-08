import pika
import json
import time

RABBIT_HOST = "rabbitmq"
QUEUE_NAME = "fila_logs"

def callback(ch, method, properties, body):
    try:
        mensagem = json.loads(body)
        print("📥 Mensagem recebida do RabbitMQ:", mensagem)
    except Exception:
        print("📥 Mensagem recebida:", body.decode())

def conectar_rabbitmq():
    while True:
        try:
            print("⏳ Tentando conectar ao RabbitMQ...")
            connection = pika.BlockingConnection(
                pika.ConnectionParameters(
                    host=RABBIT_HOST,
                    heartbeat=600,
                    blocked_connection_timeout=300
                )
            )
            print("✅ Conectado ao RabbitMQ")
            return connection
        except pika.exceptions.AMQPConnectionError:
            print("❌ RabbitMQ ainda não disponível. Tentando novamente em 5s...")
            time.sleep(5)

def main():
    connection = conectar_rabbitmq()
    channel = connection.channel()

    channel.queue_declare(queue=QUEUE_NAME, durable=True)

    channel.basic_consume(
        queue=QUEUE_NAME,
        on_message_callback=callback,
        auto_ack=True
    )

    print("👂 Worker aguardando mensagens do RabbitMQ...")
    channel.start_consuming()

if __name__ == "__main__":
    main()
