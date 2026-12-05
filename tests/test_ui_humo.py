"""PRUEBA DE HUMO de la interfaz con un DOBLE de Streamlit (no es Streamlit real).

Recorre todas las pantallas de ambos roles, tanto sin pulsar botones como "pulsándolos todos" con
entradas por defecto, y verifica que no se produzca ninguna excepción de Python no controlada.
NO comprueba el aspecto visual ni la compatibilidad con la versión real de Streamlit: eso requiere
ejecutar `streamlit run app.py` (ver manual de pruebas manuales).
"""
import copy
import importlib
import sys
import unittest
from datetime import date
from unittest.mock import MagicMock

from database import db
from modules import auth
from tests.base import AHORA, CLAVE_ADMIN, CLAVE_PAC

MODO = {"botones": False, "chat": None}
_UI_MODULOS = ["ui", "ui.tema", "ui.sesion", "ui.chat", "ui.vistas_publicas", "ui.vistas_paciente",
               "ui.vistas_admin", "ui.vistas_admin_asistente"]


class _Estado(dict):
    __getattr__ = dict.get

    def __setattr__(self, k, v):
        self[k] = v


def _doble():
    st = MagicMock(name="streamlit")
    st.session_state = _Estado()
    st.cache_resource = lambda *a, **k: (lambda f: f)
    boton = lambda *a, **k: MODO["botones"] and not k.get("disabled", False)  # noqa: E731
    st.button = st.form_submit_button = st.sidebar.button = boton
    st.download_button.return_value = False
    st.file_uploader.return_value = None
    st.text_input.side_effect = lambda label, value="", **k: value
    st.text_area.side_effect = lambda label, value="", **k: value
    st.number_input.side_effect = lambda label, mn=0, mx=0, value=0, **k: value or mn
    st.checkbox.side_effect = lambda label, value=False, **k: value
    st.date_input.side_effect = lambda label, value=None, **k: value or date.today()
    st.selectbox.side_effect = lambda label, opciones, index=0, **k: (copy.deepcopy(list(opciones))[index] if list(opciones) else None)
    st.radio.side_effect = lambda label, opciones, **k: copy.deepcopy(list(opciones))[0]
    def _columna():
        c = MagicMock()
        for nombre in ("button", "form_submit_button", "download_button", "file_uploader", "text_input", "text_area",
                       "number_input", "checkbox", "date_input", "selectbox", "radio"):
            setattr(c, nombre, getattr(st, nombre))
        return c

    st.columns.side_effect = lambda n, **k: [_columna() for _ in range(n if isinstance(n, int) else len(n))]
    st.tabs.side_effect = lambda labels, **k: [MagicMock() for _ in labels]
    st.chat_input.side_effect = lambda *a, **k: MODO["chat"]
    return st


def setUpModule():
    global _previo
    _previo = {k: sys.modules.get(k) for k in ["streamlit"] + _UI_MODULOS}
    sys.modules["streamlit"] = _doble()
    for m in _UI_MODULOS:
        sys.modules.pop(m, None)


def tearDownModule():
    for k, v in _previo.items():
        if v is None:
            sys.modules.pop(k, None)
        else:
            sys.modules[k] = v


class TestUIHumo(unittest.TestCase):
    def setUp(self):
        self.st = sys.modules["streamlit"]
        self.st.session_state.clear()
        MODO.update(botones=False, chat=None)
        self.conn = db.conectar(":memory:")
        db.inicializar(self.conn)
        auth.crear_administrador(self.conn, "obstetra@prueba.test", "Obstetra Prueba", CLAVE_ADMIN, AHORA)
        auth.registrar_paciente(self.conn, "Ana Prueba", "ana@prueba.test", "987654321", CLAVE_PAC, True, AHORA)
        self.admin = auth.autenticar(self.conn, "obstetra@prueba.test", CLAVE_ADMIN)
        self.ana = auth.autenticar(self.conn, "ana@prueba.test", CLAVE_PAC)
        self.va = importlib.import_module("ui.vistas_admin")
        self.vp = importlib.import_module("ui.vistas_paciente")
        self.pub = importlib.import_module("ui.vistas_publicas")

    def tearDown(self):
        self.conn.close()

    def _recorrer(self, modulo, actor):
        for pagina in modulo.PAGINAS:
            with self.subTest(pagina=pagina):
                self.st.sidebar.radio.side_effect = lambda *a, **k: pagina
                modulo.mostrar(self.conn, actor)

    def test_pantalla_publica(self):
        self.pub.pantalla_acceso(self.conn)
        MODO["botones"] = True
        self.pub.pantalla_acceso(self.conn)

    def test_paginas_de_administrador_sin_pulsar(self):
        self._recorrer(self.va, self.admin)

    def test_paginas_de_administrador_pulsando_todo(self):
        MODO["botones"] = True
        self._recorrer(self.va, self.admin)

    def test_paginas_de_paciente_sin_pulsar(self):
        self._recorrer(self.vp, self.ana)

    def test_paginas_de_paciente_pulsando_todo(self):
        MODO["botones"] = True
        self._recorrer(self.vp, self.ana)

    def test_chat_procesa_mensaje(self):
        MODO["chat"] = "hola, quiero una cita"
        self.st.sidebar.radio.side_effect = lambda *a, **k: "🤖 Asistente virtual con IA"
        self.vp.mostrar(self.conn, self.ana)
        mensajes = self.st.session_state["chat_mensajes"]
        self.assertEqual(mensajes[-2]["rol"], "user")
        self.assertEqual(mensajes[-1]["rol"], "assistant")

    def test_app_no_se_cae_con_clave_de_administradora_debil(self):
        """Un secreto mal escrito debe mostrar un aviso en pantalla, no una excepción (error real visto al desplegar)."""
        import os
        import tempfile
        from pathlib import Path
        from unittest import mock

        from config import settings

        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(settings, "DB_PATH", Path(tmp) / "t.db"), \
                mock.patch.dict(os.environ, {"MIRANA_ADMIN_CORREO": "obstetra@prueba.test", "MIRANA_ADMIN_CLAVE": "corta"}, clear=True):
            sys.modules.pop("app", None)
            importlib.import_module("app")  # ejecuta main() con el doble de Streamlit
            self.assertIn("12 caracteres", self.st.session_state.get("error_admin", ""))
            sys.modules.pop("app", None)

    def test_app_crea_la_administradora_con_secretos_validos(self):
        import os
        import tempfile
        from pathlib import Path
        from unittest import mock

        from config import settings

        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(settings, "DB_PATH", Path(tmp) / "t.db"), \
                mock.patch.dict(os.environ, {"MIRANA_ADMIN_CORREO": "obstetra@prueba.test", "MIRANA_ADMIN_CLAVE": "Clave-Segura-2026"}, clear=True):
            sys.modules.pop("app", None)
            importlib.import_module("app")
            self.assertNotIn("error_admin", self.st.session_state)
            c = db.conectar(Path(tmp) / "t.db")
            self.assertTrue(auth.hay_administrador(c))
            c.close()
            sys.modules.pop("app", None)

    def test_la_paciente_no_tiene_acceso_a_paginas_de_admin(self):
        self.assertTrue(set(self.vp.PAGINAS).isdisjoint(set(self.va.PAGINAS)))


if __name__ == "__main__":
    unittest.main()
