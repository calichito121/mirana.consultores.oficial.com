"""Motor conversacional del asistente: máquina de estados + reglas + (apoyo) modelo de ML.

Estados: INICIO -> IDENTIFICACION_INTENCION -> RECOLECCION -> DISPONIBILIDAD -> CONFIRMACION
         -> REGISTRO -> CIERRE.

Orden de decisión por cada mensaje:
  1. Validación y limpieza del texto.
  2. Signos de alarma (reglas de seguridad)  -> máxima prioridad, interrumpe cualquier flujo.
  3. Flujo activo (reservar / reprogramar / cancelar) si lo hay.
  4. Intención por reglas editables; si las reglas no reconocen el mensaje, sugerencia del modelo ML.
  5. Si nada se entiende: mensaje de ayuda y, tras repetirse, derivación a la obstetra.
El asistente no diagnostica, no receta y no recomienda tratamientos.
"""
from __future__ import annotations

import hashlib
import secrets
from datetime import date, datetime

from config import settings
from modules import alertas, citas, conocimiento, servicios
from modules import agenda
from modules.asistente import intenciones, ml_intent, parseo, seguridad_sanitaria
from modules.asistente.texto import normalizar
from modules.seguridad import ErrorValidacion, limpiar_texto
from modules.permisos import AccesoDenegado

FLUJOS = {
    "reservar_cita": ("reservar", ["servicio", "fecha", "hora", "confirmar"]),
    "reprogramar_cita": ("reprogramar", ["cita", "fecha", "hora", "confirmar"]),
    "cancelar_cita": ("cancelar", ["cita", "confirmar"]),
}
ESTADO_POR_PASO = {"servicio": "RECOLECCION", "cita": "RECOLECCION", "fecha": "RECOLECCION",
                   "hora": "DISPONIBILIDAD", "confirmar": "CONFIRMACION"}
MENU = ("Puedo ayudarte a: **reservar**, **reprogramar** o **cancelar** una cita, ver tus citas, "
        "informarte sobre **servicios y horarios**, cómo prepararte para tu consulta y resolver preguntas frecuentes.")


def estado_inicial() -> dict:
    return {"estado": "INICIO", "flujo": None, "paso": None, "datos": {}, "no_entendidos": 0,
            "sesion": secrets.token_hex(8)}


def _fecha_texto(f: date) -> str:
    from modules.agenda import DIAS
    return f"{DIAS[f.weekday()]} {f.strftime('%d/%m/%Y')}"


def _fh(inicio: str) -> str:
    d = datetime.strptime(inicio, "%Y-%m-%d %H:%M:%S")
    return f"{_fecha_texto(d.date())} a las {d.strftime('%H:%M')}"


def _fmt_cita(c) -> str:
    inicio = datetime.strptime(c["inicio"], "%Y-%m-%d %H:%M:%S")
    return f"{c['servicio']} — {_fecha_texto(inicio.date())} a las {inicio.strftime('%H:%M')} ({c['estado']})"


class Asistente:
    def __init__(self, conn, actor: dict | None, ahora_fn=None, usar_ml: bool = True):
        self.conn, self.actor = conn, actor
        self.paciente_id = (actor or {}).get("paciente_id")
        self._ahora = ahora_fn or settings.ahora_lima
        self.usar_ml = usar_ml

    # ------------------------------------------------------------------ API pública
    def responder(self, mensaje: str, estado: dict | None) -> tuple[dict, dict]:
        estado = dict(estado or estado_inicial())
        estado["datos"] = dict(estado.get("datos", {}))
        traza = [estado["estado"]]
        crudo = mensaje or ""
        texto = limpiar_texto(crudo, 3000)
        info = {"intencion_regla": None, "intencion_ml": None, "confianza": None, "decision": "no_entendido",
                "alarma": 0, "derivada": 0}

        if not texto:
            return self._salida("Escribe tu mensaje y con gusto te ayudo.", estado, traza, info, "normal")

        # 2) signos de alarma: prioridad máxima, antes de cualquier regla o modelo
        terminos = [t["termino"] for t in conocimiento.listar_terminos_alarma(self.conn, solo_activos=True)]
        hallados = seguridad_sanitaria.detectar_signos_alarma(texto, terminos)
        if hallados:
            alertas.crear(self.conn, "alarma", self.paciente_id, texto, "; ".join(hallados), self._ahora())
            estado.update(flujo=None, paso=None, datos={}, estado="CIERRE", no_entendidos=0)
            traza += ["IDENTIFICACION_INTENCION", "CIERRE"]
            info.update(decision="alarma", alarma=1, derivada=1)
            return self._salida(seguridad_sanitaria.AVISO_URGENCIA, estado, traza, info, "alarma")

        if len(texto) > settings.MAX_LONGITUD_MENSAJE:
            return self._salida("Tu mensaje es muy largo. ¿Puedes resumirlo en una o dos frases?", estado, traza, info, "normal")

        if estado["estado"] == "CIERRE":
            estado.update(estado="INICIO", flujo=None, paso=None, datos={})
            traza.append("INICIO")

        # 3) flujo activo
        if estado.get("flujo"):
            info["decision"] = "flujo"
            return self._continuar_flujo(texto, estado, traza, info)

        # 4) intención: reglas primero, modelo como apoyo
        traza.append("IDENTIFICACION_INTENCION")
        reglas = conocimiento.reglas_como_diccionario(self.conn)
        intencion, puntaje, _ = intenciones.reconocer_por_reglas(texto, reglas)
        info["intencion_regla"] = intencion
        ml_i, ml_p = ml_intent.predecir(texto) if self.usar_ml else (None, None)
        info["intencion_ml"], info["confianza"] = ml_i, ml_p
        info["longitud"] = len(texto)
        if intencion:
            info["decision"] = "regla"
        elif (faq := intenciones.buscar_faq(texto, conocimiento.listar_faq(self.conn, True))):
            # Una pregunta frecuente creada por la obstetra se responde antes de consultar al modelo.
            info["decision"] = "regla"
            estado["no_entendidos"] = 0
            return self._salida(faq["respuesta"], estado, traza, info, "normal")
        elif ml_i and ml_p is not None and ml_p >= ml_intent.umbral():
            intencion, info["decision"] = ml_i, "ml"

        if intencion is None or intencion == "fuera_de_alcance":
            return self._no_entendido(texto, estado, traza, info, fuera_de_alcance=(intencion == "fuera_de_alcance"))
        estado["no_entendidos"] = 0
        return self._despachar(intencion, texto, estado, traza, info)

    # ------------------------------------------------------------------ despacho
    def _despachar(self, intencion, texto, estado, traza, info):
        if intencion in FLUJOS:
            if not self.paciente_id:
                return self._salida(self._necesita_cuenta("gestionar citas"), estado, traza, info, "normal")
            flujo, _ = FLUJOS[intencion]
            estado.update(flujo=flujo, paso=None, datos={})
            self._extraer_datos_iniciales(texto, estado)
            return self._avanzar(estado, traza, info)
        manejadores = {
            "saludo_despedida": self._saludo, "consultar_servicios": self._servicios,
            "consultar_horarios": self._horarios, "preparacion_consulta": self._preparacion,
            "consultar_mis_citas": self._mis_citas, "pregunta_frecuente": self._faq,
            "derivar_revision": self._derivar,
        }
        return manejadores[intencion](texto, estado, traza, info)

    def _necesita_cuenta(self, accion: str) -> str:
        """Mensaje cuando la operación requiere una paciente con sesión (administradora o visitante)."""
        if self.actor:  # administradora u otro rol sin ficha de paciente
            return f"Para {accion} necesitas iniciar sesión como paciente."
        from config import marca

        wa = f" También puedes escribirme al WhatsApp {marca.whatsapp_visible()}." if marca.whatsapp_link() else ""
        return (f"Para {accion} necesito que inicies sesión o crees tu cuenta de paciente (pestañas «Ingresar» y «Crear cuenta», arriba).{wa} "
                "Mientras tanto puedo contarte sobre servicios, horarios y preguntas frecuentes.")

    # ------------------------------------------------------------------ respuestas informativas
    def _saludo(self, texto, estado, traza, info):
        n = normalizar(texto)
        if any(p in n for p in ("gracias", "chau", "adios", "hasta luego")):
            estado["estado"] = "CIERRE"
            traza.append("CIERRE")
            return self._salida("¡Con gusto! Que tengas un excelente día. Aquí estaré si necesitas algo más. 💗", estado, traza, info, "normal")
        nombre = (self.actor or {}).get("nombre", "").split(" ")[0]
        return self._salida(f"¡Hola{', ' + nombre if nombre else ''}! Soy el asistente virtual automático de Mirana Consultores. {MENU}", estado, traza, info, "normal")

    def _servicios(self, texto, estado, traza, info):
        lista = servicios.listar(self.conn)
        if not lista:
            return self._salida("Por ahora no hay servicios disponibles para reservar.", estado, traza, info, "normal")
        lineas = [f"- **{s['nombre']}** ({s['duracion_min']} min): {s['descripcion']}" for s in lista]
        return self._salida("Estos son nuestros servicios:\n\n" + "\n".join(lineas) + "\n\n¿Quieres reservar alguno?", estado, traza, info, "normal")

    def _horarios(self, texto, estado, traza, info):
        hoy = self._ahora().date()
        f = parseo.parsear_fecha(texto, hoy)
        if f:
            libres = agenda.horarios_libres(self.conn, f, None, self._ahora())
            if libres:
                return self._salida(f"Para el **{_fecha_texto(f)}** hay estos horarios libres: {', '.join(libres)}. ¿Quieres reservar uno?", estado, traza, info, "normal")
            return self._salida(f"Para el {_fecha_texto(f)} no hay horarios libres. Prueba con otra fecha.", estado, traza, info, "normal")
        resumen = agenda.resumen_semanal(self.conn)
        if not resumen:
            return self._salida("Aún no hay horarios de atención publicados.", estado, traza, info, "normal")
        lineas = [f"- {d.capitalize()}: {' y '.join(r)}" for d, r in resumen]
        return self._salida("Nuestros horarios de atención son:\n\n" + "\n".join(lineas) + "\n\nSi me dices una fecha, te muestro los horarios libres.", estado, traza, info, "normal")

    def _preparacion(self, texto, estado, traza, info):
        lista = servicios.listar(self.conn)
        sid = intenciones.buscar_servicio(texto, lista)
        if sid:
            s = servicios.obtener(self.conn, sid)
            return self._salida(f"Para **{s['nombre']}**: {s['preparacion'] or 'La obstetra te dará las indicaciones al confirmar tu cita.'}", estado, traza, info, "normal")
        nombres = ", ".join(s["nombre"] for s in lista)
        return self._salida("En general, lleva tu DNI, tus controles o exámenes anteriores si los tienes y llega unos 10 minutos antes. "
                            f"Si me dices el servicio ({nombres}) te doy la indicación específica. "
                            "Para cualquier indicación médica, la obstetra es quien decide.", estado, traza, info, "normal")

    def _mis_citas(self, texto, estado, traza, info):
        if not self.paciente_id:
            return self._salida(self._necesita_cuenta("ver tus citas"), estado, traza, info, "normal")
        lista = citas.listar_de_paciente(self.conn, self.actor, self.paciente_id, True, self._ahora())
        if not lista:
            return self._salida("No tienes citas próximas. ¿Quieres reservar una?", estado, traza, info, "normal")
        return self._salida("Tus próximas citas:\n\n" + "\n".join(f"- {_fmt_cita(c)}" for c in lista), estado, traza, info, "normal")

    def _faq(self, texto, estado, traza, info):
        faq = intenciones.buscar_faq(texto, conocimiento.listar_faq(self.conn, True))
        if faq:
            return self._salida(faq["respuesta"], estado, traza, info, "normal")
        return self._derivar(texto, estado, traza, info, motivo="No tengo una respuesta registrada para esa pregunta.")

    def _derivar(self, texto, estado, traza, info, motivo: str | None = None):
        alertas.crear(self.conn, "revision", self.paciente_id, texto, "", self._ahora())
        info.update(decision="derivacion", derivada=1)
        pre = (motivo + " ") if motivo else ""
        if self.actor and self.paciente_id:
            cierre = "**Ya dejé tu consulta registrada** para su revisión y la obstetra te responderá. "
        else:
            from config import marca

            wa = f" al WhatsApp {marca.whatsapp_visible()}" if marca.whatsapp_link() else ""
            cierre = f"Para que la obstetra pueda responderte, crea tu cuenta de paciente o escríbele{wa}. "
        return self._salida(pre + "Esta consulta debe ser revisada por la obstetra: yo no puedo diagnosticar, recetar ni recomendar tratamientos. "
                            + cierre + "Si sientes que es urgente, acude a un establecimiento de salud.", estado, traza, info, "derivacion")

    def _no_entendido(self, texto, estado, traza, info, fuera_de_alcance=False):
        estado["no_entendidos"] = estado.get("no_entendidos", 0) + 1
        if fuera_de_alcance:
            return self._salida("Solo puedo ayudarte con citas, horarios, servicios y preguntas del consultorio. " + MENU, estado, traza, info, "normal")
        if estado["no_entendidos"] >= 2:
            estado["no_entendidos"] = 0
            return self._derivar(texto, estado, traza, info, motivo="No logré entender tu mensaje.")
        return self._salida("No logré entender tu mensaje. ¿Puedes escribirlo de otra forma? " + MENU, estado, traza, info, "normal")

    # ------------------------------------------------------------------ flujos con pasos
    def _extraer_datos_iniciales(self, texto, estado):
        """Si el primer mensaje ya trae servicio, fecha u hora, se aprovechan (reduce interacciones)."""
        d, hoy = estado["datos"], self._ahora().date()
        if estado["flujo"] in ("reservar",):
            d["servicio_id"] = intenciones.buscar_servicio(texto, servicios.listar(self.conn))
        f = parseo.parsear_fecha(texto, hoy)
        if f and hoy <= f <= hoy + __import__("datetime").timedelta(days=settings.DIAS_MAXIMOS_RESERVA):
            d["fecha"] = f.isoformat()
        h = parseo.parsear_hora(texto)
        if h:
            d["hora_pedida"] = h

    def _faltante(self, estado) -> str:
        _, pasos = FLUJOS[{"reservar": "reservar_cita", "reprogramar": "reprogramar_cita", "cancelar": "cancelar_cita"}[estado["flujo"]]]
        d = estado["datos"]
        llaves = {"servicio": "servicio_id", "cita": "cita_id", "fecha": "fecha", "hora": "hora", "confirmar": "confirmado"}
        for p in pasos:
            if p == "confirmar" or not d.get(llaves[p]):
                return p
        return "confirmar"

    def _avanzar(self, estado, traza, info):
        """Decide el siguiente paso del flujo y formula la pregunta correspondiente."""
        d, hoy = estado["datos"], self._ahora().date()
        estado["no_entendidos"] = 0
        paso = self._faltante(estado)
        # El paso 'cita' puede autocompletarse si solo hay una cita candidata
        if paso == "cita":
            candidatas = citas.listar_de_paciente(self.conn, self.actor, self.paciente_id, True, self._ahora())
            if not candidatas:
                return self._cerrar_flujo(estado, traza, info, "No tienes citas próximas pendientes o confirmadas para modificar.")
            d["opciones_citas"] = [c["id"] for c in candidatas]
            if len(candidatas) == 1:
                d["cita_id"] = candidatas[0]["id"]
                return self._avanzar(estado, traza, info)
            estado["paso"], estado["estado"] = "cita", "RECOLECCION"
            traza.append("RECOLECCION")
            lineas = [f"{i}. {_fmt_cita(c)}" for i, c in enumerate(candidatas, 1)]
            return self._salida("¿Cuál de tus citas?\n\n" + "\n".join(lineas) + "\n\nResponde con el número.", estado, traza, info, "normal")
        if paso == "servicio":
            lista = servicios.listar(self.conn)
            d["opciones_servicios"] = [s["id"] for s in lista]
            estado["paso"], estado["estado"] = "servicio", "RECOLECCION"
            traza.append("RECOLECCION")
            lineas = [f"{i}. {s['nombre']} ({s['duracion_min']} min)" for i, s in enumerate(lista, 1)]
            return self._salida("¿Qué tipo de atención necesitas?\n\n" + "\n".join(lineas) + "\n\nResponde con el número o el nombre.", estado, traza, info, "normal")
        if paso == "fecha":
            estado["paso"], estado["estado"] = "fecha", "RECOLECCION"
            traza.append("RECOLECCION")
            return self._salida("¿Para qué día? Puedes escribir «mañana», «el lunes» o una fecha como 15/12.", estado, traza, info, "normal")
        if paso == "hora":
            fecha = date.fromisoformat(d["fecha"])
            libres = agenda.horarios_libres(self.conn, fecha, self._duracion(estado), self._ahora(),
                                            excluir_cita_id=d.get("cita_id"))
            traza.append("DISPONIBILIDAD")
            if not libres:
                d.pop("fecha", None)
                d.pop("hora_pedida", None)
                estado["paso"], estado["estado"] = "fecha", "RECOLECCION"
                return self._salida(f"El {_fecha_texto(fecha)} no tiene horarios libres. ¿Te sirve otro día?", estado, traza, info, "normal")
            pedida = d.pop("hora_pedida", None)
            if pedida in libres:
                d["hora"] = pedida
                return self._avanzar(estado, traza, info)
            d["opciones_horas"] = libres[:8]
            estado["paso"], estado["estado"] = "hora", "DISPONIBILIDAD"
            lineas = [f"{i}. {h}" for i, h in enumerate(d["opciones_horas"], 1)]
            extra = f" (hay más horarios; escribe una hora como 10:30)" if len(libres) > 8 else ""
            return self._salida(f"Horarios libres para el **{_fecha_texto(fecha)}**:\n\n" + "\n".join(lineas) + f"\n\nElige uno con el número o escribe la hora{extra}.", estado, traza, info, "normal")
        # paso == 'confirmar'
        estado["paso"], estado["estado"] = "confirmar", "CONFIRMACION"
        traza.append("CONFIRMACION")
        return self._salida(self._resumen_confirmacion(estado) + "\n\n¿Confirmas? Responde **sí** o **no**.", estado, traza, info, "normal")

    def _duracion(self, estado):
        d = estado["datos"]
        if d.get("servicio_id"):
            s = servicios.obtener(self.conn, d["servicio_id"])
            return s["duracion_min"] if s else None
        if d.get("cita_id"):
            return citas.obtener(self.conn, self.actor, d["cita_id"])["duracion_min"]
        return None

    def _resumen_confirmacion(self, estado) -> str:
        d, flujo = estado["datos"], estado["flujo"]
        if flujo == "cancelar":
            c = citas.obtener(self.conn, self.actor, d["cita_id"])
            return f"Vas a **cancelar** esta cita: {c['servicio']}, {_fh(c['inicio'])}."
        f = date.fromisoformat(d["fecha"])
        if flujo == "reservar":
            s = servicios.obtener(self.conn, d["servicio_id"])
            return f"Voy a **reservar**: {s['nombre']} el {_fecha_texto(f)} a las {d['hora']}."
        c = citas.obtener(self.conn, self.actor, d["cita_id"])
        return f"Voy a **reprogramar** tu cita de {c['servicio']} ({_fh(c['inicio'])}) para el {_fecha_texto(f)} a las {d['hora']}."

    def _cerrar_flujo(self, estado, traza, info, texto):
        estado.update(flujo=None, paso=None, datos={}, estado="CIERRE")
        traza.append("CIERRE")
        return self._salida(texto, estado, traza, info, "normal")

    def _continuar_flujo(self, texto, estado, traza, info):
        d, hoy, paso = estado["datos"], self._ahora().date(), estado.get("paso")
        if parseo.quiere_salir(texto):
            return self._cerrar_flujo(estado, traza, info, "Listo, no registré ningún cambio. ¿En qué más puedo ayudarte?")
        traza.append("IDENTIFICACION_INTENCION")
        ok = False
        if paso == "servicio":
            ops = d.get("opciones_servicios", [])
            i = parseo.elegir_numero(texto, len(ops))
            sid = ops[i] if i is not None else intenciones.buscar_servicio(texto, servicios.listar(self.conn))
            if sid:
                d["servicio_id"], ok = sid, True
        elif paso == "cita":
            ops = d.get("opciones_citas", [])
            i = parseo.elegir_numero(texto, len(ops))
            if i is not None:
                d["cita_id"], ok = ops[i], True
        elif paso == "fecha":
            f = parseo.parsear_fecha(texto, hoy)
            if f is not None:
                if f < hoy:
                    return self._reintentar(estado, traza, info, "Esa fecha ya pasó. Indica una fecha de hoy en adelante.")
                if f > hoy + __import__("datetime").timedelta(days=settings.DIAS_MAXIMOS_RESERVA):
                    return self._reintentar(estado, traza, info, f"Solo puedo agendar hasta {settings.DIAS_MAXIMOS_RESERVA} días adelante.")
                d["fecha"], ok = f.isoformat(), True
                h = parseo.parsear_hora(texto)
                if h:
                    d["hora_pedida"] = h
        elif paso == "hora":
            ops = d.get("opciones_horas", [])
            i = parseo.elegir_numero(texto, len(ops))
            h = ops[i] if i is not None else parseo.parsear_hora(texto)
            if h:
                libres = agenda.horarios_libres(self.conn, date.fromisoformat(d["fecha"]), self._duracion(estado),
                                                self._ahora(), excluir_cita_id=d.get("cita_id"))
                if h in libres:
                    d["hora"], ok = h, True
                else:
                    return self._reintentar(estado, traza, info, f"El horario {h} no está libre.")
            else:  # ¿cambió de fecha?
                f = parseo.parsear_fecha(texto, hoy)
                if f is not None and f >= hoy:
                    d["fecha"] = f.isoformat()
                    d.pop("hora", None)
                    ok = True
        elif paso == "confirmar":
            r = parseo.es_afirmacion(texto)
            if r is None:
                return self._reintentar(estado, traza, info, "No te entendí.")
            if r is False:
                return self._cerrar_flujo(estado, traza, info, "Entendido, no registré nada. Si quieres, podemos intentarlo con otro horario.")
            return self._ejecutar(estado, traza, info)
        if not ok:
            return self._reintentar(estado, traza, info, "No logré entender esa respuesta.")
        return self._avanzar(estado, traza, info)

    def _reintentar(self, estado, traza, info, aviso):
        estado["no_entendidos"] = estado.get("no_entendidos", 0) + 1
        if estado["no_entendidos"] >= 3:
            return self._cerrar_flujo(estado, traza, info, "No logré completar la operación. Puedes intentarlo de nuevo escribiendo «quiero una cita», o usar la sección «Citas» de la página.")
        respuesta, _ = self._avanzar_sin_contar(estado, traza, info)
        respuesta["texto"] = aviso + "\n\n" + respuesta["texto"]
        return respuesta, estado

    def _avanzar_sin_contar(self, estado, traza, info):
        previo = estado["no_entendidos"]
        r = self._avanzar(estado, traza, info)
        estado["no_entendidos"] = previo
        return r

    def _ejecutar(self, estado, traza, info):
        d, flujo = estado["datos"], estado["flujo"]
        traza.append("REGISTRO")
        try:
            if flujo == "reservar":
                cid = citas.reservar(self.conn, self.actor, self.paciente_id, d["servicio_id"], f"{d['fecha']} {d['hora']}", canal="asistente", ahora=self._ahora())
                msg = (f"✅ ¡Listo! Tu cita quedó registrada (N.° {cid}) y está **pendiente de confirmación** por la obstetra. "
                       "Puedes ver su estado en «Mis citas».")
            elif flujo == "reprogramar":
                citas.reprogramar(self.conn, self.actor, d["cita_id"], f"{d['fecha']} {d['hora']}", self._ahora())
                msg = "✅ Tu cita fue reprogramada y quedó **pendiente de confirmación** por la obstetra."
            else:
                citas.cancelar(self.conn, self.actor, d["cita_id"], self._ahora())
                msg = "✅ Tu cita fue cancelada."
        except (ErrorValidacion, AccesoDenegado) as exc:
            if flujo != "cancelar" and "horario" in str(exc).lower():
                d.pop("hora", None)
                estado["paso"] = None
                resp, nuevo = self._avanzar(estado, traza, info)
                resp["texto"] = f"⚠️ {exc}\n\n" + resp["texto"]
                return resp, nuevo
            return self._cerrar_flujo(estado, traza, info, f"No pude completar la operación: {exc}")
        return self._cerrar_flujo(estado, traza, info, msg)

    # ------------------------------------------------------------------ salida y registro de uso
    def _salida(self, texto, estado, traza, info, tipo):
        if traza[-1] != estado["estado"]:
            traza.append(estado["estado"])
        sesion = hashlib.sha256(estado["sesion"].encode()).hexdigest()[:12]
        self.conn.execute(
            """INSERT INTO consultas_asistente(fecha, sesion_anonima, intencion_regla, intencion_ml, confianza_ml,
                                               decision, alarma, derivada, longitud) VALUES (?,?,?,?,?,?,?,?,?)""",
            (self._ahora().isoformat(sep=" "), sesion, info["intencion_regla"], info["intencion_ml"], info["confianza"],
             info["decision"], info["alarma"], info["derivada"], info.get("longitud", 0)))
        resp = {"texto": texto, "tipo": tipo, "estado": estado["estado"], "traza": traza,
                "decision": info["decision"], "intencion_regla": info["intencion_regla"],
                "intencion_ml": info["intencion_ml"], "confianza_ml": info["confianza"]}
        return resp, estado
