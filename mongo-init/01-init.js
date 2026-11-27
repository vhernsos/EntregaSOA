// Se ejecuta automáticamente SOLO la primera vez que arranca Mongo (volumen vacío).
// Crea la base de datos "inventario", la colección "productos" y un índice único
// sobre "id" para que MongoDB rechace identificadores duplicados incluso ante
// altas concurrentes.
db = db.getSiblingDB("inventario");

db.createCollection("productos");
db.productos.createIndex({ id: 1 }, { unique: true, name: "id_unico" });

print("Inventario inicializado: colección 'productos' con índice único sobre 'id'");
