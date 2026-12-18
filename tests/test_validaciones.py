import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app as tienda  # noqa: E402


class TestValidaciones(unittest.TestCase):
    """Pruebas que se resuelven antes de consultar la base de datos."""

    def setUp(self):
        self.c = tienda.app.test_client()

    def error(self, resp, status):
        self.assertEqual(resp.status_code, status, resp.get_data(as_text=True))
        self.assertIn("error", resp.get_json())

    def test_ruta_inexistente(self):
        self.error(self.c.get("/nada"), 404)

    def test_metodo_no_permitido(self):
        self.error(self.c.patch("/productos"), 405)

    def test_json_invalido(self):
        self.error(self.c.post("/productos", data="no es json"), 400)
        self.error(self.c.post("/categorias", json=[1, 2]), 400)

    def test_categoria_sin_nombre(self):
        self.error(self.c.post("/categorias", json={}), 400)
        self.error(self.c.post("/categorias", json={"nombre": "  "}), 400)

    def test_producto_invalido(self):
        base = {"nombre": "Arroz", "categoria_id": 1, "precio": 4.5, "stock": 10}
        casos = [
            {**base, "nombre": ""},
            {**base, "categoria_id": 0},
            {**base, "categoria_id": "1"},
            {**base, "precio": 0},
            {**base, "precio": -3},
            {**base, "precio": "abc"},
            {**base, "precio": True},
            {**base, "precio": "NaN"},
            {**base, "stock": -1},
            {**base, "stock": 1.5},
        ]
        for caso in casos:
            with self.subTest(caso=caso):
                self.error(self.c.post("/productos", json=caso), 400)
                self.error(self.c.put("/productos/1", json=caso), 400)

    def test_venta_invalida(self):
        casos = [
            {},
            {"items": []},
            {"items": "x"},
            {"items": [1]},
            {"items": [{"producto_id": 1}]},
            {"items": [{"producto_id": 1, "cantidad": 0}]},
            {"items": [{"producto_id": 0, "cantidad": 1}]},
            {"items": [{"producto_id": 1, "cantidad": 1.5}]},
        ]
        for caso in casos:
            with self.subTest(caso=caso):
                self.error(self.c.post("/ventas", json=caso), 400)

    def test_sin_base_de_datos(self):
        original = tienda.DATABASE_URL
        tienda.DATABASE_URL = "postgresql://x:x@127.0.0.1:1/x?connect_timeout=2"
        try:
            self.error(self.c.get("/productos"), 500)
        finally:
            tienda.DATABASE_URL = original


if __name__ == "__main__":
    unittest.main()
