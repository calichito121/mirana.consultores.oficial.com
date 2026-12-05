import unittest
from datetime import date, timedelta

from modules import agenda, alertas, citas, conocimiento
from modules.asistente import motor, parseo
from modules.asistente.motor import Asistente, estado_inicial
from tests.base import AHORA, BaseDB


class BaseAsistente(BaseDB):
    def setUp(self):
        super().setUp()
        self.dia = self.proximo_dia_habil()
        self.bot_ana = Asistente(self.conn, self.ana, ahora_fn=lambda: AHORA)
        self.bot_bea = Asistente(self.conn, self.bea, ahora_fn=lambda: AHORA)
        self.estado = estado_inicial()

    def di(self, texto, bot=None, estado=None):
        bot = bot or self.bot_ana
        resp, nuevo = bot.responder(texto, self.estado if estado is None else estado)
        if estado is None:
            self.estado = nuevo
        return resp


class TestParseo(unittest.TestCase):
    hoy = date(2026, 12, 1)  # martes

    def test_fechas(self):
        p = lambda t: parseo.parsear_fecha(t, self.hoy)  # noqa: E731
        self.assertEqual(p("hoy"), self.hoy)
        self.assertEqual(p("mañana"), date(2026, 12, 2))
        self.assertEqual(p("pasado mañana"), date(2026, 12, 3))
        self.assertEqual(p("el viernes"), date(2026, 12, 4))
        self.assertEqual(p("el martes"), date(2026, 12, 8))  # mismo día de semana -> el próximo
        self.assertEqual(p("15/12"), date(2026, 12, 15))
        self.assertEqual(p("15/12/2026"), date(2026, 12, 15))
        self.assertEqual(p("2026-12-24"), date(2026, 12, 24))
        self.assertEqual(p("el 20 de diciembre"), date(2026, 12, 20))
        self.assertEqual(p("5/1"), date(2027, 1, 5))  # ya pasó este año -> próximo año
        self.assertIsNone(p("31/02"))
        self.assertIsNone(p("quiero una cita"))
        self.assertIsNone(p("por la mañana"))  # momento del día, no 'mañana' = día siguiente

    def test_fecha_con_error_de_escritura(self):
        self.assertEqual(parseo.parsear_fecha("el vienres", self.hoy), date(2026, 12, 4))

    def test_horas(self):
        self.assertEqual(parseo.parsear_hora("a las 10:30"), "10:30")
        self.assertEqual(parseo.parsear_hora("3 pm"), "15:00")
        self.assertEqual(parseo.parsear_hora("a las 9"), "09:00")
        self.assertIsNone(parseo.parsear_hora("hola"))

    def test_afirmaciones(self):
        for t in ["sí", "si confirmo", "ok", "claro que sí", "confirmo", "dale", "sii"]:
            self.assertIs(parseo.es_afirmacion(t), True, t)
        for t in ["no", "no gracias", "mejor no", "no quiero"]:
            self.assertIs(parseo.es_afirmacion(t), False, t)
        self.assertIsNone(parseo.es_afirmacion("quizás"))

    def test_eleccion_numerica(self):
        self.assertEqual(parseo.elegir_numero("2", 3), 1)
        self.assertEqual(parseo.elegir_numero("opcion 3", 3), 2)
        self.assertIsNone(parseo.elegir_numero("9", 3))
        self.assertIsNone(parseo.elegir_numero("0", 3))


class TestIntenciones(BaseAsistente):
    def test_reconoce_intenciones_por_reglas(self):
        casos = {
            "quiero reservar una cita": "reservar_cita", "reserbar cita": "reservar_cita",
            "necesito cancelar mi cita": "cancelar_cita", "cancelr mi cita": "cancelar_cita",
            "quiero cambiar mi cita": "reprogramar_cita", "reprogramar": "reprogramar_cita",
            "¿qué servicios tienen?": "consultar_servicios", "¿a qué hora atienden?": "consultar_horarios",
            "¿qué debo llevar a mi cita?": "preparacion_consulta", "¿cuándo es mi cita?": "consultar_mis_citas",
            "buenos días": "saludo_despedida", "gracias": "saludo_despedida", "¿dónde queda el consultorio?": "pregunta_frecuente",
            "¿qué medicamento puedo tomar?": "derivar_revision", "necesito una receta": "derivar_revision",
        }
        for texto, esperado in casos.items():
            r = self.di(texto, estado=estado_inicial())
            self.assertEqual(r["intencion_regla"], esperado, texto)

    def test_mensaje_sin_sentido_pide_reformular_y_luego_deriva(self):
        r1 = self.di("asdf qwerty zzz")
        self.assertIn("No logré entender", r1["texto"])
        r2 = self.di("lorem ipsum dolor")
        self.assertEqual(r2["tipo"], "derivacion")
        self.assertEqual(alertas.contar_pendientes(self.conn), 1)

    def test_fuera_de_alcance(self):
        r = self.di("cuéntame un chiste")
        self.assertIn("Solo puedo ayudarte con citas", r["texto"])

    def test_mensaje_vacio_y_muy_largo_y_caracteres_de_control(self):
        self.assertIn("Escribe tu mensaje", self.di("   ")["texto"])
        self.assertIn("muy largo", self.di("hola " * 400)["texto"])
        self.assertEqual(self.di("ho\x00la\x07")["tipo"], "normal")

    def test_inyeccion_sql_y_html_en_el_chat_no_rompen(self):
        r = self.di("'; DROP TABLE citas; -- <script>alert(1)</script>")
        self.assertIn(r["tipo"], ("normal", "derivacion"))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM citas").fetchone()[0], 0)

    def test_informativas(self):
        self.assertIn("Atención del embarazo", self.di("qué servicios ofrecen")["texto"])
        self.assertIn("Lunes", self.di("qué horarios tienen")["texto"])
        f = self.dia
        self.assertIn("09:00", self.di(f"hay horarios el {f.day}/{f.month}")["texto"])
        self.assertIn("DNI", self.di("qué debo llevar a mi cita de control prenatal")["texto"])
        self.assertIn("Carabayllo", self.di("dónde queda el consultorio")["texto"])
        self.assertIn("No tienes citas próximas", self.di("cuándo es mi cita")["texto"])

    def test_derivacion_no_diagnostica_ni_receta(self):
        r = self.di("¿qué pastilla puedo tomar para el dolor?")
        self.assertEqual(r["tipo"], "derivacion")
        self.assertIn("no puedo diagnosticar", r["texto"])
        a = alertas.listar(self.conn, self.admin, tipo="revision")
        self.assertEqual(len(a), 1)
        self.assertEqual(a[0]["paciente"], "Ana Prueba")

    def test_reglas_editables_desde_el_panel(self):
        self.assertIsNone(self.di("quiero turnito para el lunes", estado=estado_inicial())["intencion_regla"])
        reglas = conocimiento.reglas_como_diccionario(self.conn)
        conocimiento.guardar_regla(self.conn, self.admin, "reservar_cita", "; ".join(reglas["reservar_cita"] + ["turnito"]))
        r = self.di("quiero turnito para el lunes", estado=estado_inicial())
        self.assertEqual(r["intencion_regla"], "reservar_cita")

    def test_faq_editable(self):
        conocimiento.crear_faq(self.conn, self.admin, "¿Tienen sala de lactancia?", "Sí, contamos con un espacio tranquilo.", "sala de lactancia; lactancia")
        r = self.di("tienen sala de lactancia", estado=estado_inicial())
        self.assertIn("espacio tranquilo", r["texto"])


class TestSignosDeAlarma(BaseAsistente):
    def test_detecta_signos_de_alarma(self):
        frases = ["tengo mucho sangrado", "estoy sangrando", "se rompió la fuente", "tengo dolor de cabeza intenso",
                  "mi bebé no se mueve", "veo luces y tengo visión borrosa", "tuve una convulsión", "me falta el aire",
                  "perdida de liquido", "tengo contracciones", "tengo fiebre alta", "dolor fuerte de barriga",
                  "me desmayé hoy", "tengo sangrado y quiero una cita"]
        for f in frases:
            r = self.di(f, estado=estado_inicial())
            self.assertEqual(r["tipo"], "alarma", f)
            self.assertIn("emergencia", r["texto"].lower(), f)
        self.assertEqual(alertas.contar_pendientes(self.conn), len(frases))

    def test_no_hay_falsas_alarmas_en_mensajes_normales(self):
        for f in ["quiero una cita", "qué servicios ofrecen", "tengo dolor de espalda leve y quiero preguntar horarios",
                  "hola buenas", "cuánto dura la consulta"]:
            self.assertNotEqual(self.di(f, estado=estado_inicial())["tipo"], "alarma", f)

    def test_alarma_tiene_prioridad_sobre_un_flujo_activo(self):
        self.di("quiero reservar una cita")
        self.assertEqual(self.estado["flujo"], "reservar")
        r = self.di("tengo sangrado fuerte")
        self.assertEqual(r["tipo"], "alarma")
        self.assertIsNone(self.estado["flujo"])
        self.assertEqual(r["estado"], "CIERRE")

    def test_alarma_tiene_prioridad_sobre_el_modelo_ml(self):
        r = self.di("quiero una cita, tengo sangrado")
        self.assertEqual(r["tipo"], "alarma")
        self.assertEqual(r["decision"], "alarma")

    def test_alarma_con_mensaje_largo_igual_se_detecta(self):
        r = self.di("hola " * 300 + "tengo sangrado")
        self.assertEqual(r["tipo"], "alarma")

    def test_alerta_enmascara_datos_personales(self):
        self.di("tengo sangrado, llámame al 987654321 o a ana@correo.com")
        a = alertas.listar(self.conn, self.admin, tipo="alarma")[0]
        self.assertNotIn("987654321", a["mensaje"])
        self.assertNotIn("ana@correo.com", a["mensaje"])

    def test_admin_gestiona_terminos_y_revisa_alertas(self):
        conocimiento.agregar_termino_alarma(self.conn, self.admin, "mareos fuertes")
        self.assertEqual(self.di("tengo mareos fuertes", estado=estado_inicial())["tipo"], "alarma")
        aid = alertas.listar(self.conn, self.admin)[0]["id"]
        alertas.marcar_revisada(self.conn, self.admin, aid, "Se llamó a la paciente", AHORA)
        self.assertEqual(alertas.listar(self.conn, self.admin, estado="revisada")[0]["nota_revision"], "Se llamó a la paciente")

    def test_no_se_pueden_desactivar_todos_los_terminos(self):
        from modules.seguridad import ErrorValidacion
        ids = [t["id"] for t in conocimiento.listar_terminos_alarma(self.conn)]
        with self.assertRaises(ErrorValidacion):
            for i in ids:
                conocimiento.cambiar_estado_termino(self.conn, self.admin, i, False)


class TestFlujosConversacionales(BaseAsistente):
    def test_reserva_completa_en_cinco_interacciones_o_menos(self):
        f = self.dia
        mensajes = ["quiero una cita", "1", f"{f.day}/{f.month}", "1", "sí"]
        trazas = []
        for m in mensajes:
            trazas.append(self.di(m))
        self.assertIn("pendiente de confirmación", trazas[-1]["texto"])
        self.assertLessEqual(len(mensajes), 5)
        lista = citas.listar_de_paciente(self.conn, self.ana, self.ana["paciente_id"])
        self.assertEqual(len(lista), 1)
        self.assertEqual((lista[0]["canal"], lista[0]["estado"], lista[0]["inicio"][11:16]), ("asistente", "pendiente", "09:00"))
        estados = [t["estado"] for t in trazas]
        self.assertEqual(estados, ["RECOLECCION", "RECOLECCION", "DISPONIBILIDAD", "CONFIRMACION", "CIERRE"])

    def test_reserva_en_menos_pasos_con_datos_en_el_primer_mensaje(self):
        f = self.dia
        r = self.di(f"quiero una cita de control prenatal el {f.day}/{f.month} a las 10:30")
        self.assertEqual(r["estado"], "CONFIRMACION")
        self.assertIn("10:30", r["texto"])
        r = self.di("sí")
        self.assertEqual(r["estado"], "CIERRE")
        self.assertEqual(citas.listar_de_paciente(self.conn, self.ana, self.ana["paciente_id"])[0]["inicio"][11:16], "10:30")

    def test_no_registra_sin_confirmacion(self):
        f = self.dia
        for m in ["quiero una cita", "1", f"{f.day}/{f.month}", "2"]:
            self.di(m)
        self.assertEqual(self.estado["estado"], "CONFIRMACION")
        self.assertEqual(len(citas.listar_de_paciente(self.conn, self.ana, self.ana["paciente_id"])), 0)
        r = self.di("no")
        self.assertIn("no registré nada", r["texto"])
        self.assertEqual(len(citas.listar_de_paciente(self.conn, self.ana, self.ana["paciente_id"])), 0)

    def test_salir_en_cualquier_paso(self):
        self.di("quiero una cita")
        r = self.di("mejor no, olvídalo")
        self.assertIn("no registré ningún cambio", r["texto"])
        self.assertIsNone(self.estado["flujo"])

    def test_respuesta_invalida_reintenta_y_luego_cierra(self):
        self.di("quiero una cita")
        r = self.di("blablabla")
        self.assertIn("No logré entender", r["texto"])
        self.assertEqual(self.estado["flujo"], "reservar")
        self.di("blablabla"); r = self.di("blablabla")
        self.assertIsNone(self.estado["flujo"])

    def test_fecha_pasada_o_domingo_se_manejan(self):
        self.di("quiero una cita"); self.di("1")
        r = self.di("2026-11-20")
        self.assertIn("ya pasó", r["texto"])
        domingo = AHORA.date() + timedelta(days=(6 - AHORA.weekday()))
        r = self.di(f"{domingo.day}/{domingo.month}")
        self.assertIn("no tiene horarios libres", r["texto"])
        self.assertEqual(self.estado["paso"], "fecha")

    def test_horario_ocupado_entre_medio(self):
        f = self.dia
        for m in ["quiero una cita", "1", f"{f.day}/{f.month}"]:
            self.di(m)
        # otra paciente toma el 09:00 mientras Ana decide
        citas.reservar(self.conn, self.bea, self.bea["paciente_id"], self.serv, f"{f} 09:00", ahora=AHORA)
        r = self.di("09:00")
        self.assertIn("no está libre", r["texto"])

    def test_carrera_de_reserva_al_confirmar(self):
        f = self.dia
        for m in ["quiero una cita", "1", f"{f.day}/{f.month}", "1"]:
            self.di(m)
        citas.reservar(self.conn, self.bea, self.bea["paciente_id"], self.serv, f"{f} 09:00", ahora=AHORA)
        r = self.di("sí")
        self.assertIn("no está disponible", r["texto"].lower())
        self.assertEqual(len(citas.listar_de_paciente(self.conn, self.ana, self.ana["paciente_id"])), 0)

    def test_cancelar_por_chat(self):
        cid = citas.reservar(self.conn, self.ana, self.ana["paciente_id"], self.serv, f"{self.dia} 09:00", ahora=AHORA)
        r = self.di("quiero cancelar mi cita")
        self.assertEqual(r["estado"], "CONFIRMACION")  # una sola cita: se selecciona sola
        r = self.di("sí")
        self.assertIn("cancelada", r["texto"])
        self.assertEqual(citas.obtener(self.conn, self.ana, cid)["estado"], "cancelada")

    def test_reprogramar_por_chat_con_varias_citas(self):
        a = citas.reservar(self.conn, self.ana, self.ana["paciente_id"], self.serv, f"{self.dia} 09:00", ahora=AHORA)
        citas.reservar(self.conn, self.ana, self.ana["paciente_id"], self.serv, f"{self.dia} 11:00", ahora=AHORA)
        r = self.di("quiero cambiar mi cita")
        self.assertIn("¿Cuál de tus citas?", r["texto"])
        self.di("1")
        f = self.dia
        r = self.di(f"{f.day}/{f.month} a las 12:00")
        self.assertEqual(r["estado"], "CONFIRMACION")
        self.di("sí")
        self.assertEqual(citas.obtener(self.conn, self.ana, a)["inicio"][11:16], "12:00")

    def test_sin_citas_para_cancelar(self):
        r = self.di("cancelar mi cita")
        self.assertIn("No tienes citas próximas", r["texto"])

    def test_paciente_no_puede_tocar_citas_de_otra_desde_el_chat(self):
        cid_ana = citas.reservar(self.conn, self.ana, self.ana["paciente_id"], self.serv, f"{self.dia} 09:00", ahora=AHORA)
        r = self.di("quiero cancelar mi cita", bot=self.bot_bea, estado=estado_inicial())
        self.assertIn("No tienes citas próximas", r["texto"])
        r = self.di("¿cuándo es mi cita?", bot=self.bot_bea, estado=estado_inicial())
        self.assertNotIn("09:00", r["texto"])
        # manipular el estado para forzar el id de la cita ajena también falla
        est = estado_inicial(); est.update(flujo="cancelar", paso="confirmar", estado="CONFIRMACION", datos={"cita_id": cid_ana})
        r = self.di("sí", bot=self.bot_bea, estado=est)
        self.assertIn("No pude completar", r["texto"])
        self.assertEqual(citas.obtener(self.conn, self.admin, cid_ana)["estado"], "pendiente")

    def test_administrador_no_puede_reservar_por_chat(self):
        bot = Asistente(self.conn, self.admin, ahora_fn=lambda: AHORA)
        r = self.di("quiero una cita", bot=bot, estado=estado_inicial())
        self.assertIn("iniciar sesión como paciente", r["texto"])

    def test_registro_de_uso_es_anonimo(self):
        self.di("hola, mi teléfono es 987654321")
        columnas = [c[1] for c in self.conn.execute("PRAGMA table_info(consultas_asistente)")]
        self.assertFalse({"texto", "mensaje", "paciente_id", "usuario_id", "nombre"} & set(columnas))
        fila = self.conn.execute("SELECT * FROM consultas_asistente").fetchone()
        self.assertNotIn("987654321", str(list(fila.values())))
        self.assertEqual(len(fila["sesion_anonima"]), 12)

    def test_trazabilidad_de_estados(self):
        r = self.di("quiero una cita")
        self.assertEqual(r["traza"][:2], ["INICIO", "IDENTIFICACION_INTENCION"])


if __name__ == "__main__":
    unittest.main()
