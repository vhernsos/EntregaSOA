"""
Pruebas del Nodo 1 (Alta de productos) contra el sistema levantado con Docker Compose.

Uso (con "docker compose up" en marcha):
    python pruebas/test_nodo1.py
    python pruebas/test_nodo1.py http://localhost:8001   # URL alternativa

Solo usa la librería estándar de Python (no hace falta instalar nada).
"""
import json
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8001"
SUFIJO = str(int(time.time()))  # ids únicos en cada ejecución (los datos persisten entre pruebas)


def post(producto):
    req = urllib.request.Request(
        f"{URL}/productos",
        data=json.dumps(producto).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


fallos = 0


def comprobar(nombre, obtenido, esperado):
    global fallos
    ok = obtenido == esperado
    fallos += not ok
    print(f"[{'OK ' if ok else 'FALLO'}] {nombre}: esperado {esperado}, obtenido {obtenido}")


base = {"id": f"P-{SUFIJO}", "nombre": "Producto A", "cantidad": 100, "precio": 25.50}

comprobar("Alta válida", post(base)[0], 201)
comprobar("Id duplicado", post(base)[0], 409)
comprobar("Precio negativo", post({**base, "id": f"N1-{SUFIJO}", "precio": -1})[0], 422)
comprobar("Cantidad negativa", post({**base, "id": f"N2-{SUFIJO}", "cantidad": -5})[0], 422)
comprobar("Id vacío", post({**base, "id": "   "})[0], 422)
comprobar("Falta un campo", post({"id": f"N3-{SUFIJO}", "nombre": "X", "precio": 1})[0], 422)
comprobar("Cantidad 0 y precio 0 (permitidos)", post({**base, "id": f"Z-{SUFIJO}", "cantidad": 0, "precio": 0})[0], 201)

# Concurrencia: 10 altas simultáneas con el MISMO id -> solo 1 debe tener éxito.
mismo = {**base, "id": f"C-{SUFIJO}"}
with ThreadPoolExecutor(max_workers=10) as ex:
    codigos = sorted(s for s, _ in ex.map(lambda _: post(mismo), range(10)))
comprobar("10 altas concurrentes del mismo id -> creadas", codigos.count(201), 1)
comprobar("10 altas concurrentes del mismo id -> rechazadas (409)", codigos.count(409), 9)

print(f"\n{'TODAS LAS PRUEBAS PASAN' if fallos == 0 else f'{fallos} PRUEBA(S) FALLIDA(S)'}")
sys.exit(1 if fallos else 0)
