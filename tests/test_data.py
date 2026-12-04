"""Pruebas de la capa de datos. Ejecutar desde la raíz:  python -m unittest -v"""
import tempfile
import unittest
from pathlib import Path

from app import data


class BaseDatos(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        data.DATA_DIR = Path(self._tmp.name)
        data.reiniciar_cache()
        data._oyentes.clear()

    def tearDown(self):
        self._tmp.cleanup()

    def csv(self, texto, codificacion="utf-8-sig"):
        (data.DATA_DIR / data.ARCHIVO_CATALOGO).write_text(
            texto, encoding=codificacion, newline="")


class TestCatalogo(BaseDatos):
    def test_encabezado_con_coma_final_y_precios_con_signo(self):
        self.csv("Nombre,Tipo,Precio_promedio,Ubicación,Promoción,\n"
                 "Tacos el kalí,Taquería,60$,Finlandia 102C,2x1,\n"
                 "Café del Bosque,Cafetería,$100,Jose Maria Cruz,sin promociones,\n")
        lista, avisos = data.cargar_catalogo()
        self.assertEqual([e.precio for e in lista], [60.0, 100.0])
        self.assertEqual(avisos, [])

    def test_sin_promociones_no_cuenta_como_promo(self):
        self.csv("Nombre,Tipo,Precio_promedio,Ubicación,Promoción\n"
                 "A,x,50,y,sin promociones\nB,x,50,y,2x1\nC,x,50,y,\n")
        lista, _ = data.cargar_catalogo()
        self.assertEqual([e.tiene_promo for e in lista], [False, True, False])

    def test_delimitador_punto_y_coma_y_cp1252(self):
        self.csv("Nombre;Tipo;Precio_promedio\nCafé;Cafetería;45\n", "cp1252")
        lista, _ = data.cargar_catalogo()
        self.assertEqual(lista[0].nombre, "Café")
        self.assertEqual(lista[0].precio, 45.0)

    def test_avisos_por_filas_malas(self):
        self.csv("Nombre,Tipo,Precio_promedio\nA,x,abc\n,x,10\nA,x,20\n")
        lista, avisos = data.cargar_catalogo()
        self.assertEqual(len(lista), 1)
        self.assertEqual(len(avisos), 3)

    def test_agregar_y_duplicado(self):
        self.csv("Nombre,Tipo,Precio_promedio\nA,x,10\n")
        data.agregar_establecimiento(
            data.Establecimiento("Tortas Ana", "Tortas", 45, etiquetas=["Vegana"]))
        lista, _ = data.cargar_catalogo()
        self.assertEqual([e.nombre for e in lista], ["A", "Tortas Ana"])
        self.assertEqual(lista[1].etiquetas, ["Vegana"])
        with self.assertRaises(ValueError):
            data.agregar_establecimiento(data.Establecimiento("tortas ANA", "", 5))
        with self.assertRaises(ValueError):
            data.agregar_establecimiento(data.Establecimiento("Sin precio"))

    def test_catalogo_inexistente(self):
        lista, avisos = data.cargar_catalogo()
        self.assertEqual(lista, [])
        self.assertTrue(avisos)


class TestFiltrosYRecomendacion(BaseDatos):
    def setUp(self):
        super().setUp()
        self.csv("Nombre,Tipo,Precio_promedio,Ubicación,Promoción,Etiquetas\n"
                 "Tacos,Taquería,60,Los Paraísos,2x1,\n"
                 "Vips,Comida variada,129,Blvd López Mateos,plato del día,Vegetariana\n"
                 "Café,Cafetería,100,Centro,sin promociones,Vegana; Vegetariana\n")
        self.lista, _ = data.cargar_catalogo()

    def nombres(self, rs):
        return [e.nombre for e in rs]

    def test_filtros(self):
        self.assertEqual(self.nombres(data.filtrar(self.lista, precio_max=100)),
                         ["Tacos", "Café"])
        self.assertEqual(self.nombres(data.filtrar(self.lista, solo_promo=True)),
                         ["Tacos", "Vips"])
        self.assertEqual(self.nombres(data.filtrar(self.lista, zona="paraisos")),
                         ["Tacos"])
        self.assertEqual(self.nombres(data.filtrar(self.lista, dietas=["vegana"])),
                         ["Café"])
        self.assertEqual(self.nombres(data.filtrar(self.lista, texto="CAFE")),
                         ["Café"])

    def test_recomendar_prioriza_presupuesto_y_promo(self):
        prefs = {"presupuesto": 100, "zona": "", "tipos": [], "dietas": []}
        orden = self.nombres([r.est for r in data.recomendar(self.lista, prefs)])
        self.assertEqual(orden[0], "Tacos")
        self.assertEqual(orden[-1], "Vips")

    def test_favoritos_y_calificaciones_persisten(self):
        self.assertTrue(data.alternar_favorito("Tacos"))
        self.assertFalse(data.agregar_favorito("tacos"))
        data.guardar_calificacion("Tacos", 5, "Muy buenos")
        data.reiniciar_cache()
        self.assertTrue(data.es_favorito("TACOS"))
        self.assertEqual(data.obtener_calificacion("Tacos"), (5, "Muy buenos"))
        self.assertFalse(data.alternar_favorito("Tacos"))

    def test_preferencias_version_anterior(self):
        (data.DATA_DIR / data.ARCHIVO_PREFERENCIAS).write_text(
            '{"presupuesto": 80.0, "zona": "Todas", "tipos": ["Tacos"], '
            '"preferencias": ["Vegana"]}', encoding="utf-8")
        p = data.cargar_preferencias()
        self.assertEqual((p["presupuesto"], p["zona"], p["dietas"]),
                         (80.0, "", ["Vegana"]))

    def test_notificar_llama_oyentes(self):
        llamadas = []
        quitar = data.al_cambiar(lambda: llamadas.append(1))
        data.alternar_favorito("X")
        quitar()
        data.alternar_favorito("X")
        self.assertEqual(llamadas, [1])


if __name__ == "__main__":
    unittest.main()
