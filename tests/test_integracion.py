import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app as tienda  # noqa: E402


@unittest.skipUnless(
    os.environ.get("DATABASE_URL"),
    "Defina DATABASE_URL de una base de PRUEBA (se vacían sus tablas)",
)
class TestIntegracion(unittest.TestCase):
    def setUp(self):
        with tienda.conectar() as con:
            con.execute(
                "TRUNCATE detalle_ventas, ventas, productos, categorias RESTART IDENTITY"
            )
        self.c = tienda.app.test_client()

    def categoria(self, nombre="Abarrotes"):
        return self.c.post("/categorias", json={"nombre": nombre}).get_json()["id"]

    def producto(self, cat, nombre="Arroz", precio=4.50, stock=10):
        r = self.c.post(
            "/productos",
            json={"nombre": nombre, "categoria_id": cat, "precio": precio, "stock": stock},
        )
        self.assertEqual(r.status_code, 201, r.get_data(as_text=True))
        return r.get_json()["id"]

    def test_crud_categorias(self):
        r = self.c.post("/categorias", json={"nombre": "Bebidas"})
        self.assertEqual(r.status_code, 201)
        cid = r.get_json()["id"]
        self.assertEqual(
            self.c.post("/categorias", json={"nombre": "Bebidas"}).status_code, 409
        )
        self.assertEqual(self.c.get(f"/categorias/{cid}").get_json()["nombre"], "Bebidas")
        r = self.c.put(f"/categorias/{cid}", json={"nombre": "Gaseosas"})
        self.assertEqual(r.get_json()["nombre"], "Gaseosas")
        self.assertEqual(self.c.put("/categorias/999", json={"nombre": "x"}).status_code, 404)
        self.assertEqual(len(self.c.get("/categorias").get_json()), 1)
        self.assertEqual(self.c.delete(f"/categorias/{cid}").status_code, 200)
        self.assertEqual(self.c.get(f"/categorias/{cid}").status_code, 404)
        self.assertEqual(self.c.delete(f"/categorias/{cid}").status_code, 404)

    def test_categoria_con_productos_no_se_elimina(self):
        cat = self.categoria()
        self.producto(cat)
        self.assertEqual(self.c.delete(f"/categorias/{cat}").status_code, 409)

    def test_crud_productos(self):
        cat = self.categoria()
        pid = self.producto(cat)
        p = self.c.get(f"/productos/{pid}").get_json()
        self.assertEqual((p["nombre"], p["categoria"], p["precio"], p["stock"]),
                         ("Arroz", "Abarrotes", 4.5, 10))
        r = self.c.put(
            f"/productos/{pid}",
            json={"nombre": "Arroz extra", "categoria_id": cat, "precio": 5, "stock": 7},
        )
        self.assertEqual(r.get_json()["precio"], 5.0)
        self.assertEqual(len(self.c.get("/productos").get_json()), 1)
        r = self.c.post(
            "/productos",
            json={"nombre": "X", "categoria_id": 999, "precio": 1, "stock": 1},
        )
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.c.get("/productos/999").status_code, 404)
        self.assertEqual(self.c.delete(f"/productos/{pid}").status_code, 200)
        self.assertEqual(self.c.delete(f"/productos/{pid}").status_code, 404)

    def test_venta_calcula_importes_y_descuenta_stock(self):
        cat = self.categoria()
        arroz = self.producto(cat, "Arroz", 4.50, 10)
        aceite = self.producto(cat, "Aceite", 9.90, 5)
        r = self.c.post(
            "/ventas",
            json={"items": [
                {"producto_id": arroz, "cantidad": 2},
                {"producto_id": aceite, "cantidad": 3},
                {"producto_id": arroz, "cantidad": 1},  # repetido: se suma
            ]},
        )
        self.assertEqual(r.status_code, 201, r.get_data(as_text=True))
        v = r.get_json()
        self.assertEqual(v["total"], 43.2)  # 3*4.50 + 3*9.90
        subs = {d["producto_id"]: d["subtotal"] for d in v["detalle"]}
        self.assertEqual(subs, {arroz: 13.5, aceite: 29.7})
        self.assertEqual(self.c.get(f"/productos/{arroz}").get_json()["stock"], 7)
        self.assertEqual(self.c.get(f"/productos/{aceite}").get_json()["stock"], 2)
        self.assertEqual(self.c.get(f"/ventas/{v['id']}").get_json()["total"], 43.2)
        self.assertEqual(len(self.c.get("/ventas").get_json()), 1)
        self.assertEqual(self.c.get("/ventas/999").status_code, 404)
        # producto con ventas no se puede eliminar
        self.assertEqual(self.c.delete(f"/productos/{arroz}").status_code, 409)

    def test_venta_con_error_no_guarda_nada(self):
        cat = self.categoria()
        arroz = self.producto(cat, "Arroz", 4.50, 10)
        poco = self.producto(cat, "Azucar", 3.00, 1)
        r = self.c.post(
            "/ventas",
            json={"items": [
                {"producto_id": arroz, "cantidad": 2},
                {"producto_id": poco, "cantidad": 5},
            ]},
        )
        self.assertEqual(r.status_code, 409)
        self.assertEqual(self.c.post(
            "/ventas", json={"items": [{"producto_id": 999, "cantidad": 1}]}
        ).status_code, 404)
        self.assertEqual(self.c.get(f"/productos/{arroz}").get_json()["stock"], 10)
        self.assertEqual(self.c.get("/ventas").get_json(), [])


if __name__ == "__main__":
    unittest.main()
