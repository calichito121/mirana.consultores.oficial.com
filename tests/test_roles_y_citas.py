import sqlite3
import unittest
from datetime import datetime, timedelta

from modules import agenda, alertas, citas, conocimiento, pacientes, reportes, servicios
from modules.permisos import AccesoDenegado
from modules.seguridad import ErrorValidacion
from tests.base import AHORA, BaseDB


class TestPermisos(BaseDB):
    def setUp(self):
        super().setUp()
        d = self.proximo_dia_habil()
        self.cita_ana = citas.reservar(self.conn, self.ana, self.ana["paciente_id"], self.serv, f"{d} 09:00", ahora=AHORA)
        self.dia = d

    def test_paciente_no_ve_citas_de_otra(self):
        with self.assertRaises(AccesoDenegado):
            citas.listar_de_paciente(self.conn, self.bea, self.ana["paciente_id"])
        with self.assertRaises(AccesoDenegado):
            citas.obtener(self.conn, self.bea, self.cita_ana)

    def test_paciente_no_modifica_citas_de_otra(self):
        with self.assertRaises(AccesoDenegado):
            citas.cancelar(self.conn, self.bea, self.cita_ana, AHORA)
        with self.assertRaises(AccesoDenegado):
            citas.reprogramar(self.conn, self.bea, self.cita_ana, f"{self.dia} 10:00", AHORA)
        self.assertEqual(citas.obtener(self.conn, self.admin, self.cita_ana)["estado"], "pendiente")

    def test_paciente_no_reserva_a_nombre_de_otra(self):
        with self.assertRaises(AccesoDenegado):
            citas.reservar(self.conn, self.bea, self.ana["paciente_id"], self.serv, f"{self.dia} 10:00", ahora=AHORA)

    def test_paciente_no_accede_a_funciones_de_administrador(self):
        llamadas = [
            lambda: pacientes.listar(self.conn, self.bea),
            lambda: pacientes.crear(self.conn, self.bea, "Intrusa Prueba", "987654321"),
            lambda: pacientes.cambiar_estado(self.conn, self.bea, self.ana["paciente_id"], False),
            lambda: pacientes.obtener(self.conn, self.bea, self.ana["paciente_id"]),
            lambda: citas.confirmar(self.conn, self.bea, self.cita_ana),
            lambda: citas.listar_agenda(self.conn, self.bea, AHORA.date(), AHORA.date()),
            lambda: servicios.crear(self.conn, self.bea, "Servicio falso", "x", 30),
            lambda: agenda.crear_disponibilidad(self.conn, self.bea, 0, "09:00", "10:00"),
            lambda: agenda.crear_bloqueo(self.conn, self.bea, "2026-12-10", "09:00", "10:00"),
            lambda: conocimiento.guardar_regla(self.conn, self.bea, "reservar_cita", "x"),
            lambda: conocimiento.crear_faq(self.conn, self.bea, "¿Pregunta falsa?", "Respuesta falsa"),
            lambda: alertas.listar(self.conn, self.bea),
            lambda: reportes.indicadores(self.conn, self.bea),
            lambda: reportes.exportar_pacientes(self.conn, self.bea),
        ]
        for i, f in enumerate(llamadas):
            with self.assertRaises(AccesoDenegado, msg=f"llamada {i}"):
                f()

    def test_sin_sesion_no_hay_acceso(self):
        with self.assertRaises(AccesoDenegado):
            citas.listar_de_paciente(self.conn, None, self.ana["paciente_id"])
        with self.assertRaises(AccesoDenegado):
            pacientes.listar(self.conn, {})

    def test_paciente_edita_solo_sus_datos(self):
        pacientes.editar(self.conn, self.ana, self.ana["paciente_id"], "Ana Editada", "999888777")
        with self.assertRaises(AccesoDenegado):
            pacientes.editar(self.conn, self.ana, self.bea["paciente_id"], "Hack Hack", "999888777")

    def test_admin_si_puede(self):
        self.assertEqual(len(pacientes.listar(self.conn, self.admin)), 2)
        self.assertEqual(len(citas.listar_agenda(self.conn, self.admin, self.dia, self.dia)), 1)
        citas.confirmar(self.conn, self.admin, self.cita_ana, AHORA)
        self.assertEqual(citas.obtener(self.conn, self.admin, self.cita_ana)["estado"], "confirmada")


class TestAgendaYCitas(BaseDB):
    def setUp(self):
        super().setUp()
        self.dia = self.proximo_dia_habil()

    def test_horarios_libres_basicos(self):
        libres = agenda.horarios_libres(self.conn, self.dia, 30, AHORA)
        self.assertIn("09:00", libres)
        self.assertIn("15:30", libres) if self.dia.weekday() < 4 else None
        self.assertNotIn("13:00", libres)  # fuera de la disponibilidad

    def test_no_hay_horarios_en_domingo_pasado_o_muy_lejano(self):
        domingo = AHORA.date() + timedelta(days=(6 - AHORA.weekday()) % 7 or 7)
        self.assertEqual(agenda.horarios_libres(self.conn, domingo, 30, AHORA), [])
        self.assertEqual(agenda.horarios_libres(self.conn, AHORA.date() - timedelta(days=1), 30, AHORA), [])
        self.assertEqual(agenda.horarios_libres(self.conn, AHORA.date() + timedelta(days=90), 30, AHORA), [])

    def test_horas_pasadas_de_hoy_no_se_ofrecen(self):
        tarde = AHORA.replace(hour=10, minute=15)
        libres = agenda.horarios_libres(self.conn, AHORA.date(), 30, tarde)
        self.assertNotIn("09:00", libres)
        self.assertNotIn("10:00", libres)
        self.assertIn("10:30", libres)

    def test_reserva_ok_queda_pendiente_y_ocupa_horario(self):
        cid = citas.reservar(self.conn, self.ana, self.ana["paciente_id"], self.serv, f"{self.dia} 09:00", ahora=AHORA)
        self.assertEqual(citas.obtener(self.conn, self.ana, cid)["estado"], "pendiente")
        self.assertNotIn("09:00", agenda.horarios_libres(self.conn, self.dia, 30, AHORA))

    def test_prevencion_de_citas_duplicadas(self):
        citas.reservar(self.conn, self.ana, self.ana["paciente_id"], self.serv, f"{self.dia} 09:00", ahora=AHORA)
        with self.assertRaises(ErrorValidacion):
            citas.reservar(self.conn, self.bea, self.bea["paciente_id"], self.serv, f"{self.dia} 09:00", ahora=AHORA)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM citas").fetchone()[0], 1)

    def test_indice_unico_protege_incluso_si_falla_la_logica(self):
        citas.reservar(self.conn, self.ana, self.ana["paciente_id"], self.serv, f"{self.dia} 09:00", ahora=AHORA)
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                "INSERT INTO citas(paciente_id, servicio_id, inicio, fin, creado_en, actualizado_en) VALUES (?,?,?,?,?,?)",
                (self.bea["paciente_id"], self.serv, f"{self.dia} 09:00:00", f"{self.dia} 09:30:00", "x", "x"))

    def test_solapamiento_por_duracion(self):
        largo = servicios.crear(self.conn, self.admin, "Consulta larga prueba", "x", 60)
        citas.reservar(self.conn, self.ana, self.ana["paciente_id"], largo, f"{self.dia} 09:00", ahora=AHORA)
        with self.assertRaises(ErrorValidacion):  # 09:30 se cruza con la cita de 60 min
            citas.reservar(self.conn, self.bea, self.bea["paciente_id"], self.serv, f"{self.dia} 09:30", ahora=AHORA)
        citas.reservar(self.conn, self.bea, self.bea["paciente_id"], self.serv, f"{self.dia} 10:00", ahora=AHORA)

    def test_reservas_invalidas(self):
        casos = [(f"{AHORA.date() - timedelta(days=1)} 09:00"), f"{self.dia} 13:00", f"{self.dia} 09:10", "no-es-fecha"]
        for inicio in casos:
            with self.assertRaises(ErrorValidacion, msg=inicio):
                citas.reservar(self.conn, self.ana, self.ana["paciente_id"], self.serv, inicio, ahora=AHORA)
        with self.assertRaises(ErrorValidacion):
            citas.reservar(self.conn, self.ana, self.ana["paciente_id"], 9999, f"{self.dia} 09:00", ahora=AHORA)

    def test_paciente_o_servicio_inactivos(self):
        servicios.cambiar_estado(self.conn, self.admin, self.serv, False)
        with self.assertRaises(ErrorValidacion):
            citas.reservar(self.conn, self.ana, self.ana["paciente_id"], self.serv, f"{self.dia} 09:00", ahora=AHORA)
        servicios.cambiar_estado(self.conn, self.admin, self.serv, True)
        pacientes.cambiar_estado(self.conn, self.admin, self.ana["paciente_id"], False)
        with self.assertRaises(ErrorValidacion):
            citas.reservar(self.conn, self.admin, self.ana["paciente_id"], self.serv, f"{self.dia} 09:00", ahora=AHORA)

    def test_bloqueo_quita_horarios_y_crea_error(self):
        agenda.crear_bloqueo(self.conn, self.admin, self.dia.isoformat(), "09:00", "11:00", "Capacitación", AHORA)
        libres = agenda.horarios_libres(self.conn, self.dia, 30, AHORA)
        self.assertNotIn("09:00", libres); self.assertNotIn("10:30", libres); self.assertIn("11:00", libres)
        with self.assertRaises(ErrorValidacion):
            citas.reservar(self.conn, self.ana, self.ana["paciente_id"], self.serv, f"{self.dia} 09:30", ahora=AHORA)

    def test_admin_crea_edita_disponibilidad_sin_cruces(self):
        d = agenda.crear_disponibilidad(self.conn, self.admin, 6, "10:00", "12:00", 30)  # domingo
        self.assertTrue(agenda.horarios_libres(self.conn, AHORA.date() + timedelta(days=(6 - AHORA.weekday())), 30, AHORA))
        with self.assertRaises(ErrorValidacion):
            agenda.crear_disponibilidad(self.conn, self.admin, 6, "11:00", "13:00", 30)  # se cruza
        with self.assertRaises(ErrorValidacion):
            agenda.crear_disponibilidad(self.conn, self.admin, 6, "15:00", "14:00", 30)  # inicio > fin
        agenda.editar_disponibilidad(self.conn, self.admin, d, 6, "10:00", "11:00", 30, False)
        self.assertEqual(agenda.horarios_libres(self.conn, AHORA.date() + timedelta(days=(6 - AHORA.weekday())), 30, AHORA), [])

    def test_reprogramar_y_estado(self):
        cid = citas.reservar(self.conn, self.ana, self.ana["paciente_id"], self.serv, f"{self.dia} 09:00", ahora=AHORA)
        citas.confirmar(self.conn, self.admin, cid, AHORA)
        citas.reprogramar(self.conn, self.ana, cid, f"{self.dia} 10:00", AHORA)
        c = citas.obtener(self.conn, self.ana, cid)
        self.assertEqual((c["inicio"][11:16], c["estado"], c["reprogramaciones"]), ("10:00", "pendiente", 1))
        self.assertIn("09:00", agenda.horarios_libres(self.conn, self.dia, 30, AHORA))  # se liberó

    def test_reprogramar_a_horario_ocupado_falla(self):
        a = citas.reservar(self.conn, self.ana, self.ana["paciente_id"], self.serv, f"{self.dia} 09:00", ahora=AHORA)
        citas.reservar(self.conn, self.bea, self.bea["paciente_id"], self.serv, f"{self.dia} 10:00", ahora=AHORA)
        with self.assertRaises(ErrorValidacion):
            citas.reprogramar(self.conn, self.ana, a, f"{self.dia} 10:00", AHORA)
        self.assertEqual(citas.obtener(self.conn, self.ana, a)["inicio"][11:16], "09:00")

    def test_reprogramar_al_mismo_horario_propio_es_valido(self):
        a = citas.reservar(self.conn, self.ana, self.ana["paciente_id"], self.serv, f"{self.dia} 09:00", ahora=AHORA)
        citas.reprogramar(self.conn, self.ana, a, f"{self.dia} 09:00", AHORA)

    def test_cancelar_libera_horario_y_no_se_repite(self):
        a = citas.reservar(self.conn, self.ana, self.ana["paciente_id"], self.serv, f"{self.dia} 09:00", ahora=AHORA)
        citas.cancelar(self.conn, self.ana, a, AHORA)
        self.assertIn("09:00", agenda.horarios_libres(self.conn, self.dia, 30, AHORA))
        with self.assertRaises(ErrorValidacion):
            citas.cancelar(self.conn, self.ana, a, AHORA)
        with self.assertRaises(ErrorValidacion):
            citas.reprogramar(self.conn, self.ana, a, f"{self.dia} 10:00", AHORA)
        citas.reservar(self.conn, self.bea, self.bea["paciente_id"], self.serv, f"{self.dia} 09:00", ahora=AHORA)  # otra paciente puede usarlo

    def test_confirmar_y_atender_solo_en_estado_correcto(self):
        a = citas.reservar(self.conn, self.ana, self.ana["paciente_id"], self.serv, f"{self.dia} 09:00", ahora=AHORA)
        with self.assertRaises(ErrorValidacion):
            citas.marcar_atendida(self.conn, self.admin, a, "", AHORA)
        citas.confirmar(self.conn, self.admin, a, AHORA)
        with self.assertRaises(ErrorValidacion):
            citas.confirmar(self.conn, self.admin, a, AHORA)
        citas.marcar_atendida(self.conn, self.admin, a, "ok", AHORA)
        self.assertEqual(citas.obtener(self.conn, self.admin, a)["estado"], "atendida")

    def test_cita_pasada_no_se_cancela_por_paciente(self):
        pasado = AHORA - timedelta(days=2)
        self.conn.execute(
            "INSERT INTO citas(paciente_id, servicio_id, inicio, fin, estado, creado_en, actualizado_en) VALUES (?,?,?,?,?,?,?)",
            (self.ana["paciente_id"], self.serv, pasado.strftime("%Y-%m-%d 09:00:00"), pasado.strftime("%Y-%m-%d 09:30:00"), "confirmada", "x", "x"))
        cid = self.conn.execute("SELECT MAX(id) FROM citas").fetchone()[0]
        with self.assertRaises(ErrorValidacion):
            citas.cancelar(self.conn, self.ana, cid, AHORA)

    def test_historial_y_reportes_csv(self):
        citas.reservar(self.conn, self.ana, self.ana["paciente_id"], self.serv, f"{self.dia} 09:00", ahora=AHORA)
        self.assertEqual(len(citas.listar_de_paciente(self.conn, self.ana, self.ana["paciente_id"])), 1)
        self.assertEqual(len(citas.listar_de_paciente(self.conn, self.bea, self.bea["paciente_id"])), 0)
        df = reportes.exportar_citas(self.conn, self.admin, AHORA.date(), AHORA.date() + timedelta(days=30))
        csv = reportes.a_csv(df).decode("utf-8-sig")
        self.assertIn("paciente,servicio,inicio", csv)
        ind = reportes.indicadores(self.conn, self.admin, AHORA.date())
        self.assertEqual(ind["citas_pendientes"], 1)
        self.assertEqual(ind["pacientes_activas"], 2)

    def test_csv_no_permite_formulas(self):
        pacientes.crear(self.conn, self.admin, "Prueba Formula", "987654321")
        self.conn.execute("UPDATE pacientes SET nombre='=HYPERLINK(1)' WHERE nombre='Prueba Formula'")
        csv = reportes.a_csv(reportes.exportar_pacientes(self.conn, self.admin)).decode("utf-8-sig")
        self.assertIn("'=HYPERLINK(1)", csv)
        self.assertNotIn(",=HYPERLINK", csv)

    def test_sql_injection_en_busqueda(self):
        r = pacientes.listar(self.conn, self.admin, "' OR 1=1; DROP TABLE citas;--")
        self.assertEqual(len(r), 0)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM citas").fetchone()[0], 0)  # la tabla sigue existiendo


class TestPacientesCRUD(BaseDB):
    def test_crear_editar_desactivar(self):
        pid = pacientes.crear(self.conn, self.admin, "Paciente Sintética", "987000111", "1995-05-10", True, AHORA)
        pacientes.editar(self.conn, self.admin, pid, "Paciente Editada", "987000222", "1995-05-10")
        p = pacientes.obtener(self.conn, self.admin, pid)
        self.assertEqual((p["nombre"], p["telefono"], p["es_sintetico"]), ("Paciente Editada", "987000222", 1))
        pacientes.cambiar_estado(self.conn, self.admin, pid, False)
        self.assertEqual(len(pacientes.listar(self.conn, self.admin, solo_activos=True)), 2)
        with self.assertRaises(ErrorValidacion):
            pacientes.crear(self.conn, self.admin, "X", "987000111")
        with self.assertRaises(ErrorValidacion):
            pacientes.editar(self.conn, self.admin, 9999, "Nadie Existe", "987000111")


if __name__ == "__main__":
    unittest.main()
