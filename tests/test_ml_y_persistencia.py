import json
import os
import tempfile
import unittest
from pathlib import Path

import joblib
import pandas as pd

from config import settings
from database import db
from modules import auth, citas, servicios
from modules.asistente import ml_intent
from modules.seguridad import ErrorValidacion
from tests.base import AHORA, CLAVE_PAC, BaseDB


class TestModeloML(unittest.TestCase):
    def test_modelo_guardado_carga_y_clasifica(self):
        self.assertTrue(settings.MODELO_PATH.exists())
        modelo = joblib.load(settings.MODELO_PATH)
        self.assertEqual(len(modelo.classes_), 11)
        for texto, esperado in [("quiero reservar una cita para mañana", "reservar_cita"),
                                ("necesito cancelar mi cita", "cancelar_cita"),
                                ("¿qué medicamento puedo tomar?", "derivar_revision"),
                                ("hola buenas tardes", "saludo_despedida")]:
            self.assertEqual(modelo.predict([texto])[0], esperado, texto)

    def test_adaptador_devuelve_probabilidad_valida(self):
        ml_intent.recargar()
        i, p = ml_intent.predecir("quiero agendar una cita")
        self.assertEqual(i, "reservar_cita")
        self.assertTrue(0.0 < p <= 1.0)
        self.assertEqual(ml_intent.predecir("   "), (None, None))

    def test_modelo_tolera_errores_de_escritura(self):
        self.assertEqual(ml_intent.predecir("quiero cancelr mi cta")[0], "cancelar_cita")

    def test_metricas_existen_y_son_coherentes(self):
        m = json.loads(settings.METRICAS_PATH.read_text(encoding="utf-8"))
        self.assertIn("SINTÉTICO", m["datos"]["origen"])
        for k in ("accuracy", "precision_macro", "recall_macro", "f1_macro"):
            self.assertTrue(0 <= m["particion_prueba"][k] <= 1)
        n = sum(sum(f) for f in m["particion_prueba"]["matriz_confusion"])
        self.assertEqual(n, m["datos"]["prueba"])
        self.assertEqual(ml_intent.umbral(), m["umbral_confianza"])

    def test_sin_fuga_entre_entrenamiento_y_pruebas(self):
        tr = pd.read_csv(settings.DATASET_PATH)
        for ruta in (settings.PRUEBA_INDEPENDIENTE_PATH, settings.PRUEBA_FINAL_PATH):
            pr = pd.read_csv(ruta)
            comunes = set(tr["texto"].str.lower().str.strip()) & set(pr["texto"].str.lower().str.strip())
            self.assertEqual(comunes, set(), ruta.name)
        self.assertTrue(tr["es_sintetico"].all())

    def test_dataset_balanceado_razonable(self):
        c = pd.read_csv(settings.DATASET_PATH)["intencion"].value_counts()
        self.assertGreaterEqual(c.min() / c.max(), 0.4)

    def test_modelo_incompatible_no_rompe_el_asistente(self):
        from unittest import mock
        ml_intent.recargar()
        with mock.patch("joblib.load", side_effect=ValueError("versión incompatible")):
            self.assertFalse(ml_intent.disponible())
            self.assertEqual(ml_intent.predecir("hola"), (None, None))
        ml_intent.recargar()

    def test_asistente_funciona_sin_modelo(self):
        original = settings.MODELO_PATH
        try:
            settings.MODELO_PATH = Path(tempfile.gettempdir()) / "no_existe.joblib"
            ml_intent.recargar()
            self.assertFalse(ml_intent.disponible())
            self.assertEqual(ml_intent.predecir("hola"), (None, None))
        finally:
            settings.MODELO_PATH = original
            ml_intent.recargar()


class TestPersistencia(unittest.TestCase):
    def test_datos_persisten_al_cerrar_y_reabrir_la_base(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "prueba.db"
            c = db.conectar(ruta); db.inicializar(c)
            auth.crear_administrador(c, "obstetra@prueba.test", "Obstetra Prueba", "Admin-Prueba-2026x", AHORA)
            auth.registrar_paciente(c, "Ana Prueba", "ana@prueba.test", "987654321", CLAVE_PAC, True, AHORA)
            ana = auth.autenticar(c, "ana@prueba.test", CLAVE_PAC, AHORA)
            from datetime import timedelta
            d = AHORA.date() + timedelta(days=1)
            citas.reservar(c, ana, ana["paciente_id"], servicios.listar(c)[0]["id"], f"{d} 09:00", ahora=AHORA)
            c.close()
            c2 = db.conectar(ruta)
            self.assertEqual(c2.execute("SELECT COUNT(*) FROM citas").fetchone()[0], 1)
            self.assertEqual(c2.execute("SELECT COUNT(*) FROM pacientes").fetchone()[0], 1)
            c2.close()

    def test_reinicializar_no_pisa_cambios_del_administrador(self):
        c = db.conectar(":memory:"); db.inicializar(c)
        auth.crear_administrador(c, "obstetra@prueba.test", "Obstetra Prueba", "Admin-Prueba-2026x", AHORA)
        admin = auth.autenticar(c, "obstetra@prueba.test", "Admin-Prueba-2026x", AHORA)
        servicios.crear(c, admin, "Servicio nuevo de prueba", "x", 20)
        c.execute("DELETE FROM preguntas_frecuentes")
        db.inicializar(c)  # segunda inicialización
        self.assertEqual(c.execute("SELECT COUNT(*) FROM servicios WHERE nombre='Servicio nuevo de prueba'").fetchone()[0], 1)
        from database.catalogo_inicial import PREGUNTAS, PREGUNTAS_NUEVAS, SERVICIOS
        self.assertEqual(c.execute("SELECT COUNT(*) FROM servicios").fetchone()[0], len(SERVICIOS) + 1)  # no duplicó el catálogo
        self.assertEqual(c.execute("SELECT COUNT(*) FROM preguntas_frecuentes").fetchone()[0], len(PREGUNTAS) + len(PREGUNTAS_NUEVAS))  # tabla vacía sí se repuebla
        c.close()

    def test_respaldo_y_restauracion(self):
        with tempfile.TemporaryDirectory() as tmp:
            origen, destino = Path(tmp) / "a.db", Path(tmp) / "b.db"
            c = db.conectar(origen); db.inicializar(c)
            auth.registrar_paciente(c, "Ana Prueba", "ana@prueba.test", "987654321", CLAVE_PAC, True, AHORA)
            datos = db.respaldo_a_bytes(c); c.close()
            db.restaurar_desde_bytes(datos, destino)
            c2 = db.conectar(destino)
            self.assertEqual(c2.execute("SELECT correo FROM usuarios").fetchone()[0], "ana@prueba.test")
            c2.close()

    def test_restauracion_rechaza_archivos_invalidos(self):
        with tempfile.TemporaryDirectory() as tmp:
            destino = Path(tmp) / "x.db"
            with self.assertRaises(ValueError):
                db.restaurar_desde_bytes(b"esto no es sqlite", destino)
            import sqlite3
            falso = Path(tmp) / "falso.db"
            k = sqlite3.connect(falso); k.execute("CREATE TABLE otra(a)"); k.commit(); k.close()
            with self.assertRaises(ValueError):
                db.restaurar_desde_bytes(falso.read_bytes(), destino)
            self.assertFalse(destino.exists())

    def test_claves_foraneas_activas(self):
        c = db.conectar(":memory:"); db.inicializar(c)
        import sqlite3
        with self.assertRaises(sqlite3.IntegrityError):
            c.execute("INSERT INTO citas(paciente_id, servicio_id, inicio, fin, creado_en, actualizado_en) VALUES (999,999,'2026-12-10 09:00:00','2026-12-10 09:30:00','x','x')")
        c.close()


if __name__ == "__main__":
    unittest.main()
