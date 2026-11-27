# EntregaSOA
Trabajo final de Sistemas Operativos Avanzados, enunciado 5: **gestión de inventario distribuido con Docker y MongoDB**.

4 nodos independientes (cada uno en su contenedor) comparten una única base de datos MongoDB y se orquestan con Docker Compose.

```
 ┌──────────┬──────────┬──────────┬──────────┐
 │  Nodo 1  │  Nodo 2  │  Nodo 3  │  Nodo 4  │
 │   Alta   │  Stock   │ Consulta │ Listado  │
 │  :8001   │  :8002   │  :8003   │  :8004   │
 └────┬─────┴────┬─────┴────┬─────┴────┬─────┘
      └──────────┴────┬─────┴──────────┘
                ┌─────▼─────┐
                │  MongoDB  │  :27017  (volumen mongo_data)
                └───────────┘
```

| Nodo | Carpeta | Puerto | Estado |
|---|---|---|---|
| 1 · Alta de productos | `nodo1-alta/` | 8001 | ✅ Implementado |
| 2 · Actualización de stock | `nodo2-stock/` | 8002 | ⏳ Plantilla |
| 3 · Consulta individual | `nodo3-consulta/` | 8003 | ⏳ Plantilla |
| 4 · Listado general | `nodo4-listado/` | 8004 | ⏳ Plantilla |

Los nodos 2, 3 y 4 son plantillas que ya se conectan a Mongo y responden en `/health`, para que `docker compose up` funcione desde el principio. Cada responsable completa el `app.py` de su carpeta tomando como ejemplo `nodo1-alta/app.py`.

## Requisitos
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (incluye Docker Compose)
- Git
- Python 3 (solo para lanzar los scripts de `pruebas/`)

## Arrancar el sistema
```bash
docker compose up --build        # arranca Mongo + los 4 nodos (añade -d para segundo plano)
docker compose ps                # ver el estado de los contenedores
docker compose logs -f nodo1-alta  # ver los logs de un nodo
docker compose down              # parar (los datos SE CONSERVAN en el volumen)
docker compose down -v           # parar y BORRAR los datos (¡cuidado!)
```

Cada nodo tiene documentación interactiva (Swagger) en `http://localhost:800X/docs`.

## Nodo 1 · Alta de productos

`POST http://localhost:8001/productos`
```json
{ "id": "12345", "nombre": "Producto A", "cantidad": 100, "precio": 25.50 }
```

| Caso | Respuesta |
|---|---|
| Producto válido | `201 Created` |
| `id` ya existe | `409 Conflict` |
| `precio` o `cantidad` negativos, campo vacío o ausente | `422 Unprocessable Entity` |
| Mongo no disponible | `503 Service Unavailable` |

**Cómo se garantiza que el id no se repite:** hay un **índice único** sobre `id` en MongoDB (creado en `mongo-init/01-init.js` y asegurado también al arrancar el nodo). El nodo no busca primero y luego inserta, porque dos altas simultáneas podrían pasar ambas la búsqueda. Inserta directamente y es MongoDB quien rechaza el duplicado de forma atómica (`DuplicateKeyError` → 409).

Ejemplo con curl:
```bash
curl -X POST http://localhost:8001/productos -H "Content-Type: application/json" \
     -d '{"id":"12345","nombre":"Producto A","cantidad":100,"precio":25.50}'
```

Pruebas automáticas (casos válidos, errores y 10 altas concurrentes del mismo id):
```bash
python pruebas/test_nodo1.py
```

## Persistencia
Los datos se guardan en el volumen con nombre `mongo_data`. Para demostrarlo:
```bash
docker compose down      # sin -v
docker compose up -d
# los productos siguen ahí
```

## Ver la base de datos
Con **MongoDB Compass**, conectar a `mongodb://localhost:27017`, base de datos `inventario`, colección `productos`. También se puede usar la terminal:
```bash
docker exec -it inventario-mongo mongosh inventario --eval "db.productos.find()"
```

## Forma de trabajar con Git
1. `git pull` antes de empezar.
2. Trabajar en una rama propia: `git checkout -b nodoX-nombre`.
3. Hacer commit y push de esa rama y abrir un Pull Request hacia `main`.
4. Solo se toca la carpeta del nodo propio. Los cambios en `docker-compose.yml` se avisan al grupo.
