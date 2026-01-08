Trabalho 02 — FastAPI, Docker, Kubernetes e RabbitMQ

Disciplina: CKP8677 — Desenvolvimento de Software para Nuvem
Autor: Amarildo Filho

1. Descrição

Este projeto implementa uma aplicação web baseada em FastAPI para gerenciamento de revistas e artigos científicos.
A aplicação utiliza Docker, Docker Compose e Kubernetes, além de mensageria assíncrona com RabbitMQ e um worker consumidor.

Tecnologias utilizadas:

FastAPI

PostgreSQL

MinIO (S3 compatível)

AWS DynamoDB (logs)

RabbitMQ (mensageria)

Worker Python

Docker e Docker Compose

Kubernetes

2. Pré-requisitos

Git

Docker

Docker Compose

(Opcional) Kubernetes habilitado no Docker Desktop

3. Clonar o Repositório
git clone https://github.com/amarildorfilhoufc/trabalho-02-com-kubernetes-rabbit-ckp8677-publico.git
cd trabalho-02-com-kubernetes-rabbit-ckp8677-publico

4. Configuração de Variáveis de Ambiente

As credenciais sensíveis não estão versionadas.

Crie um arquivo .env na raiz do projeto com o conteúdo abaixo:

# PostgreSQL
DB_USER=admin_periodicos
DB_PASSWORD=periodicos123
DB_NAME=periodicos
DB_HOST=postgres
DB_PORT=5432

# MinIO
S3_ACCESS_KEY=minioadmin
S3_SECRET_KEY=minioadmin
S3_BUCKET=bucket-periodicos
S3_ENDPOINT=http://minio:9000

# AWS DynamoDB
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=SUA_ACCESS_KEY
AWS_SECRET_ACCESS_KEY=SUA_SECRET_KEY
DDB_TABLE=Logs


⚠️ O arquivo .env não deve ser enviado ao GitHub.

5. Subir a Aplicação com Docker Compose

Gerar as imagens e iniciar os serviços:

docker compose up -d --build

6. Acessos aos Serviços

Após a inicialização:

Aplicação Web: http://localhost:8001

Swagger (API Docs): http://localhost:8001/docs

RabbitMQ Management: http://localhost:15675

MinIO Console: http://localhost:9201

Credenciais do RabbitMQ:

Usuário: guest

Senha: guest

7. Mensageria com RabbitMQ

Sempre que ocorre uma ação no sistema (criação, edição ou exclusão de revistas e artigos), o backend FastAPI publica um evento no RabbitMQ.

Fila utilizada: fila_logs

Fila durável

Mensagens persistentes

Um worker Python consome essas mensagens de forma assíncrona.

8. Execução com Kubernetes (Pontuação Extra)

O projeto inclui arquivos Kubernetes para execução em cluster local.

Recursos utilizados:

Namespace

Deployments

Services (ClusterIP e NodePort)

ConfigMaps

Secrets

A aplicação pode ser acessada via NodePort após aplicar os manifests.

9. Encerrando os Serviços

Para parar os containers:

docker compose down

10. Observações

As credenciais AWS devem ser configuradas localmente via .env

O projeto pode ser executado totalmente em ambiente local

A execução em VM da AWS é opcional

11. Autor

Amarildo Filho
Disciplina: CKP8677 — Desenvolvimento de Software para Nuvem