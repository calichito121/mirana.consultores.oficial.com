"""Catálogo inicial EDITABLE (servicios, horarios, preguntas frecuentes, reglas y signos de alarma).

IMPORTANTE: son valores de ejemplo para demostrar el sistema. La obstetra debe revisarlos y
ajustarlos desde el panel de administración antes de un uso real. Los textos relacionados con
salud (signos de alarma, preparación) deben ser validados por la profesional.
"""
from __future__ import annotations

SERVICIOS_ANTERIORES = ["Control prenatal", "Ecografía obstétrica", "Seguimiento del puerperio", "Planificación familiar",
                        "Prevención ginecológica (Papanicolaou)"]
_PREP = "Lleva tu DNI y anota tus dudas para resolverlas en la consulta. Si tienes controles o exámenes anteriores, tráelos. Llega 10 minutos antes."
# Servicios que destaca el perfil de Instagram de @obstetra_sandy. La duración (30 min) es un valor de ejemplo editable.
SERVICIOS = [
    ("Atención del embarazo (control prenatal)", "Seguimiento de tu embarazo con orientación clara y cercana.", 30, _PREP,
     "embarazo; prenatal; control prenatal; gestacion; control del embarazo; gestante; embarazada"),
    ("Preparación para el parto", "Preparación para que llegues al parto con información y confianza.", 30, _PREP,
     "preparacion para el parto; preparacion parto; parto"),
    ("Estimulación prenatal", "Actividades para conectar con tu bebé durante el embarazo.", 30, _PREP,
     "estimulacion prenatal; estimulacion"),
    ("Prevención de cáncer (VPH)", "Prevención y controles a tiempo, con información sobre el VPH.", 30, _PREP,
     "prevencion; cancer; vph; prevencion de cancer"),
    ("Métodos anticonceptivos (control y colocación, DIU)", "Orientación, control y colocación de métodos anticonceptivos, con énfasis en el DIU y sus controles ecográficos.", 30,
     "Lleva tu DNI y anota tus dudas. La obstetra te explicará los detalles del procedimiento al confirmar tu cita. Llega 10 minutos antes.",
     "anticonceptivo; anticonceptivos; metodos anticonceptivos; diu; planificacion familiar; planificacion; colocacion"),
    ("Orientación en salud sexual e ITS", "Orientación sin juicios sobre salud sexual e infecciones de transmisión sexual.", 30, _PREP,
     "salud sexual; its; infecciones de transmision sexual; orientacion"),
    ("Chequeo de salud íntima y femenina", "Controles y chequeos de tu salud íntima en un consultorio seguro.", 30, _PREP,
     "chequeo; salud intima; control ginecologico; control de salud; ginecologico"),
]

# (dia_semana 0=lunes, inicio, fin, minutos por bloque)
DISPONIBILIDAD = [
    (0, "09:00", "13:00", 30), (0, "15:00", "18:00", 30),
    (1, "09:00", "13:00", 30), (1, "15:00", "18:00", 30),
    (2, "09:00", "13:00", 30), (2, "15:00", "18:00", 30),
    (3, "09:00", "13:00", 30), (3, "15:00", "18:00", 30),
    (4, "09:00", "13:00", 30),
    (5, "09:00", "12:00", 30),
]

from config import marca  # noqa: E402

PREGUNTAS_NUEVAS = [
    ("¿Qué servicios ofrece la obstetra?",
     "Atención del embarazo, preparación para el parto, estimulación prenatal, prevención de cáncer (VPH), métodos anticonceptivos (control y colocación, DIU), "
     "orientación en salud sexual e ITS y chequeos de salud íntima y femenina.",
     "que servicios; que ofrece; servicios; que atiende; especialidades"),
    ("¿Colocan el DIU?",
     "Entre los servicios están el control y la colocación de métodos anticonceptivos, especialmente el DIU, con énfasis en los controles ecográficos y en resolver tus dudas. "
     "Reserva una cita y la obstetra te orienta.",
     "diu; colocan el diu; colocacion; dispositivo intrauterino; anticonceptivo"),
    ("¿Atienden temas de ITS y salud sexual?",
     "Sí, hay orientación en salud sexual e ITS, en un consultorio seguro y sin juicios. Para tu caso específico, reserva una cita.",
     "its; salud sexual; infecciones de transmision sexual; orientacion sexual"),
    ("¿Cómo agendo por WhatsApp?",
     f"Escribe al WhatsApp {marca.whatsapp_visible()} y coordina tu cita. También puedes reservar aquí mismo, en la página o conversando con el asistente.",
     "whatsapp; wsp; whats; numero; celular; contacto; telefono; escribir"),
    ("¿La atención es sin juicios?",
     "Sí. La atención es cercana, empática y sin juicios: es un consultorio seguro donde puedes preguntar con confianza.",
     "sin juicios; consultorio seguro; verguenza; confianza; tabu"),
]

PREGUNTAS = [
    ("¿Qué debo llevar a mi cita?",
     "Lleva tu DNI y, si las tienes, tus ecografías, exámenes y registros de controles anteriores. Llega unos 10 minutos antes.",
     "que llevar; que debo llevar; documentos; dni; requisitos"),
    ("¿Cómo cancelo o reprogramo mi cita?",
     "Puedes hacerlo desde la sección 'Mis citas' o escribiéndolo aquí en el chat. Solo puedes modificar tus propias citas.",
     "como cancelo; como reprogramo; cambiar cita; anular cita"),
    ("¿Dónde queda el consultorio?",
     "Mirana Consultores S.A.C. atiende en el distrito de Carabayllo, Lima. Pregunta a la obstetra por la dirección exacta al confirmar tu cita.",
     "donde queda; direccion; ubicacion; donde atienden; carabayllo; como llegar"),
    ("¿El asistente virtual puede diagnosticarme o recetarme?",
     "No. El asistente es un sistema automático que ayuda con citas e información general. No diagnostica, no receta ni recomienda tratamientos. Esas consultas las revisa la obstetra.",
     "asistente; diagnosticar; es una persona; eres un robot; bot; automatico"),
    ("¿Mis datos personales están protegidos?",
     "Tus datos se tratan solo para gestionar tus citas, con tu consentimiento y conforme a la Ley N.° 29733 de Protección de Datos Personales. El registro de uso del asistente se guarda sin tu nombre ni teléfono.",
     "datos; privacidad; proteccion de datos; confidencial; seguridad; ley 29733"),
    ("¿Cuánto dura una consulta?",
     "La duración depende del servicio; en general es de unos 30 minutos. Puedes ver la duración de cada servicio en la sección de servicios.",
     "cuanto dura; duracion; cuanto demora; cuanto tiempo"),
    ("¿Atienden emergencias?",
     "No. Este consultorio atiende con cita previa. Si tienes una urgencia o un signo de alarma, acude de inmediato al establecimiento de salud o servicio de emergencia más cercano.",
     "emergencia; emergencias; urgencia; atienden urgencias; atencion inmediata"),
    ("¿Cómo sé si mi cita fue confirmada?",
     "Al reservar, tu cita queda como 'pendiente' hasta que la obstetra la confirme. Puedes ver el estado en 'Mis citas' o preguntándome por tus citas.",
     "confirmada; confirmacion; estado de mi cita; cita pendiente"),
    ("¿Puedo ir acompañada a mi cita?",
     "Sí, en general puedes asistir acompañada. Si tienes dudas sobre el ingreso de acompañantes a un servicio específico, la obstetra te lo indicará.",
     "acompanada; acompanante; ir con mi pareja; ir con alguien"),
]

CONTENIDOS = [
    ("educativo", "DIU: controles y dudas", "Cómo es el seguimiento del DIU, con énfasis en los controles ecográficos, y cómo resolver tus dudas en consulta.", "🩷", 1),
    ("educativo", "Mitos y verdades sobre el flujo", "Hablamos del flujo con información clara y sin tecnicismos. Ante cualquier molestia, consulta con tu obstetra.", "💧", 2),
    ("educativo", "Las «heridas» del cuello uterino", "Un tema lleno de mitos. En consulta se evalúa cada caso: no te quedes con la duda.", "🌸", 3),
    ("educativo", "Preparación para el parto", "Cómo nos preparamos antes de la llegada de tu bebé para que llegues con más confianza.", "🤰", 4),
    ("educativo", "Estimulación prenatal", "Actividades para conectar con tu bebé durante el embarazo, guiadas por tu obstetra.", "🎵", 5),
    ("educativo", "Prevención del cáncer y VPH", "La prevención empieza con información y controles a tiempo.", "🎗️", 6),
    ("educativo", "Salud sexual sin tabúes", "Orientación en salud sexual e ITS en un consultorio seguro y sin juicios.", "💗", 7),
    ("anuncio", "Pregúntale a nuestro asistente virtual", "Reserva, reprograma o cancela tu cita conversando. Disponible las 24 horas.", "🤖", 1),
    ("anuncio", "Agenda también por WhatsApp", "Escríbenos y coordina tu cita de forma rápida y cercana.", "💬", 2),
]

REGLAS_INTENCION = {'reservar_cita': 'reservar; reservame; agendar; agendame; agenda una cita; sacar cita; sacar una cita; pedir cita; pedir un turno; quiero una cita; necesito una cita; nueva cita; separar cita; programar cita; programar consulta; quisiera una cita; solicitar cita; quiero agendar; quiero un turno; necesito turno; apartar hora; apartar un espacio; anotarme; anotame; inscribirme; inscribo; dar un turno; dame una hora; cupo para consulta', 'reprogramar_cita': 'reprogramar; reprograma; reprogramacion; reagendar; reagenda; reagendame; cambiar mi cita; cambiar la cita; cambiar cita; cambiar mi turno; mover mi cita; mover mi turno; mover la cita; correr mi turno; adelantar mi cita; adelantar mi consulta; postergar mi cita; cambiar fecha; cambiar la fecha; cambiar de dia; cambiar el dia; cambiar la hora; cambiar el horario; cambiar horario; pasar mi cita; otra fecha; nueva fecha; modificar el dia; modificar la hora; cambio de horario', 'cancelar_cita': 'cancelar; cancela; cancelo; cancelen; cancelame; cancelenme; cancelacion; anular; anula; anulo; anulen; anulalo; dar de baja; dame de baja; borra mi cita; borra mi reserva; eliminar mi cita; elimina mi cita; ya no podre ir; ya no ire; ya no asistire; no podre asistir; no puedo asistir; no voy a poder ir; no voy a asistir; no asistire; no ire a mi', 'consultar_horarios': 'horario; horarios; horas de atencion; hora de atencion; a que hora atienden; a que hora cierran; a que hora abren; a que hora empiezan; hasta que hora; desde que hora; que dias atienden; que dias trabajan; que dias puedo ir; trabajan; abren; cierran; atienden los; atienden de; disponibilidad; cupos; cupo libre; hay espacio; hay turnos; turnos libres; hay citas disponibles; que horas hay; cuando atiende; horas en que atiende', 'consultar_servicios': 'servicios; que servicios; que atienden; que ofrecen; que ofrece; tipos de atencion; que atenciones; atenciones disponibles; especialidades; que tipos de cita; que tipo de consultas; que clase de consultas; que prestaciones; prestaciones; catalogo; realizan; hacen; ofrecen; brindan; que hacen; tienen planificacion; tienen servicio', 'preparacion_consulta': 'prepararme; preparo; preparacion; que debo llevar; que debo traer; que llevo; que traigo; que necesito llevar; que necesito traer; que papeles; que documentos; algun documento; ayunas; antes de la consulta; antes de mi cita; antes del control; antes de la ecografia; pasos previos; indicaciones previas; como me preparo; debo llevar; tengo que llevar; tengo que traer; vejiga llena; con cuanta anticipacion; con cuanto tiempo llego; cuanto antes debo llegar', 'consultar_mis_citas': 'mis citas; ver mis citas; ver el estado; estado de mi cita; estado de mi reserva; estado de mis reservas; estado de mi solicitud; proxima cita; proxima consulta; proxima atencion; cuando es mi cita; cuando me toca; que dia me toca; que dia es mi cita; tengo alguna cita; tengo cita; tengo algo agendado; tengo algo pendiente; tengo hora asignada; hora asignada; mis reservas; historial de citas; historial de atenciones; confirmaron; ya confirmaron; esta confirmada; sigue pendiente; citas agendadas; listar mis citas', 'pregunta_frecuente': 'donde queda; donde esta ubicado; donde se ubica; ubicado; direccion; ubicacion; como llego; como se llega; cuanto dura; cuanto demora; cuanto tarda; duracion; la consulta dura; emergencia; urgente; urgentes; urgencias; datos personales; informacion personal; mi informacion; privacidad; confidencial; confidencialidad; acompanada; puedo ir con; puedo entrar; eres un robot; es un robot; una maquina; es una persona; como contacto; telefono; numero de contacto; medios de pago; aceptan tarjeta; se paga; estacionar; estacionamiento', 'saludo_despedida': 'hola; holaa; buenas; buenos dias; buen dia; buenas tardes; buenas noches; gracias; muchas gracias; mil gracias; te agradezco; agradecido; chau; chao; adios; hasta luego; hasta pronto; hasta manana; nos vemos; saludos; que tal; muy amable; ok gracias; feliz dia', 'derivar_revision': 'diagnostico; diagnosticar; receta; recetar; recetame; recetas; medicamento; medicina; remedio; pastilla; pastillas; dosis; tratamiento; antibiotico; ibuprofeno; paracetamol; puedo tomar; que debo tomar; que me recomiendan tomar; resultados de laboratorio; mis analisis; mis resultados; interpretar; explique mis; es grave; estoy embarazada; sera una infeccion; embarazo de riesgo; embarazo riesgoso; hablar con la obstetra; hablar con una persona; que me llame la obstetra; problema de salud; infeccion; ardor al orinar; flujo; examen alterado; examen salio'}

# Signos de alarma de ejemplo (terminología obstétrica de uso común). Deben ser validados y
# ampliados por la obstetra. El sistema prefiere una falsa alarma antes que omitir una real.
TERMINOS_ALARMA = [
    "sangrado", "sangrando", "sangro", "hemorragia", "perdida de liquido", "rompi la fuente",
    "se rompio la fuente", "liquido amniotico", "dolor de cabeza intenso", "dolor fuerte de cabeza",
    "vision borrosa", "veo luces", "zumbido en los oidos", "hinchazon repentina", "convulsion",
    "convulsiones", "fiebre alta", "dolor abdominal intenso", "dolor fuerte de barriga",
    "no siento al bebe", "bebe no se mueve", "dejo de moverse", "contracciones",
    "dificultad para respirar", "me falta el aire", "desmayo", "me desmaye", "dolor en el pecho",
    "vomitos constantes",
    # Variantes coloquiales (ampliación tras medir la sensibilidad con frases no incluidas en el catálogo inicial)
    "sangre", "manchando", "coagulos", "perdiendo liquido", "sale liquido", "sale un liquido", "me sale liquido",
    "borroso", "borrosa", "lucecitas", "luces brillantes", "zumban los oidos", "zumbido de oidos",
    "no se mueve", "no se ha movido", "casi no se mueve", "no siento a mi bebe", "no he sentido", "no lo siento",
    "fiebre", "respirar", "me ahogo", "pecho", "convulsionando", "se hincho la cara", "cara hinchada",
    "desmayarme", "desmayada", "dolor insoportable", "barriga muy dura", "barriga dura", "dolor muy fuerte",
    "me duele mucho la barriga", "me duele muchisimo la barriga", "duele mucho la barriga",
    "vomito todo", "no retengo", "corazon late rapido", "late rapido el corazon",
]


def actualizar_catalogo(conn) -> bool:
    """Pasa una base que aún tiene el catálogo anterior al de la obstetra (una sola vez, sin borrar nada).

    Inserta los servicios y preguntas nuevos y DESACTIVA (no elimina) los servicios del catálogo anterior.
    Solo actúa si todavía existe algún servicio anterior y no existe ninguno de los nuevos.
    """
    nombres = {r[0] for r in conn.execute("SELECT nombre FROM servicios")}
    nuevos = {n for (n, *_rest) in SERVICIOS}
    if nombres & nuevos or not (nombres & set(SERVICIOS_ANTERIORES)):
        return False
    conn.executemany(
        "INSERT OR IGNORE INTO servicios(nombre, descripcion, duracion_min, preparacion, palabras_clave) VALUES (?,?,?,?,?)", SERVICIOS)
    for nombre in SERVICIOS_ANTERIORES:
        conn.execute("UPDATE servicios SET activo=0 WHERE nombre=?", (nombre,))
    return True


def cargar_catalogo_inicial(conn) -> None:
    """Inserta el catálogo solo en las tablas vacías (no pisa los cambios del administrador)."""
    def vacia(tabla: str) -> bool:
        return conn.execute(f"SELECT COUNT(*) FROM {tabla}").fetchone()[0] == 0  # tabla fija, no input

    if vacia("servicios"):
        conn.executemany(
            "INSERT INTO servicios(nombre, descripcion, duracion_min, preparacion, palabras_clave) VALUES (?,?,?,?,?)",
            [(n, d, m, p, k) for (n, d, m, p, k) in SERVICIOS])
    if vacia("disponibilidad"):
        conn.executemany(
            "INSERT INTO disponibilidad(dia_semana, hora_inicio, hora_fin, minutos_bloque) VALUES (?,?,?,?)",
            DISPONIBILIDAD)
    if vacia("preguntas_frecuentes"):
        conn.executemany(
            "INSERT INTO preguntas_frecuentes(pregunta, respuesta, palabras_clave) VALUES (?,?,?)", PREGUNTAS_NUEVAS + PREGUNTAS)
    else:  # bases ya existentes: agrega las preguntas nuevas que falten (por texto de la pregunta)
        existentes = {r[0] for r in conn.execute("SELECT pregunta FROM preguntas_frecuentes")}
        conn.executemany("INSERT INTO preguntas_frecuentes(pregunta, respuesta, palabras_clave) VALUES (?,?,?)",
                         [q for q in PREGUNTAS_NUEVAS if q[0] not in existentes])
    if vacia("contenidos"):
        conn.executemany("INSERT INTO contenidos(tipo, titulo, resumen, etiqueta, orden) VALUES (?,?,?,?,?)", CONTENIDOS)
    if vacia("reglas_intencion"):
        conn.executemany(
            "INSERT INTO reglas_intencion(intencion, palabras_clave) VALUES (?,?)",
            list(REGLAS_INTENCION.items()))
    if vacia("terminos_alarma"):
        conn.executemany("INSERT INTO terminos_alarma(termino) VALUES (?)", [(t,) for t in TERMINOS_ALARMA])
