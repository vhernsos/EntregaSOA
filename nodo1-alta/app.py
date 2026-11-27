"""
Nodo 1 - Alta de productos.

Inserta productos nuevos en el inventario compartido (MongoDB) validando que:
  - el identificador no exista previamente (índice único en MongoDB -> 409 Conflict)
  - el precio y la cantidad sean valores no negativos (validación Pydantic -> 422)

Endpoints:
  POST /productos   -> alta de un producto
  GET  /health      -> comprobación de estado del nodo y de la conexión con Mongo
"""
import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator
from pymongo import ASCENDING, MongoClient
from pymongo.errors import DuplicateKeyError, PyMongoError

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB = os.getenv("MONGO_DB", "inventario")
NODO_ID = os.getenv("NODO_ID", "nodo1-alta")

logging.basicConfig(level=logging.INFO, format=f"%(asctime)s [{NODO_ID}] %(levelname)s %(message)s")
log = logging.getLogger(NODO_ID)

client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
productos = client[MONGO_DB]["productos"]

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Al arrancar: asegura el índice único. Idempotente: si ya existe (creado por mongo-init) no hace nada.
    productos.create_index([("id", ASCENDING)], unique=True, name="id_unico")
    log.info("Conectado a %s/%s, índice único sobre 'id' asegurado", MONGO_URI, MONGO_DB)
    yield
    client.close()


app = FastAPI(title="Nodo 1 - Alta de productos", version="1.0", lifespan=lifespan)


class Producto(BaseModel):
    id: str = Field(..., min_length=1, description="Identificador único del producto")
    nombre: str = Field(..., min_length=1)
    cantidad: int = Field(..., ge=0, description="Unidades en stock (no negativo)")
    precio: float = Field(..., ge=0, description="Precio unitario (no negativo)")

    @field_validator("id", "nombre")
    @classmethod
    def sin_espacios_vacios(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("no puede estar vacío")
        return v


@app.get("/health")
def health():
    try:
        client.admin.command("ping")
        return {"nodo": NODO_ID, "estado": "ok", "mongo": "ok"}
    except PyMongoError:
        raise HTTPException(status_code=503, detail={"nodo": NODO_ID, "mongo": "no disponible"})


@app.post("/productos", status_code=201)
def alta_producto(p: Producto):
    doc = p.model_dump()
    doc["creado_en"] = datetime.now(timezone.utc).isoformat()
    doc["creado_por"] = NODO_ID
    try:
        # insert_one + índice único = la comprobación de duplicado es atómica en MongoDB,
        # sin la condición de carrera de "buscar primero y luego insertar".
        productos.insert_one(doc)
    except DuplicateKeyError:
        log.warning("Alta rechazada: id '%s' ya existe", p.id)
        raise HTTPException(status_code=409, detail=f"Ya existe un producto con id '{p.id}'")
    except PyMongoError as e:
        log.error("Error de base de datos: %s", e)
        raise HTTPException(status_code=503, detail="Base de datos no disponible")

    doc.pop("_id", None)
    log.info("Producto dado de alta: %s", doc)
    return {"mensaje": "Producto creado", "producto": doc}
