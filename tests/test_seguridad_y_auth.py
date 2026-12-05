import os
import unittest
from datetime import timedelta
from unittest import mock

from modules import auth, seguridad
from modules.seguridad import ErrorValidacion
from tests.base import AHORA, CLAVE_PAC, BaseDB


class TestSeguridad(unittest.TestCase):
    def test_hash_verifica_y_usa_sal(self):
        h1, h2 = seguridad.hash_clave("Secreta123"), seguridad.hash_clave("Secreta123")
        self.assertNotEqual(h1, h2)
        self.assertTrue(h1.startswith("scrypt$"))
        self.assertTrue(seguridad.verificar_clave("Secreta123", h1))
        self.assertFalse(seguridad.verificar_clave("secreta123", h1))
        self.assertFalse(seguridad.verificar_clave("x", "basura"))

    def test_validaciones_correctas(self):
        self.assertEqual(seguridad.validar_correo("  ANA@Correo.com "), "ana@correo.com")
        self.assertEqual(seguridad.validar_telefono("987 654 321"), "987654321")
        self.assertEqual(seguridad.validar_telefono("+51987654321"), "987654321")
        self.assertEqual(seguridad.validar_nombre("María José Núñez"), "María José Núñez")
        self.assertEqual(seguridad.validar_hora("09:30"), "09:30")
        self.assertEqual(seguridad.validar_fecha_iso("2026-12-24"), "2026-12-24")

    def test_validaciones_rechazan_entradas_incorrectas(self):
        for f, v in [(seguridad.validar_correo, "sin-arroba"), (seguridad.validar_correo, "a@b"),
                     (seguridad.validar_telefono, "12345"), (seguridad.validar_telefono, "887654321"),
                     (seguridad.validar_nombre, "X"), (seguridad.validar_nombre, "<script>alert(1)</script>"),
                     (seguridad.validar_nombre, "Ana123"), (seguridad.validar_hora, "25:00"),
                     (seguridad.validar_hora, "9:5"), (seguridad.validar_fecha_iso, "31/12/2026")]:
            with self.assertRaises(ErrorValidacion, msg=f"{f.__name__}({v!r})"):
                f(v)

    def test_politica_de_claves(self):
        for clave in ["corta1", "sololetrasletras", "12345678901", "a" * 129]:
            with self.assertRaises(ErrorValidacion):
                seguridad.validar_clave(clave)
        with self.assertRaises(ErrorValidacion):  # el administrador exige mínimo 12 caracteres
            seguridad.validar_clave("Abc12345", "administrador")
        self.assertEqual(seguridad.validar_clave("Abc12345", "paciente"), "Abc12345")

    def test_limpieza_y_mascara(self):
        self.assertEqual(seguridad.limpiar_texto("hola\x00\x07  mundo"), "hola mundo")
        self.assertEqual(len(seguridad.limpiar_texto("a" * 900, 100)), 100)
        t = seguridad.enmascarar_datos_personales("mi cel 987654321 y correo ana@x.com web https://x.com/a dni 45678912")
        self.assertNotRegex(t, r"\d{8}")
        self.assertNotIn("ana@x.com", t)
        self.assertIn("[CORREO]", t)

    def test_proteccion_csv(self):
        self.assertEqual(seguridad.proteger_celda_csv("=1+1"), "'=1+1")
        self.assertEqual(seguridad.proteger_celda_csv("@cmd"), "'@cmd")
        self.assertEqual(seguridad.proteger_celda_csv("normal"), "normal")


class TestAutenticacion(BaseDB):
    def test_registro_exige_consentimiento(self):
        with self.assertRaises(ErrorValidacion):
            auth.registrar_paciente(self.conn, "Carla Nueva", "carla@prueba.test", "955555555", CLAVE_PAC, False, AHORA)

    def test_registro_guarda_consentimiento_y_hash(self):
        n = self.conn.execute("SELECT COUNT(*) FROM consentimientos").fetchone()[0]
        self.assertEqual(n, 2)  # ana y bea
        fila = self.conn.execute("SELECT clave_hash FROM usuarios WHERE correo='ana@prueba.test'").fetchone()
        self.assertNotIn(CLAVE_PAC, fila[0])
        self.assertTrue(fila[0].startswith("scrypt$"))

    def test_correo_duplicado(self):
        with self.assertRaises(ErrorValidacion):
            auth.registrar_paciente(self.conn, "Otra Ana", "ANA@prueba.test", "955555555", CLAVE_PAC, True, AHORA)

    def test_registro_atomico_si_falla(self):
        antes = self.conn.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]
        with self.assertRaises(ErrorValidacion):
            auth.registrar_paciente(self.conn, "Carla Nueva", "carla@prueba.test", "123", CLAVE_PAC, True, AHORA)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0], antes)

    def test_login_correcto_devuelve_rol(self):
        self.assertEqual(self.admin["rol"], "administrador")
        self.assertEqual(self.ana["rol"], "paciente")
        self.assertIsNotNone(self.ana["paciente_id"])
        self.assertNotEqual(self.ana["paciente_id"], self.bea["paciente_id"])

    def test_login_incorrecto_mensaje_generico(self):
        with self.assertRaises(auth.ErrorAutenticacion) as c1:
            auth.autenticar(self.conn, "ana@prueba.test", "incorrecta1", AHORA)
        with self.assertRaises(auth.ErrorAutenticacion) as c2:
            auth.autenticar(self.conn, "noexiste@prueba.test", "incorrecta1", AHORA)
        self.assertEqual(str(c1.exception), str(c2.exception))

    def test_bloqueo_tras_intentos_y_desbloqueo_por_tiempo(self):
        for _ in range(5):
            with self.assertRaises(auth.ErrorAutenticacion):
                auth.autenticar(self.conn, "ana@prueba.test", "mala-clave1", AHORA)
        with self.assertRaises(auth.ErrorAutenticacion) as ctx:  # ni con la clave correcta
            auth.autenticar(self.conn, "ana@prueba.test", CLAVE_PAC, AHORA)
        self.assertIn("bloqueada", str(ctx.exception))
        ok = auth.autenticar(self.conn, "ana@prueba.test", CLAVE_PAC, AHORA + timedelta(minutes=11))
        self.assertEqual(ok["correo"], "ana@prueba.test")

    def test_usuario_desactivado_no_ingresa(self):
        from modules import pacientes
        pacientes.cambiar_estado(self.conn, self.admin, self.ana["paciente_id"], False)
        with self.assertRaises(auth.ErrorAutenticacion):
            auth.autenticar(self.conn, "ana@prueba.test", CLAVE_PAC, AHORA)

    def test_admin_clave_debil_rechazada(self):
        with self.assertRaises(ErrorValidacion):
            auth.crear_administrador(self.conn, "otro@prueba.test", "Otra Admin", "Corta123", AHORA)

    def test_admin_desde_entorno_solo_si_no_existe(self):
        self.assertFalse(auth.crear_administrador_desde_entorno(self.conn))  # ya existe uno
        from database.db import conectar, inicializar
        c = conectar(":memory:"); inicializar(c)
        with mock.patch.dict(os.environ, {"MIRANA_ADMIN_CORREO": "env@prueba.test", "MIRANA_ADMIN_CLAVE": "Entorno-Seguro-123"}):
            self.assertTrue(auth.crear_administrador_desde_entorno(c))
        self.assertTrue(auth.hay_administrador(c))
        c.close()

    def test_sin_secretos_no_se_crea_admin(self):
        from database.db import conectar, inicializar
        c = conectar(":memory:"); inicializar(c)
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertFalse(auth.crear_administrador_desde_entorno(c))
        self.assertFalse(auth.hay_administrador(c))
        c.close()

    def test_diagnostico_admin_no_revela_valores(self):
        with mock.patch.dict(os.environ, {"MIRANA_ADMIN_CORREO": "x@y.test"}, clear=True):
            self.assertEqual(auth.diagnostico_admin(), {"correo": True, "clave": False})
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(auth.diagnostico_admin(), {"correo": False, "clave": False})

    def test_clave_debil_en_entorno_da_error_claro(self):
        from database.db import conectar, inicializar
        c = conectar(":memory:"); inicializar(c)
        with mock.patch.dict(os.environ, {"MIRANA_ADMIN_CORREO": "env@prueba.test", "MIRANA_ADMIN_CLAVE": "corta"}, clear=True):
            with self.assertRaises(ErrorValidacion):
                auth.crear_administrador_desde_entorno(c)
        self.assertFalse(auth.hay_administrador(c))
        c.close()

    def test_cambio_de_clave(self):
        auth.cambiar_clave(self.conn, self.ana, CLAVE_PAC, "NuevaClave456", AHORA)
        auth.autenticar(self.conn, "ana@prueba.test", "NuevaClave456", AHORA)
        with self.assertRaises(auth.ErrorAutenticacion):
            auth.cambiar_clave(self.conn, self.ana, "mala", "OtraClave789", AHORA)

    def test_codigo_fuente_sin_credenciales(self):
        import pathlib, re
        raiz = pathlib.Path(__file__).resolve().parent.parent
        sospechosos = []
        for ruta in list(raiz.glob("**/*.py")) + list(raiz.glob("**/*.toml")):
            if "tests" in ruta.parts or ".venv" in ruta.parts:
                continue
            if re.search(r"(password|clave|secret)\s*=\s*[\"'][^\"']{6,}[\"']", ruta.read_text(encoding="utf-8"), re.I):
                sospechosos.append(str(ruta))
        self.assertEqual(sospechosos, [])


if __name__ == "__main__":
    unittest.main()
