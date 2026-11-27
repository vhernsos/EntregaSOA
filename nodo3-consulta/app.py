"""
Nodo 3 - Consulta individual - PLANTILLA (pendiente de implementar por su responsable).

Ya está conectado a MongoDB y responde en /health para que "docker compose up"
funcione desde el primer día. Ver nodo1-alta/app.py como ejemplo.
"""
import os

from fastapi import FastAPI, HTTPException
from pymongo import MongoClient
from pymongo.errors import PyMongoError

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB = os.getenv("MONGO_DB", "inventario")
NODO_ID = os.getenv("NODO_ID", "nodo3-consulta")

client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
productos = client[MONGO_DB]["productos"]

app = FastAPI(title="Nodo 3 - Consulta individual", version="0.1")


@app.get("/health")
def health():
    try:
        client.admin.command("ping")
        return {"nodo": NODO_ID, "estado": "ok", "mongo": "ok"}
    except PyMongoError:
        raise HTTPException(status_code=503, detail={"nodo": NODO_ID, "mongo": "no disponible"})


# TODO: GET /productos/{id} -> 200 con el producto o 404 si no existe
