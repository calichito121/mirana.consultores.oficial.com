import os
import unittest
from unittest import mock

from config import marca
from database.catalogo_inicial import SERVICIOS, SERVICIOS_ANTERIORES
from database.db import conectar, inicializar
from modules import contenidos, servicios
from modules.asistente.motor import Asistente, estado_inicial
from modules.permisos import AccesoDenegado
from modules.seguridad import ErrorValidacion
from tests.base import AHORA, BaseDB
from ui import ilustraciones, portada


class TestCatalogoDeLaObstetra(unittest.TestCase):
    def test_servicios_del_perfil_en_una_base_nueva(self):
        c = conectar(":memory:"); inicializar(c)
        nombres = {s["nombre"] for s in servicios.listar(c)}
        self.assertEqual(nombres, {n for n, *_ in SERVICIOS})
        self.assertEqual(len(nombres), 7)
        self.assertIn("Orientación en salud sexual e ITS", nombres)
        c.close()

    def test_migracion_desactiva_sin_borrar_el_catalogo_anterior(self):
        c = conectar(":memory:")
        with open("database/schema.sql", encoding="utf-8") as f:
            c.executescript(f.read())
        for n in SERVICIOS_ANTERIORES:
            c.execute("INSERT INTO servicios(nombre, duracion_min) VALUES (?, 30)", (n,))
        inicializar(c)
        activos = {s["nombre"] for s in servicios.listar(c, solo_activos=True)}
        self.assertEqual(activos, {n for n, *_ in SERVICIOS})
        self.assertEqual(c.execute("SELECT COUNT(*) FROM servicios WHERE activo=0").fetchone()[0], len(SERVICIOS_ANTERIORES))
        inicializar(c)  # segunda vez: no cambia nada
        self.assertEqual(c.execute("SELECT COUNT(*) FROM servicios").fetchone()[0], len(SERVICIOS) + len(SERVICIOS_ANTERIORES))
        c.close()


class TestWhatsApp(unittest.TestCase):
    def test_numero_por_defecto_y_enlace(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(marca.whatsapp_numero(), "51955247457")
            self.assertEqual(marca.whatsapp_visible(), "+51 955 247 457")
            self.assertTrue(marca.whatsapp_link().startswith("https://wa.me/51955247457?text="))

    def test_se_puede_cambiar_con_secreto_y_se_limpia(self):
        with mock.patch.dict(os.environ, {"MIRANA_WHATSAPP": "+51 999 888 777"}, clear=True):
            self.assertEqual(marca.whatsapp_numero(), "51999888777")


class TestContenidoEditable(BaseDB):
    def test_crud_y_permisos(self):
        cid = contenidos.crear(self.conn, self.admin, "educativo", "Tema nuevo", "Resumen de prueba", "🌷", 9)
        self.assertIn("Tema nuevo", [c["titulo"] for c in contenidos.listar(self.conn)])
        contenidos.editar(self.conn, self.admin, cid, "anuncio", "Anuncio nuevo", "Texto del anuncio", "✨", 1, False)
        self.assertNotIn("Anuncio nuevo", [c["titulo"] for c in contenidos.listar(self.conn)])  # inactivo no se muestra
        contenidos.eliminar(self.conn, self.admin, cid)
        for f in (lambda: contenidos.crear(self.conn, self.ana, "educativo", "Intrusa", "Texto de prueba"),
                  lambda: contenidos.eliminar(self.conn, self.ana, 1)):
            with self.assertRaises(AccesoDenegado):
                f()
        with self.assertRaises(ErrorValidacion):
            contenidos.crear(self.conn, self.admin, "otro", "Titulo", "Resumen largo")

    def test_html_de_la_portada_escapa_texto_malicioso(self):
        contenidos.crear(self.conn, self.admin, "educativo", "<script>alert(1)</script>", "<img src=x onerror=alert(1)>", "🌸", 0)
        html = portada.resto([], [dict(c) for c in contenidos.listar(self.conn, "educativo")], [], "")
        self.assertNotIn("<script>", html)
        self.assertNotIn("<img src=x", html)
        self.assertIn("&lt;script&gt;", html)

    def test_html_en_una_sola_linea_para_markdown(self):
        servs = sorted((dict(s) for s in servicios.listar(self.conn)), key=lambda s: s["id"])
        cuerpo = portada.cabecera_y_hero("AAAA") + portada.resto(servs, [dict(c) for c in contenidos.listar(self.conn, "educativo")],
                                                                [dict(c) for c in contenidos.listar(self.conn, "anuncio")], "AAAA")
        self.assertNotIn("\n", cuerpo)
        self.assertIn("asistente virtual con inteligencia artificial", cuerpo.lower())
        self.assertIn("955 247 457", cuerpo)

    def test_iconos_para_todos_los_servicios(self):
        for s in servicios.listar(self.conn):
            self.assertIn("<svg", ilustraciones.icono_para_servicio(s["nombre"]))
        self.assertNotIn("\n", ilustraciones.hero())


class TestAsistenteParaVisitantes(BaseDB):
    def setUp(self):
        super().setUp()
        self.bot = Asistente(self.conn, None, ahora_fn=lambda: AHORA)

    def di(self, texto):
        r, _ = self.bot.responder(texto, estado_inicial())
        return r

    def test_informa_sin_sesion(self):
        self.assertIn("Atención del embarazo", self.di("qué servicios ofrecen")["texto"])
        self.assertIn("DIU", self.di("¿colocan el diu?")["texto"])
        self.assertIn("955 247 457", self.di("como agendo por whatsapp")["texto"])

    def test_no_puede_reservar_y_orienta_a_crear_cuenta(self):
        r = self.di("quiero reservar una cita")
        self.assertIn("crees tu cuenta", r["texto"])
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM citas").fetchone()[0], 0)

    def test_alarma_funciona_para_visitantes(self):
        r = self.di("tengo mucho sangrado")
        self.assertEqual(r["tipo"], "alarma")

    def test_derivacion_de_visitante_no_promete_respuesta(self):
        r = self.di("¿qué pastilla puedo tomar?")
        self.assertEqual(r["tipo"], "derivacion")
        self.assertNotIn("Ya dejé tu consulta registrada", r["texto"])
        self.assertIn("crea tu cuenta", r["texto"])


if __name__ == "__main__":
    unittest.main()
