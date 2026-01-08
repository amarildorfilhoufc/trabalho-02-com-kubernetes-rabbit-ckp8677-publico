from fastapi import FastAPI, Request, Form, UploadFile, File, Depends
from fastapi.responses import RedirectResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from config import SessionLocal, engine, Base
from models import Revista, Artigo
from aws_config import upload_s3, log_dynamodb, S3_BUCKET, dynamodb, s3
from datetime import datetime
from decimal import Decimal

# 🔹 RabbitMQ
import pika
import json

# Criar tabelas (PostgreSQL)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Sistema de Revistas e Artigos")

# Arquivos estáticos e templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


# ================================
# 📌 Banco de dados
# ================================
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ================================
# 📌 Função auxiliar: buscar logs
# ================================
def listar_logs():
    try:
        table = dynamodb.Table("Logs")
        response = table.scan(Limit=15)
        logs = response.get("Items", [])

        for log in logs:
            ts = log.get("timestamp", "")
            hora = "—"

            try:
                if isinstance(ts, Decimal):
                    ts = int(ts)
                    hora = datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")
                elif isinstance(ts, (int, float)):
                    hora = datetime.fromtimestamp(int(ts)).strftime("%Y-%m-%d %H:%M:%S")
                elif isinstance(ts, str) and ts.isdigit():
                    hora = datetime.fromtimestamp(int(ts)).strftime("%Y-%m-%d %H:%M:%S")
                else:
                    hora = ts
            except Exception:
                hora = str(ts)

            log["hora"] = hora
            log["acao"] = log.get("acao", "—").upper()
            log["detalhes"] = log.get("detalhes", log.get("dados", "—"))

        logs.sort(key=lambda x: x.get("hora", ""), reverse=True)
        return logs

    except Exception as e:
        print("⚠️ Erro ao buscar logs:", e)
        return []


# ================================
# 📌 RabbitMQ — PRODUTOR
# ================================
def send_rabbit_message(evento, dados):
    try:
        connection = pika.BlockingConnection(
            pika.ConnectionParameters(host="rabbitmq")
        )
        channel = connection.channel()

        # 🔒 FILA DURÁVEL
        channel.queue_declare(queue="fila_logs", durable=True)

        mensagem = {
            "evento": evento,
            "dados": dados
        }

        channel.basic_publish(
            exchange="",
            routing_key="fila_logs",
            body=json.dumps(mensagem),
            properties=pika.BasicProperties(
                delivery_mode=2  # 🔒 mensagem persistente
            )
        )

        print("📤 Enviando para RabbitMQ:", mensagem)
        connection.close()

    except Exception as e:
        print("❌ Erro ao enviar mensagem RabbitMQ:", e)


# ================================
# 📌 Página principal
# ================================
@app.get("/", response_class=HTMLResponse)
def index(request: Request, db: Session = Depends(get_db)):
    revistas = db.query(Revista).all()
    artigos = db.query(Artigo).all()
    logs = listar_logs()

    return templates.TemplateResponse(
        "index.html",
        {"request": request, "revistas": revistas, "artigos": artigos, "logs": logs},
    )


# ================================
# 📌 REVISTAS
# ================================
@app.post("/adicionar_revista")
def adicionar_revista(nome: str = Form(...), db: Session = Depends(get_db)):
    nova_revista = Revista(nome=nome)
    db.add(nova_revista)
    db.commit()

    log_dynamodb("CRIAR_REVISTA", nome)

    send_rabbit_message(
        "CRIAR_REVISTA",
        {"nome": nome}
    )

    return RedirectResponse("/", status_code=303)


@app.post("/editar_revista/{revista_id}")
def editar_revista(revista_id: int, nome: str = Form(...), db: Session = Depends(get_db)):
    revista = db.query(Revista).filter(Revista.id == revista_id).first()
    if revista:
        revista.nome = nome
        db.commit()

        log_dynamodb("EDITAR_REVISTA", nome)

        send_rabbit_message(
            "EDITAR_REVISTA",
            {"revista_id": revista_id, "nome": nome}
        )

    return RedirectResponse("/", status_code=303)


@app.get("/excluir_revista/{revista_id}")
def excluir_revista(revista_id: int, db: Session = Depends(get_db)):
    revista = db.query(Revista).filter(Revista.id == revista_id).first()
    if revista:
        log_dynamodb("EXCLUIR_REVISTA", revista_id)

        send_rabbit_message(
            "EXCLUIR_REVISTA",
            {"revista_id": revista_id}
        )

        db.delete(revista)
        db.commit()

    return RedirectResponse("/", status_code=303)


# ================================
# 📌 ARTIGOS
# ================================
@app.post("/adicionar_artigo")
def adicionar_artigo(
    titulo: str = Form(...),
    autor: str = Form(...),
    resumo: str = Form(...),
    revista_id: int = Form(...),
    arquivo: UploadFile = File(None),
    db: Session = Depends(get_db),
):
    artigo = Artigo(
        titulo=titulo, autor=autor, resumo=resumo, revista_id=revista_id
    )
    db.add(artigo)
    db.commit()
    db.refresh(artigo)

    if arquivo:
        key = f"artigos/{artigo.id}/{arquivo.filename}"
        upload_s3(arquivo.file, key)

        log_dynamodb("UPLOAD_ARQUIVO", f"{arquivo.filename} -> {S3_BUCKET}/{key}")

    log_dynamodb("CRIAR_ARTIGO", titulo)

    send_rabbit_message(
        "CRIAR_ARTIGO",
        {"titulo": titulo, "autor": autor}
    )

    return RedirectResponse("/", status_code=303)


@app.post("/editar_artigo/{artigo_id}")
def editar_artigo(
    artigo_id: int,
    titulo: str = Form(...),
    autor: str = Form(...),
    resumo: str = Form(...),
    db: Session = Depends(get_db),
):
    artigo = db.query(Artigo).filter(Artigo.id == artigo_id).first()
    if artigo:
        artigo.titulo = titulo
        artigo.autor = autor
        artigo.resumo = resumo
        db.commit()

        log_dynamodb("EDITAR_ARTIGO", artigo_id)

        send_rabbit_message(
            "EDITAR_ARTIGO",
            {"artigo_id": artigo_id}
        )

    return RedirectResponse("/", status_code=303)


@app.get("/excluir_artigo/{artigo_id}")
def excluir_artigo(artigo_id: int, db: Session = Depends(get_db)):
    artigo = db.query(Artigo).filter(Artigo.id == artigo_id).first()
    if artigo:
        prefix = f"artigos/{artigo_id}/"

        try:
            paginator = s3.get_paginator("list_objects_v2")
            for page in paginator.paginate(Bucket=S3_BUCKET, Prefix=prefix):
                contents = page.get("Contents", [])
                if contents:
                    keys = [{"Key": obj["Key"]} for obj in contents]
                    s3.delete_objects(
                        Bucket=S3_BUCKET,
                        Delete={"Objects": keys}
                    )
        except Exception as e:
            print("Erro ao excluir arquivos do MinIO:", e)

        log_dynamodb("EXCLUIR_ARTIGO", artigo_id)

        send_rabbit_message(
            "EXCLUIR_ARTIGO",
            {"artigo_id": artigo_id}
        )

        db.delete(artigo)
        db.commit()

    return RedirectResponse("/", status_code=303)


# ================================
# Execução local
# ================================
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
