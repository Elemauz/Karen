import os
from decimal import Decimal, InvalidOperation

import psycopg
from flask import Flask, jsonify, request
from flask.json.provider import DefaultJSONProvider
from werkzeug.exceptions import HTTPException
from psycopg import errors
from psycopg.rows import dict_row



class JSONProvider(DefaultJSONProvider):
    ensure_ascii = False
    sort_keys = False

    @staticmethod
    def default(o):
        if isinstance(o, Decimal):
            return float(o)
        return DefaultJSONProvider.default(o)


app = Flask(__name__)
app.json = JSONProvider(app)

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/tienda"
)


class ApiError(Exception):
    def __init__(self, mensaje, status=400):
        self.mensaje = mensaje
        self.status = status


def conectar():
    return psycopg.connect(DATABASE_URL, row_factory=dict_row)


@app.errorhandler(ApiError)
def manejar_api_error(e):
    return jsonify({"error": e.mensaje}), e.status


@app.errorhandler(psycopg.OperationalError)
def manejar_bd(e):
    return jsonify({"error": "No se pudo conectar con la base de datos"}), 500


@app.errorhandler(Exception)
def manejar_error(e):
    if isinstance(e, HTTPException):
        return jsonify({"error": e.description}), e.code
    return jsonify({"error": "Error interno del servidor"}), 500


# ---------- validaciones ----------

def obtener_json():
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        raise ApiError("El cuerpo debe ser un JSON válido")
    return datos


def validar_texto(datos, campo):
    valor = datos.get(campo)
    if not isinstance(valor, str) or not valor.strip():
        raise ApiError(f"'{campo}' es obligatorio")
    return valor.strip()


def validar_entero(datos, campo, minimo):
    valor = datos.get(campo)
    if isinstance(valor, bool) or not isinstance(valor, int) or valor < minimo:
        raise ApiError(f"'{campo}' debe ser un entero mayor o igual a {minimo}")
    return valor


def validar_precio(datos):
    valor = datos.get("precio")
    if isinstance(valor, bool) or not isinstance(valor, (int, float, str)):
        raise ApiError("'precio' debe ser un número mayor a 0")
    try:
        precio = Decimal(str(valor))
    except InvalidOperation:
        raise ApiError("'precio' debe ser un número mayor a 0")
    if not precio.is_finite() or precio <= 0 or precio >= Decimal("100000000"):
        raise ApiError("'precio' debe ser un número mayor a 0")
    return precio.quantize(Decimal("0.01"))


def validar_producto(datos):
    return (
        validar_texto(datos, "nombre"),
        validar_entero(datos, "categoria_id", 1),
        validar_precio(datos),
        validar_entero(datos, "stock", 0),
    )


# ---------- categorías ----------

@app.get("/categorias")
def listar_categorias():
    with conectar() as con:
        filas = con.execute("SELECT id, nombre FROM categorias ORDER BY id").fetchall()
    return jsonify(filas)


@app.get("/categorias/<int:id>")
def obtener_categoria(id):
    with conectar() as con:
        fila = con.execute(
            "SELECT id, nombre FROM categorias WHERE id = %s", (id,)
        ).fetchone()
    if not fila:
        raise ApiError("Categoría no encontrada", 404)
    return jsonify(fila)


@app.post("/categorias")
def crear_categoria():
    nombre = validar_texto(obtener_json(), "nombre")
    try:
        with conectar() as con:
            fila = con.execute(
                "INSERT INTO categorias (nombre) VALUES (%s) RETURNING id, nombre",
                (nombre,),
            ).fetchone()
    except errors.UniqueViolation:
        raise ApiError("La categoría ya existe", 409)
    return jsonify(fila), 201


@app.put("/categorias/<int:id>")
def actualizar_categoria(id):
    nombre = validar_texto(obtener_json(), "nombre")
    try:
        with conectar() as con:
            fila = con.execute(
                "UPDATE categorias SET nombre = %s WHERE id = %s RETURNING id, nombre",
                (nombre, id),
            ).fetchone()
    except errors.UniqueViolation:
        raise ApiError("La categoría ya existe", 409)
    if not fila:
        raise ApiError("Categoría no encontrada", 404)
    return jsonify(fila)


@app.delete("/categorias/<int:id>")
def eliminar_categoria(id):
    try:
        with conectar() as con:
            cur = con.execute("DELETE FROM categorias WHERE id = %s", (id,))
            if cur.rowcount == 0:
                raise ApiError("Categoría no encontrada", 404)
    except errors.ForeignKeyViolation:
        raise ApiError("No se puede eliminar: la categoría tiene productos", 409)
    return jsonify({"mensaje": "Categoría eliminada"})


# ---------- productos ----------

SELECT_PRODUCTO = """
    SELECT p.id, p.nombre, p.categoria_id, c.nombre AS categoria, p.precio, p.stock
    FROM productos p JOIN categorias c ON c.id = p.categoria_id
"""


@app.get("/productos")
def listar_productos():
    with conectar() as con:
        filas = con.execute(SELECT_PRODUCTO + " ORDER BY p.id").fetchall()
    return jsonify(filas)


@app.get("/productos/<int:id>")
def obtener_producto(id):
    with conectar() as con:
        fila = con.execute(SELECT_PRODUCTO + " WHERE p.id = %s", (id,)).fetchone()
    if not fila:
        raise ApiError("Producto no encontrado", 404)
    return jsonify(fila)


@app.post("/productos")
def crear_producto():
    nombre, categoria_id, precio, stock = validar_producto(obtener_json())
    try:
        with conectar() as con:
            nuevo = con.execute(
                "INSERT INTO productos (nombre, categoria_id, precio, stock) "
                "VALUES (%s, %s, %s, %s) RETURNING id",
                (nombre, categoria_id, precio, stock),
            ).fetchone()
            fila = con.execute(
                SELECT_PRODUCTO + " WHERE p.id = %s", (nuevo["id"],)
            ).fetchone()
    except errors.ForeignKeyViolation:
        raise ApiError("La categoría no existe", 400)
    return jsonify(fila), 201


@app.put("/productos/<int:id>")
def actualizar_producto(id):
    nombre, categoria_id, precio, stock = validar_producto(obtener_json())
    try:
        with conectar() as con:
            cur = con.execute(
                "UPDATE productos SET nombre = %s, categoria_id = %s, precio = %s, "
                "stock = %s WHERE id = %s",
                (nombre, categoria_id, precio, stock, id),
            )
            if cur.rowcount == 0:
                raise ApiError("Producto no encontrado", 404)
            fila = con.execute(SELECT_PRODUCTO + " WHERE p.id = %s", (id,)).fetchone()
    except errors.ForeignKeyViolation:
        raise ApiError("La categoría no existe", 400)
    return jsonify(fila)


@app.delete("/productos/<int:id>")
def eliminar_producto(id):
    try:
        with conectar() as con:
            cur = con.execute("DELETE FROM productos WHERE id = %s", (id,))
            if cur.rowcount == 0:
                raise ApiError("Producto no encontrado", 404)
    except errors.ForeignKeyViolation:
        raise ApiError("No se puede eliminar: el producto tiene ventas registradas", 409)
    return jsonify({"mensaje": "Producto eliminado"})


# ---------- ventas ----------

def obtener_venta(con, id):
    venta = con.execute(
        "SELECT id, fecha, total FROM ventas WHERE id = %s", (id,)
    ).fetchone()
    if not venta:
        return None
    venta["detalle"] = con.execute(
        "SELECT d.producto_id, p.nombre AS producto, d.cantidad, "
        "d.precio_unitario, d.subtotal "
        "FROM detalle_ventas d JOIN productos p ON p.id = d.producto_id "
        "WHERE d.venta_id = %s ORDER BY d.id",
        (id,),
    ).fetchall()
    return venta


@app.post("/ventas")
def registrar_venta():
    items = obtener_json().get("items")
    if not isinstance(items, list) or not items:
        raise ApiError("'items' debe ser una lista con al menos un producto")

    # Une productos repetidos sumando sus cantidades
    cantidades = {}
    for item in items:
        if not isinstance(item, dict):
            raise ApiError("Cada item debe ser un objeto con 'producto_id' y 'cantidad'")
        producto_id = validar_entero(item, "producto_id", 1)
        cantidad = validar_entero(item, "cantidad", 1)
        cantidades[producto_id] = cantidades.get(producto_id, 0) + cantidad

    with conectar() as con:  # una sola transacción: o se guarda todo o nada
        total = Decimal("0")
        detalle = []
        for producto_id in sorted(cantidades):
            cantidad = cantidades[producto_id]
            producto = con.execute(
                "SELECT nombre, precio, stock FROM productos WHERE id = %s FOR UPDATE",
                (producto_id,),
            ).fetchone()
            if not producto:
                raise ApiError(f"El producto {producto_id} no existe", 404)
            if producto["stock"] < cantidad:
                raise ApiError(
                    f"Stock insuficiente para '{producto['nombre']}' "
                    f"(disponible: {producto['stock']})",
                    409,
                )
            subtotal = producto["precio"] * cantidad
            total += subtotal
            detalle.append((producto_id, cantidad, producto["precio"], subtotal))

        venta = con.execute(
            "INSERT INTO ventas (total) VALUES (%s) RETURNING id", (total,)
        ).fetchone()
        for producto_id, cantidad, precio, subtotal in detalle:
            con.execute(
                "INSERT INTO detalle_ventas "
                "(venta_id, producto_id, cantidad, precio_unitario, subtotal) "
                "VALUES (%s, %s, %s, %s, %s)",
                (venta["id"], producto_id, cantidad, precio, subtotal),
            )
            con.execute(
                "UPDATE productos SET stock = stock - %s WHERE id = %s",
                (cantidad, producto_id),
            )
        resultado = obtener_venta(con, venta["id"])
    return jsonify(resultado), 201


@app.get("/ventas")
def listar_ventas():
    with conectar() as con:
        filas = con.execute(
            "SELECT id, fecha, total FROM ventas ORDER BY id"
        ).fetchall()
    return jsonify(filas)


@app.get("/ventas/<int:id>")
def detalle_venta(id):
    with conectar() as con:
        venta = obtener_venta(con, id)
    if not venta:
        raise ApiError("Venta no encontrada", 404)
    return jsonify(venta)


if __name__ == "__main__":
    app.run(debug=True)
