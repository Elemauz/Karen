# Estructura del proyecto

Backend de una tienda comercial (abarrotes, limpieza, bebidas, útiles escolares, accesorios y otros). Registra productos y categorías, registra ventas de uno o varios productos, calcula los importes en soles y descuenta el inventario. Usa Python, Flask, PostgreSQL y Psycopg 3, y se prueba con Bruno.

## Cómo ejecutarlo

1. Ejecutar `iniciar_bd.bat` (levanta PostgreSQL en el puerto 5432).
2. Ejecutar la API: `venv\Scripts\python.exe app.py` (queda en `http://127.0.0.1:5000`).
3. Probar con Bruno abriendo la carpeta `bruno` y eligiendo el entorno `local`.
4. Al terminar, ejecutar `detener_bd.bat`.

Ejecutar las pruebas automáticas (con la base iniciada):

```
$env:DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/tienda"
venv\Scripts\python.exe -m unittest discover -s tests
```

La base `tienda` ya está creada con las tablas de `schema.sql`. Usuario `postgres`, contraseña `postgres`.

## Carpetas y archivos

```
karen/
├── app.py
├── schema.sql
├── requirements.txt
├── iniciar_bd.bat
├── detener_bd.bat
├── detalles.docx
├── ESTRUCTURA.md
├── bruno/
├── tests/
├── postgresql/
└── venv/
```

### Archivos de la raíz

| Archivo | Descripción |
|---|---|
| `app.py` | La API completa (Flask + Psycopg 3). Contiene la conexión a la base, las validaciones, el manejo de errores en JSON y los endpoints de categorías, productos y ventas. |
| `schema.sql` | Script SQL que crea las tablas: `categorias`, `productos`, `ventas` y `detalle_ventas`. |
| `requirements.txt` | Dependencias de Python: `Flask` y `psycopg[binary]`. |
| `iniciar_bd.bat` | Inicia el PostgreSQL incluido en el proyecto. |
| `detener_bd.bat` | Detiene el PostgreSQL incluido en el proyecto. |
| `detalles.docx` | Enunciado del proyecto. |
| `ESTRUCTURA.md` | Este documento. |

### Endpoints de `app.py`

| Recurso | Endpoints |
|---|---|
| Categorías | `GET /categorias`, `GET /categorias/<id>`, `POST /categorias`, `PUT /categorias/<id>`, `DELETE /categorias/<id>` |
| Productos | `GET /productos`, `GET /productos/<id>`, `POST /productos`, `PUT /productos/<id>`, `DELETE /productos/<id>` |
| Ventas | `POST /ventas` (cuerpo: `{"items": [{"producto_id": 1, "cantidad": 2}]}`), `GET /ventas`, `GET /ventas/<id>` |

Reglas principales: el precio se toma de la base al momento de la venta; el subtotal es precio × cantidad y el total es la suma de subtotales; el stock se descuenta en la misma transacción; si algo falla (producto inexistente o stock insuficiente) no se guarda nada. Los errores se devuelven como `{"error": "mensaje"}`.

### Tablas de `schema.sql`

| Tabla | Contenido |
|---|---|
| `categorias` | `id`, `nombre` (único). |
| `productos` | `id`, `nombre`, `categoria_id`, `precio` (> 0), `stock` (≥ 0). |
| `ventas` | `id`, `fecha`, `total`. |
| `detalle_ventas` | `id`, `venta_id`, `producto_id`, `cantidad`, `precio_unitario`, `subtotal`. |

### `bruno/`

Colección de Bruno para probar la API.

| Archivo | Descripción |
|---|---|
| `bruno.json` | Definición de la colección. |
| `environments/local.bru` | Entorno `local` con la variable `baseUrl` (`http://127.0.0.1:5000`). |
| `01` a `04-*.bru` | Crear, listar, actualizar y eliminar categoría. |
| `05` a `09-*.bru` | Crear, listar, obtener, actualizar y eliminar producto. |
| `10-registrar-venta.bru` | Registra una venta con dos productos. |
| `11-listar-ventas.bru`, `12-detalle-venta.bru` | Consulta de ventas. |
| `13-venta-stock-insuficiente.bru` | Prueba el error por stock insuficiente. |

Las peticiones usan ids fijos (1, 2); ajústalos si tus registros tienen otros ids.

### `tests/`

| Archivo | Descripción |
|---|---|
| `test_validaciones.py` | Pruebas de validaciones y errores; no necesitan la base de datos. |
| `test_integracion.py` | Pruebas contra PostgreSQL: CRUD, cálculo de importes, descuento de stock y reversión de ventas fallidas. Solo corre si existe la variable `DATABASE_URL`, y **vacía las tablas** de esa base. |

### `postgresql/`

PostgreSQL 16.4 portable incluido en el proyecto (no requiere instalación).

| Carpeta | Descripción |
|---|---|
| `bin/` | Ejecutables (`pg_ctl`, `psql`, `createdb`, etc.). |
| `lib/`, `share/` | Librerías y archivos de soporte del servidor. |
| `data/` | Datos de la base (clúster ya inicializado con la base `tienda`). No se debe editar a mano. |

### `venv/`

Entorno virtual de Python con Flask y Psycopg 3 instalados. Se puede recrear con `python -m venv venv` y `venv\Scripts\pip install -r requirements.txt`.
