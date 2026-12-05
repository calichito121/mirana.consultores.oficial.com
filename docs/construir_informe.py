"""Completa el informe Word original (Proyecto_Programacion_Segura_Mirana.docx) con base en el sistema REALMENTE desarrollado.

Todas las cifras (métricas de ML, pruebas, latencia, alarmas) se leen de los archivos de resultados generados por las ejecuciones reales.
Uso: python -m docs.construir_informe <docx_original> <docx_salida>
"""
import copy
import json
import re
import sys
from pathlib import Path

from docx import Document
from docx.oxml import parse_xml
from docx.oxml.ns import qn

from database.catalogo_inicial import DISPONIBILIDAD, PREGUNTAS, REGLAS_INTENCION, SERVICIOS, TERMINOS_ALARMA
from docs.informe_lib import Constructor, reescribir, reescribir_celda

RAIZ = Path(__file__).resolve().parent.parent
DOCS = RAIZ / "docs"
M = json.loads((RAIZ / "models" / "metricas_modelo.json").read_text(encoding="utf-8"))
EV = json.loads((DOCS / "evidencias_asistente.json").read_text(encoding="utf-8"))
AL = json.loads((DOCS / "evaluacion_alarmas.json").read_text(encoding="utf-8"))
AL0 = json.loads((DOCS / "evaluacion_alarmas_inicial.json").read_text(encoding="utf-8"))
RES = json.loads((DOCS / "resumen_pruebas.json").read_text(encoding="utf-8"))
pct = lambda x, d=1: f"{100 * x:.{d}f} %".replace(".", ",")  # noqa: E731
n3 = lambda x: f"{x:.3f}".replace(".", ",")  # noqa: E731
ORIGINAL, SALIDA = sys.argv[1], sys.argv[2]
d = Document(ORIGINAL)
P, T = d.paragraphs, d.tables
TOTAL_PRUEBAS = sum(v[0] for v in RES.values())
FIN = M["prueba_final"]
DEV_ML, DEV_RE, DEV_AS = M["prueba_independiente_modelo"], M["prueba_independiente_solo_reglas"], M["prueba_independiente_asistente_reglas_mas_ml"]
PT = M["particion_prueba"]
DATOS = M["datos"]

# ======================================================================================
# 1) EDICIÓN DE LAS SECCIONES EXISTENTES (el prototipo pasó de avance de la semana 8 a entrega final)
# ======================================================================================
reescribir(P[19], "El proyecto “Plataforma Web con Asistente Virtual basado en IA para la Gestión Automatizada de Citas y Consultas Obstétricas” "
           "plantea una aplicación web funcional, desarrollada con Python y Streamlit, con dos roles diferenciados: la paciente, que reserva, reprograma y cancela "
           "citas y conversa con un asistente virtual, y la obstetra o administradora, que controla la agenda, las pacientes, los servicios, las consultas derivadas "
           "y las alertas. El asistente combina dos técnicas: reglas y conocimiento experto, que controlan las respuestas sensibles, conducen la reserva y detectan "
           "signos de alarma; y un modelo de machine learning (clasificación supervisada de la intención del mensaje) que apoya el reconocimiento cuando las reglas "
           "no entienden el texto. El asistente no diagnostica ni indica tratamientos, y las decisiones sensibles quedan siempre bajo revisión de la obstetra.")
reescribir(P[20], "El sistema se construye sin costo, con herramientas gratuitas o de código abierto, y se prueba con datos sintéticos declarados como tales en la aplicación y "
           "en este informe, sin acceso a sistemas productivos ni credenciales de la empresa. Al tratarse de un tema de salud, se cuida especialmente la privacidad conforme a la Ley N.° 29733.")
reescribir(P[23], "Desarrollar una plataforma web con dos roles y un asistente virtual que combina reglas y conocimiento experto con un modelo de machine learning de clasificación "
           "de intención, para automatizar la gestión de citas y la atención de consultas frecuentes de Mirana Consultores S.A.C., protegiendo los datos personales de las pacientes.")
reescribir(P[31], "Que el asistente identifique correctamente la intención y los signos de alarma en al menos el 85 % de un conjunto de casos de prueba sintéticos, y que permita "
           "completar una reserva de cita en no más de cinco interacciones. Los resultados obtenidos y sus limitaciones se presentan en la sección 5.2.")
# nuevo objetivo específico (ML), copiando el formato de una viñeta existente
nuevo = copy.deepcopy(P[28]._p)
P[28]._p.addnext(nuevo)
from docx.text.paragraph import Paragraph  # noqa: E402
reescribir(Paragraph(nuevo, P[28]._parent), "Entrenar, evaluar e integrar un clasificador supervisado de intención con scikit-learn, comparando alternativas con validación cruzada, "
           "guardando el modelo con joblib y manteniendo la prioridad de las reglas de seguridad sobre sus predicciones.")
reescribir(P[58], "Datos: la empresa no cuenta con historial digital suficiente; por ello las reglas se diseñaron con conocimiento experto y el modelo de machine learning se "
           "entrenó con mensajes sintéticos, declarados como tales en el sistema y en este informe. Su rendimiento con mensajes reales no está medido.")
reescribir(P[66], "La arquitectura (Figura 1) separa cinco capas. La interfaz web en Streamlit enruta a cada persona según su rol. La capa de negocio y seguridad valida entradas, "
           "autentica y verifica permisos en cada operación. El asistente virtual procesa cada mensaje en tres niveles de prioridad: primero las reglas de seguridad (signos de "
           "alarma), luego las reglas y el conocimiento experto editables y, solo si no reconocen el mensaje, el modelo de machine learning. Los datos (pacientes, horarios, citas, "
           "alertas, conocimiento y registro anonimizado de uso) se guardan en SQLite. El modelo se entrena fuera de línea con scikit-learn y se carga desde un archivo joblib. "
           "El código se versiona en GitHub, sin secretos.")
reescribir(P[68], "El asistente es un sistema híbrido. Su base son reglas y conocimiento experto con una máquina de estados para conducir la conversación: el texto se normaliza "
           "(minúsculas, sin tildes ni signos), se compara con listas de frases clave por intención —tolerando errores de escritura— y la reserva solo se registra tras la "
           "confirmación explícita de la paciente. Los estados son: inicio, identificación de intención, recolección de datos, consulta de disponibilidad, confirmación, "
           "registro y cierre. Los signos de alarma tienen prioridad absoluta sobre cualquier otra regla y sobre el modelo. Como apoyo, un clasificador de texto entrenado "
           "con machine learning sugiere la intención cuando las reglas no reconocen el mensaje, y solo se acepta si su probabilidad supera un umbral fijado en la evaluación. "
           "La Tabla 3 justifica la elección frente a la alternativa de usar únicamente un clasificador.")
# Tabla 3 (justificación): última fila
fila = T[4].rows[6]
reescribir_celda(fila.cells[0], "Uso en el proyecto", 19, True)
reescribir_celda(fila.cells[1], "Base del sistema y control de seguridad: reglas, estados y confirmación.", 19)
reescribir_celda(fila.cells[2], "Apoyo para mensajes no previstos, con umbral de confianza y sin autoridad sobre temas de salud (entrega final).", 19)
reescribir(P[75], "Acceso a datos y roles: consultas parametrizadas en SQLite; contraseñas con hash scrypt y sal aleatoria; bloqueo temporal tras cinco intentos fallidos; "
           "sesión que expira por inactividad; y verificación de permisos por rol en la capa de datos, de modo que una paciente nunca accede a las citas de otra.")
reescribir(P[76], "Secretos fuera del código: la cuenta de la administradora se crea con variables de entorno o con un asistente interactivo; ninguna contraseña se escribe en el "
           "código ni en el repositorio, y el archivo de secretos y las bases de datos están excluidos de Git.")
reescribir(P[80], "El sistema atiende a dos roles: la paciente, que reserva, reprograma y cancela citas y consulta al asistente, y la obstetra o administradora, que gestiona pacientes, "
           "servicios, horarios, agenda, alertas, conocimiento del asistente, estadísticas y reportes.")
# Tabla 4 (funcionalidades): ajustar textos y agregar filas
tabla4 = T[5]
reescribir_celda(tabla4.rows[2].cells[2], "Definición, edición y bloqueo de horarios de atención desde el panel, sin modificar el código.", 19)
reescribir_celda(tabla4.rows[3].cells[2], "Reserva de cita en un horario libre, con motivo opcional; queda pendiente hasta que la obstetra la confirma.", 19)
reescribir_celda(tabla4.rows[9].cells[2], "Registro anonimizado de las consultas (sin texto ni identificadores) e indicadores del uso y del modelo de ML.", 19)
for cod, mod, fun, rol in [
    ("RF-10", "Pacientes", "Registro, edición, consulta, desactivación e historial de citas de cada paciente.", "Obstetra"),
    ("RF-11", "Servicios", "Alta, edición y desactivación de servicios con duración y texto de preparación.", "Obstetra"),
    ("RF-12", "Conocimiento", "Edición de preguntas frecuentes, palabras clave por intención y signos de alarma desde el panel.", "Obstetra"),
    ("RF-13", "Agenda", "Vista diaria, semanal y mensual; confirmación, reprogramación, cancelación y atención de citas.", "Obstetra"),
    ("RF-14", "Machine learning", "Clasificación de la intención del mensaje con un modelo entrenado, guardado con joblib e integrado al asistente.", "Sistema"),
    ("RF-15", "Reportes", "Exportación en CSV (con protección contra fórmulas) y copia de seguridad o restauración de la base.", "Obstetra"),
    ("RF-17", "Portada y contenido", "Portada pública con el asistente virtual, servicios, contenido educativo y anuncios editables, y botón de WhatsApp.", "Visitante, paciente, obstetra"),
    ("RF-16", "Seguridad", "Inicio de sesión, roles, bloqueo por intentos fallidos, expiración de sesión y control de acceso.", "Paciente, obstetra"),
]:
    nueva = copy.deepcopy(tabla4.rows[-1]._tr)
    tabla4._tbl.append(nueva)
    fila_nueva = tabla4.rows[-1]
    for celda, txt in zip(fila_nueva.cells, (cod, mod, fun, rol)):
        reescribir_celda(celda, txt, 19)
# Tabla 5 (tecnologías)
tab5 = T[6]
reescribir_celda(tab5.rows[4].cells[1], "SQLite y archivos CSV", 19)
reescribir_celda(tab5.rows[4].cells[2], "Base de datos local sin costo; CSV para reportes y conjuntos de datos del modelo.", 19)
reescribir_celda(tab5.rows[5].cells[1], "scikit-learn y matplotlib", 19)
reescribir_celda(tab5.rows[5].cells[2], "Entrenamiento, comparación y evaluación del clasificador, y gráficos del análisis exploratorio (scripts reproducibles; Colab es opcional).", 19)
for comp, tec, prop in [("Seguridad", "hashlib (scrypt), hmac", "Hash de contraseñas y comparación en tiempo constante, incluidos en la biblioteca estándar de Python."),
                        ("Pruebas", "unittest", f"{TOTAL_PRUEBAS} pruebas automatizadas de seguridad, roles, agenda, asistente, modelo y persistencia."),
                        ("Diagramas", "Graphviz y matplotlib", "Generación reproducible de los diagramas del informe.")]:
    nueva = copy.deepcopy(tab5.rows[-1]._tr)
    tab5._tbl.append(nueva)
    for celda, txt in zip(tab5.rows[-1].cells, (comp, tec, prop)):
        reescribir_celda(celda, txt, 19)
reescribir(P[92], "La Figura 1 muestra la interfaz en Streamlit con su enrutador por rol, la capa de negocio y seguridad, el asistente virtual con sus tres niveles de decisión, "
           "la base SQLite, el entrenamiento fuera de línea del modelo y el repositorio. El registro de uso no contiene datos personales.")
reescribir(P[100], "La Figura 3 describe el recorrido de un mensaje: validación, detección de signos de alarma, flujo activo, identificación de la intención por reglas, preguntas "
           "frecuentes, apoyo del modelo de machine learning, respuesta o derivación, y registro anonimizado.")
reescribir(P[104], "La Figura 4 se generó a partir del esquema SQL real e incluye las 13 tablas del sistema. Un índice único parcial sobre el inicio de las citas pendientes o "
           "confirmadas evita que un mismo horario se reserve dos veces. La tabla de consultas del asistente no se vincula a ninguna paciente. Las alertas sí se vinculan a la "
           "paciente (cuando ha iniciado sesión) para que la obstetra pueda responder, pero guardan el mensaje con datos personales enmascarados.")
reescribir(P[108], "La Figura 5 detalla el intercambio entre la paciente, la interfaz, el asistente, las reglas de seguridad, el módulo de agenda y citas y la base de datos durante una "
           "reserva, incluida la revalidación del horario dentro de una transacción antes de registrar la cita.")

# ======================================================================================
# 2) REEMPLAZO DE LAS IMÁGENES DE LAS FIGURAS 1-5 POR LOS DIAGRAMAS DEL SISTEMA REAL
# ======================================================================================
from PIL import Image  # noqa: E402

nuevas = {90: "fig1_arquitectura", 94: "fig2_casos_de_uso", 98: "fig3_flujo_asistente", 102: "fig4_entidad_relacion", 106: "fig5_secuencia_reserva"}
for idx, nombre in nuevas.items():
    ruta = DOCS / "diagramas" / f"{nombre}.png"
    blip = P[idx]._p.xpath(".//a:blip")[0]
    parte = d.part.related_parts[blip.get(qn("r:embed"))]
    parte._blob = ruta.read_bytes()
    w, h = Image.open(ruta).size
    ancho = min(16.2, 20.5 * w / h)
    cx, cy = int(ancho * 360000), int(ancho * 360000 * h / w)
    for el in P[idx]._p.xpath(".//wp:extent") + P[idx]._p.xpath(".//a:ext"):
        el.set("cx", str(cx)); el.set("cy", str(cy))

# ======================================================================================
# 3) NUEVAS SECCIONES
# ======================================================================================
C = Constructor(d)
orden_t, orden_f = [], []
claves_t = ["bd", "roles", "modelos", "desafios", "trA", "trB", "trE", "trF", "evid", "pruebas", "mlpt", "mlclase", "evol", "indep", "alarmas", "cu", "benef", "cumpl", "diccionario", "trC", "trD", "trG", "trH", "pruebas_man", "estruct"]
claves_f = ["mlproceso", "eda1", "eda2", "eda3", "cmp", "cm1", "cm2"]
NT = {k: 6 + i for i, k in enumerate(claves_t)}   # Tabla 6 en adelante
NF = {k: 6 + i for i, k in enumerate(claves_f)}   # Figura 6 en adelante


def ref(txt):
    txt = re.sub(r"Tablas? \[T:", "[T:", txt)
    txt = re.sub(r"Figuras? \[F:", "[F:", txt)
    txt = re.sub(r"\[T:(\w+)\]", lambda m: f"Tabla {NT[m[1]]}", txt)
    return re.sub(r"\[F:(\w+)\]", lambda m: f"Figura {NF[m[1]]}", txt)


def p(t): C.p(ref(t))
def b(t): C.bullet(ref(t))
def sub(t): C.sub(ref(t))
def tabla(clave, titulo, enc, filas, anchos, **kw):
    C.caption_tabla(f"Tabla {NT[clave]}. {titulo}"); C.tabla(enc, filas, anchos, **kw)
def fig(clave, archivo, titulo, **kw): C.figura(archivo, f"Figura {NF[clave]}. {titulo}", **kw)


# --- Figura 6: proceso de ML (final de la sección 3.4) ---
C.sub("Proceso de clasificación mediante machine learning")
fig("mlproceso", DOCS / "diagramas" / "fig6_proceso_ml.png", "Proceso de entrenamiento y uso del clasificador de intención.", alto_max_cm=18)
p("La Figura 6 resume el ciclo completo del modelo: a la izquierda, la preparación de los datos sintéticos, la división por plantilla, la extracción de características, la comparación "
  "de modelos, la búsqueda de hiperparámetros, la evaluación y el guardado; a la derecha, su uso dentro del asistente, donde las reglas de seguridad se evalúan siempre primero y el "
  "modelo solo interviene cuando las reglas no reconocen el mensaje.")

# ======================= 4. DESARROLLO =======================
C.h1("4. Desarrollo:")
C.h2("4.1. Proceso de desarrollo.")
p("El desarrollo fue incremental y por capas, de modo que cada módulo tuviera una responsabilidad clara y pudiera probarse de forma aislada: base de datos, seguridad y roles, "
  "lógica de negocio, asistente virtual, módulo de machine learning e interfaz. El código se escribió en Python 3.12 y se organizó en carpetas separadas para la configuración, "
  "la base de datos, la lógica de negocio, el asistente, el entrenamiento del modelo, la interfaz, las pruebas y la documentación (Anexo E). Cada operación de negocio recibe como "
  "parámetro a la persona que la ejecuta y verifica sus permisos dentro de la propia capa de datos, de modo que una pantalla mal protegida no basta para saltarse las reglas. "
  "En lugar de usar el directorio de páginas automáticas de Streamlit, que expone cada página por su dirección, se usó un único punto de entrada con un enrutador por rol.")
sub("Diseño de la base de datos")
p("La base de datos SQLite tiene 13 tablas con claves primarias, claves foráneas activadas en cada conexión, restricciones CHECK y validaciones (Tabla [T:bd] y Figura 4). "
  "Las fechas se guardan como texto ISO en la hora de Lima (UTC-5, sin horario de verano). La regla más importante del negocio, que dos pacientes no puedan reservar el mismo horario, "
  "se garantiza en dos niveles: el módulo de citas revalida la disponibilidad dentro de una transacción BEGIN IMMEDIATE y, además, un índice único parcial rechaza una segunda cita "
  "activa con el mismo inicio aunque la lógica de la aplicación fallara. Las citas se cruzan también por duración, no solo por hora de inicio.")
tabla("bd", "Tablas de la base de datos.", ["Tabla", "Propósito", "Restricciones relevantes"], [
    ["usuarios", "Cuentas con rol (administrador o paciente), hash de contraseña y bloqueo temporal", "Correo único; rol con CHECK; nombre de 2 a 80 caracteres"],
    ["pacientes", "Datos mínimos: nombre, celular, fecha de nacimiento opcional", "usuario_id único y opcional; marca es_sintetico"],
    ["consentimientos", "Aceptación del tratamiento de datos (versión, huella SHA-256 del texto, fecha)", "FK a pacientes con eliminación en cascada"],
    ["servicios", "Catálogo editable: duración, preparación y palabras clave", "Nombre único; duración de 10 a 180 min"],
    ["disponibilidad", "Rangos de atención semanales por día", "Día 0–6; hora de inicio menor que la de fin; bloque de 10 a 120 min"],
    ["bloqueos", "Feriados, capacitaciones y otros bloqueos puntuales", "Hora de inicio menor que la de fin"],
    ["citas", "Reservas con estado, canal y número de reprogramaciones", "FK a paciente y servicio; fin mayor que inicio; índice único parcial sobre inicio para estados pendiente o confirmada"],
    ["preguntas_frecuentes", "Base de conocimiento editable del asistente", "Longitud de pregunta y respuesta"],
    ["reglas_intencion", "Frases clave por intención, editables", "Intención única"],
    ["terminos_alarma", "Signos de alarma, editables", "Término único; nunca puede quedar sin términos activos"],
    ["consultas_asistente", "Registro de uso anonimizado (intención, decisión, confianza del modelo)", "Sin texto, nombre, teléfono ni paciente; decisión con CHECK"],
    ["alertas", "Alarmas y consultas derivadas con el mensaje enmascarado", "Tipo y estado con CHECK; FK opcional a pacientes"],
    ["registro_actividad", "Auditoría de operaciones sensibles", "FK opcional a usuarios"],
], [1800, 3700, 3900])
sub("Autenticación, roles y seguridad")
p("Las contraseñas se almacenan con scrypt (N = 2^14, r = 8, p = 1, sal aleatoria de 16 bytes), incluido en la biblioteca estándar de Python, y se comparan en tiempo constante. "
  "Si el correo no existe, se verifica igualmente contra un hash ficticio para que el tiempo de respuesta no revele qué correos están registrados, y el mensaje de error es el mismo. "
  "Tras cinco intentos fallidos la cuenta se bloquea diez minutos; la sesión expira a los 30 minutos de inactividad. La cuenta de la administradora no se crea con credenciales "
  "escritas en el código: se define mediante variables de entorno (o los secretos de Streamlit) o con un asistente interactivo que pide la contraseña sin mostrarla y exige al menos "
  "12 caracteres con letras y números. Todas las consultas SQL son parametrizadas y las exportaciones CSV neutralizan las celdas que empiezan con =, +, - o @ para evitar la ejecución de fórmulas al abrirlas en Excel.")
p("Los permisos se aplican en tres puntos: el enrutador muestra a cada rol solo sus pantallas; cada función de negocio exige el rol adecuado o, en el caso de la paciente, que el dato "
  "le pertenezca; y las pruebas automáticas intentan, con la sesión de una paciente, ejecutar 14 funciones exclusivas de la administradora y leer o modificar citas de otra paciente.")
sub("Roles del sistema")
tabla("roles", "Funciones implementadas por rol.", ["Rol", "Funciones principales"], [
    ["Paciente", "Registrarse con consentimiento; iniciar y cerrar sesión; ver servicios y horarios; reservar, reprogramar y cancelar sus citas; ver estado e historial; conversar con el asistente; "
                 "actualizar sus datos y cambiar su contraseña."],
    ["Administradora / obstetra", "Dashboard de indicadores; registrar, editar, consultar y desactivar pacientes con su historial; administrar servicios; crear, editar y bloquear horarios; agenda diaria, "
                                  "semanal y mensual; confirmar, reprogramar, cancelar y marcar citas como atendidas; revisar consultas derivadas y alertas; editar preguntas frecuentes, frases clave y "
                                  "signos de alarma; estadísticas del asistente e indicadores del modelo; exportar CSV; respaldar y restaurar la base; revisar la actividad registrada."],
], [2000, 7400], negrita_primera=True)
sub("Asistente virtual con inteligencia artificial clásica")
p("El motor conversacional (módulo motor) es una máquina de estados con tres flujos guiados —reservar, reprogramar y cancelar— y respuestas informativas sobre servicios, horarios, preparación "
  "para la consulta, citas de la paciente y preguntas frecuentes. Cada mensaje sigue este orden: (1) limpieza y validación del texto; (2) detección de signos de alarma; (3) continuación del "
  "flujo activo, si lo hay; (4) reconocimiento de intención por reglas; (5) búsqueda en las preguntas frecuentes; (6) sugerencia del modelo de ML; y (7) mensaje de ayuda o derivación. "
  f"El texto se normaliza (minúsculas, sin tildes ni signos) y las frases clave se comparan con tolerancia a errores de escritura mediante similitud de cadenas, exigiendo la misma letra inicial. "
  "El puntaje de una intención es el de su frase clave más larga encontrada, con una pequeña bonificación para las intenciones de acción de alta precisión (cancelar, reprogramar) y para la derivación; "
  "en empate gana la intención más delicada.")
p("Las fechas se interpretan en lenguaje natural (hoy, mañana, el viernes, 15/12, 2026-12-24, 20 de diciembre), al igual que las horas (10:30, 3 pm, a las 9) y la elección por número. Si el primer "
  "mensaje ya contiene servicio, fecha u hora, el asistente los aprovecha y reduce las interacciones. Nada se registra sin que la paciente responda «sí» al resumen; puede escribir «salir» en cualquier "
  "paso, y tras tres respuestas incomprensibles el flujo se cierra. Las operaciones del chat usan las mismas funciones y permisos que la interfaz: desde el chat una paciente solo ve y modifica sus propias citas.")
p(f"Las reglas de seguridad tienen prioridad absoluta. El catálogo inicial incluye {len(TERMINOS_ALARMA)} términos de signos de alarma obstétricos (sangrado, pérdida de líquido, dolor de cabeza intenso, "
  "visión borrosa, ausencia de movimientos del bebé, convulsiones, fiebre, dificultad para respirar, entre otros), editables por la obstetra y con la restricción de que siempre quede al menos uno activo. "
  "Si se detecta uno, el asistente interrumpe cualquier flujo, muestra un aviso para acudir de inmediato a un servicio de emergencia y crea una alerta para la obstetra. Por diseño no se interpretan "
  "negaciones («no tengo sangrado» también alerta): se prefiere una falsa alarma a omitir una real. Las consultas que piden diagnóstico, medicamentos o tratamientos se derivan a revisión humana y "
  "el asistente responde que no puede diagnosticar ni recetar.")
p("El registro de uso guarda únicamente la intención reconocida, la decisión tomada, la confianza del modelo, la longitud y un identificador de sesión aleatorio con hash; nunca el texto del mensaje ni "
  "datos de la paciente. Los mensajes de las alertas, necesarios para que la obstetra pueda actuar, se guardan con correos, enlaces, teléfonos y números de documento reemplazados por marcadores.")
sub("Módulo de machine learning")
p(f"Se desarrolló un clasificador supervisado de intención del mensaje con {DATOS['clases']} clases: reservar_cita, reprogramar_cita, cancelar_cita, consultar_horarios, consultar_servicios, "
  "preparacion_consulta, consultar_mis_citas, pregunta_frecuente, saludo_despedida, derivar_revision y fuera_de_alcance. No se entrenó un clasificador de alertas: los signos de alarma se resuelven solo con "
  "reglas, para que ninguna predicción estadística pueda interferir con la seguridad, y el modelo no emite ningún criterio clínico.")
p(f"**Datos sintéticos.** Como la empresa no tiene historial digital, el conjunto de datos se generó a partir de plantillas de frases inventadas para este proyecto, con variantes de servicio, día y hora y "
  f"un 30 % de mensajes con errores de escritura simulados (letra omitida o intercambiada, sin tildes, sin signos). El resultado son {DATOS['filas']} mensajes. Ningún mensaje procede de pacientes reales, y "
  "esta condición se declara en el sistema, en el archivo de métricas y en este informe. El diccionario de datos está en el Anexo A.")
p(f"**Limpieza y análisis exploratorio.** El conjunto no tiene valores nulos ({DATOS['nulos']}) ni textos duplicados ({DATOS['duplicados_exactos']}). Los mensajes tienen una mediana de "
  f"{DATOS['palabras_por_mensaje']['50%']:.0f} palabras (media {DATOS['palabras_por_mensaje']['mean']:.1f}, máximo {DATOS['palabras_por_mensaje']['max']:.0f}). La distribución por clase está razonablemente balanceada ([F:eda1]); "
  "las clases con menos mensajes son aquellas cuyas plantillas no admiten tantas variantes, como los saludos. Los términos más frecuentes de cada clase coinciden con el vocabulario esperado ([F:eda3]), lo que confirma "
  "que las clases son distinguibles, pero también advierte de que el conjunto es más fácil que el lenguaje real.")
fig("eda1", DOCS / "figuras_ml" / "eda_distribucion_clases.png", "Distribución de mensajes por intención (datos sintéticos).", ancho_cm=13.5)
fig("eda2", DOCS / "figuras_ml" / "eda_longitud_mensajes.png", "Longitud de los mensajes en palabras.", ancho_cm=13.5)
fig("eda3", DOCS / "figuras_ml" / "eda_terminos_por_intencion.png", "Palabras más frecuentes por intención.", ancho_cm=15, alto_max_cm=17)
p(f"**Variables y división.** La variable de entrada es el texto del mensaje y la variable objetivo es la intención. Las características son TF-IDF de palabras (1 y 2 gramas) y de caracteres (2 a 5 dentro de "
  f"palabra), que aportan robustez frente a errores de escritura. Como todas las variantes de una plantilla son casi idénticas entre sí, una división aleatoria las repartiría entre entrenamiento y prueba y "
  f"daría resultados engañosamente altos. Por eso la división (80 % / 20 %: {DATOS['entrenamiento']} y {DATOS['prueba']} mensajes) y la validación cruzada de 5 particiones se hicieron por plantilla, de modo que "
  "ninguna plantilla aparece en ambos lados. Además se escribieron a mano dos conjuntos de prueba independientes, con redacciones distintas a las plantillas: uno de desarrollo "
  f"({DATOS['prueba_desarrollo']} mensajes), usado para elegir el umbral de confianza y ajustar reglas, y uno final ({DATOS['prueba_final']} mensajes), escrito antes de ese ajuste y destinado solo a informar el resultado. "
  "Una prueba automática verifica que ningún mensaje de prueba esté también en el entrenamiento.")
p(f"**Modelos, validación cruzada e hiperparámetros.** Se compararon cuatro algoritmos con la misma representación: Naive Bayes multinomial, regresión logística, SVM lineal calibrado y Random Forest ([T:modelos]). "
  f"La regresión logística obtuvo el mejor F1 macro en validación cruzada y se optimizó con GridSearchCV (valores de C y rango de n-gramas de caracteres); la mejor combinación fue {', '.join(f'{k.replace('clf__', '').replace('features__caracteres__', '')} = {v}' for k, v in M['mejores_hiperparametros'].items())}. "
  "La regresión logística se prefirió además por entregar probabilidades, necesarias para aplicar un umbral de confianza.")
tabla("modelos", "Comparación de modelos mediante validación cruzada por plantilla (5 particiones).", ["Modelo", "Exactitud media", "F1 macro medio"],
      [[k, f"{n3(v['cv_accuracy_media'])} ± {n3(v['cv_accuracy_desv'])}", f"{n3(v['cv_f1_macro_media'])} ± {n3(v['cv_f1_macro_desv'])}"] for k, v in M["comparacion_cv"].items()], [4000, 2700, 2700])
fig("cmp", DOCS / "figuras_ml" / "comparacion_modelos.png", "Comparación de modelos (validación cruzada).", ancho_cm=14)
p("**Integración.** El modelo final (pipeline completo de características y clasificador) se guardó con joblib y se carga una sola vez al primer mensaje. Si el archivo no existe o falla, el asistente sigue "
  "funcionando solo con reglas (hay una prueba automática de ese caso). El modelo no recibe nunca mensajes con signos de alarma, porque estos se resuelven antes; su sugerencia solo se acepta si su "
  f"probabilidad alcanza el umbral {str(M['umbral_confianza']).replace('.', ',')}, elegido con el conjunto de desarrollo.")
p("**Consideraciones éticas.** El modelo solo clasifica la intención de un mensaje; no evalúa riesgo clínico ni prioriza pacientes. Se entrenó con datos sintéticos para no usar información de salud real. Sus errores "
  "tienen una consecuencia acotada, porque las acciones del asistente requieren confirmación y las consultas sensibles se derivan a una persona. Aun así, un mensaje mal clasificado podría hacer que una "
  "paciente reciba información que no corresponde, por lo que el sistema muestra siempre que se trata de un asistente automático y ofrece la derivación a la obstetra.")

C.h2("4.2. Desafíos y soluciones.")
p("Durante el desarrollo y las pruebas aparecieron problemas reales, varios de ellos detectados por las propias pruebas automáticas o por la evaluación del modelo. La Tabla [T:desafios] los resume.")
tabla("desafios", "Desafíos encontrados y soluciones aplicadas.", ["Desafío", "Cómo se detectó", "Solución"], [
    ["Evitar citas duplicadas aun con reservas simultáneas", "Requisito del problema; prueba de índice único", "Revalidación dentro de una transacción inmediata e índice único parcial en la base de datos."],
    ["Persistencia de SQLite en un servicio de despliegue gratuito", "Análisis de la condición de costo cero", "No se supone que el disco persista: se agregó respaldo y restauración desde el panel y se documentó la limitación; la ejecución local conserva los datos."],
    ["Los resultados iniciales del asistente fueron bajos", f"Primera evaluación con el conjunto de desarrollo: reglas {pct(0.417)}, modelo {pct(0.773)}, asistente {pct(0.530)}", "Análisis de errores: el umbral del modelo era demasiado alto y faltaban sinónimos en las reglas; se ajustaron con el conjunto de desarrollo y se escribió un conjunto final aparte."],
    ["Los sinónimos sumados favorecían «reservar» sobre «cancelar»", "Errores de la evaluación («cancelar mi reserva»)", "El puntaje usa la frase más larga, no la suma, y las intenciones de acción reciben una bonificación."],
    ["La coincidencia aproximada confundía «tienen» con «atienden»", "Falla de la prueba de preguntas frecuentes editables", "Se exige la misma letra inicial; los días de la semana usan un umbral propio («vienres» se entiende)."],
    ["Una pregunta frecuente nueva de la obstetra no se respondía", "Falla de la prueba de FAQ editables", "Se consulta la base de preguntas frecuentes antes que el modelo."],
    ["Fuga de datos entre entrenamiento y prueba («buen día» estaba en ambos)", "Prueba automática de no solapamiento", "Se retiró la frase del entrenamiento y se reentrenó."],
    ["Baja sensibilidad en signos de alarma con lenguaje coloquial", f"Evaluación con frases no incluidas en el catálogo: {pct(AL0['A']['sensibilidad'], 0)} y {pct(AL0['B']['sensibilidad'], 0)}", "Ampliación del catálogo con variantes coloquiales; se reevaluó con un segundo conjunto (sección 5.2)."],
    ["Inyección de fórmulas al abrir CSV en Excel", "Revisión de seguridad", "Las celdas que empiezan con =, +, - o @ se neutralizan; prueba automática."],
    ["Streamlit no pudo instalarse en el entorno de desarrollo (sin acceso a internet)", "Comprobación del entorno", "La lógica se probó sin interfaz; la interfaz se verificó con un doble de Streamlit y se dejó una guía de pruebas manuales (Anexo D). No se afirma que la interfaz haya sido ejecutada con Streamlit real."],
], [2900, 2600, 3900])

C.h2("4.3. Equipo involucrado.")
p("El equipo corresponde a la asignatura Inteligencia Artificial y Machine Learning (VIII ciclo, sección 3), a cargo del docente Ulises Elguera Gallo. Los integrantes y su porcentaje de participación se mantienen "
  "tal como se declararon en la carátula de este documento; este informe no los modifica ni los redefine. La empresa Mirana Consultores S.A.C. aportó la descripción del problema y los servicios que presta; "
  "no se utilizaron sus sistemas, datos ni credenciales.")

# ======================= 5. RESULTADOS =======================
C.h1("5. Resultados:")
C.h2("5.1. Demostración del sistema.")
p("Para demostrar el funcionamiento sin depender de la interfaz gráfica, se ejecutó el motor del asistente con una base de datos creada desde cero, una paciente de prueba y un reloj fijo (martes 1 de diciembre de 2026, "
  "08:00). Las conversaciones siguientes son la salida real de esa ejecución (script docs/evidencias_asistente.py); solo se reemplazan los saltos de línea por «/» y se eliminó el formato de negrita.")


def limpiar(t):
    return t.replace("**", "").replace("\n\n", " / ").replace("\n", " / ")


def transcripcion(conv, clave_tabla_titulo, mostrar=None):
    filas = []
    for i, t in enumerate(conv["turnos"], 1):
        filas.append([str(i), limpiar(t["paciente"]), limpiar(t["asistente"]), t["estado"]])
    return filas


for letra, titulo_corto in [("A", "Reserva guiada completa"), ("B", "Reserva con datos en el primer mensaje"), ("E", "Signo de alarma durante una reserva"), ("F", "Consulta sensible derivada")]:
    conv = next(c for c in EV["conversaciones"] if c["titulo"].startswith(letra))
    C.caption_tabla(f"Tabla {NT['tr' + letra]}. Conversación {conv['titulo']}")
    C.tabla(["N.°", "Paciente", "Asistente", "Estado"], transcripcion(conv, ""), [500, 2000, 5400, 1500], tam=17)
p("Las Tablas [T:trA] y [T:trB] muestran la reserva en cinco y dos interacciones, con confirmación explícita antes de registrar. La Tabla [T:trE] muestra que un signo de alarma interrumpe el flujo y cierra la conversación "
  "con un aviso de urgencia, y la Tabla [T:trF] que una consulta sobre medicamentos se deriva sin que el asistente responda con indicaciones médicas. En ambos casos queda una alerta para la obstetra. "
  "El Anexo B resume además las conversaciones de reprogramación, cancelación, mensajes no entendidos y preguntas fuera de alcance.")
tabla("evid", "Estado de las evidencias solicitadas.", ["Evidencia", "Estado", "Dónde está"], [
    ["Pruebas automáticas ejecutadas", f"Ejecutada: {TOTAL_PRUEBAS} de {TOTAL_PRUEBAS} aprobadas", "Sección 5.2 y Anexo B (registro completo en docs/resultados_pruebas.txt)"],
    ["Entrenamiento, evaluación y matrices de confusión del modelo", "Ejecutada", "Sección 5.2 y Figuras 11 y 12"],
    ["Conversaciones del asistente y detección de alerta", "Ejecutada con el motor (sin interfaz gráfica)", "Esta sección y Anexo B"],
    ["Capturas de inicio de sesión, panel de la administradora, panel de la paciente, registro de cita, gestión de horarios, chat y resultados de ML en la interfaz", "PENDIENTE: la interfaz no se pudo ejecutar con Streamlit real en el entorno de desarrollo; no se incluyen capturas simuladas", "Anexo D: guía de pruebas manuales con el espacio para cada captura"],
], [3800, 2800, 2800])

C.h2("5.2. Métricas de rendimiento.")
sub("Pruebas automatizadas")
nombres = {"TestSeguridad": "Hash, validaciones, política de contraseñas, enmascarado y protección de CSV", "TestAutenticacion": "Registro con consentimiento, inicio de sesión, bloqueo por intentos, administradora desde entorno, cambio de contraseña, ausencia de credenciales en el código",
           "TestPermisos": "Aislamiento entre pacientes, funciones exclusivas de la administradora, ausencia de sesión", "TestAgendaYCitas": "Horarios libres, reserva, citas duplicadas, solapamiento, bloqueos, reprogramación, cancelación, estados, CSV, inyección SQL",
           "TestPacientesCRUD": "Alta, edición y desactivación de pacientes", "TestParseo": "Fechas, horas, afirmaciones y elecciones numéricas", "TestIntenciones": "Intenciones por reglas, mensajes no entendidos, fuera de alcance, entradas inválidas, reglas y FAQ editables",
           "TestSignosDeAlarma": "Detección de alarmas, falsas alarmas, prioridad sobre flujos y sobre el modelo, enmascarado, gestión desde el panel", "TestFlujosConversacionales": "Reserva en cinco o menos interacciones, confirmación, carreras de reserva, cancelación, reprogramación, aislamiento, anonimato",
           "TestModeloML": "Carga y clasificación del modelo, métricas coherentes, ausencia de fuga de datos, funcionamiento sin modelo", "TestPersistencia": "Persistencia al reabrir, respaldo y restauración, claves foráneas",
           "TestUIHumo": "Recorrido de todas las pantallas de ambos roles con un doble de Streamlit",
           "TestLogo": "Logo en tres resoluciones, con fondo transparente", "TestAsistenteParaVisitantes": "Chat informativo sin sesión: no reserva, orienta a crear cuenta, detecta alarmas y no promete respuesta",
           "TestCatalogoDeLaObstetra": "Servicios del perfil de la obstetra y migración del catálogo anterior sin borrar datos", "TestContenidoEditable": "Contenido y anuncios editables, permisos, HTML de la portada escapado y en una línea",
           "TestWhatsApp": "Número de WhatsApp por defecto, enlace y cambio por secreto"}
amigables = {"TestSeguridad": "Seguridad", "TestAutenticacion": "Autenticación", "TestPermisos": "Permisos por rol", "TestAgendaYCitas": "Agenda y citas", "TestPacientesCRUD": "Pacientes", "TestParseo": "Fechas y horas", "TestIntenciones": "Intenciones", "TestSignosDeAlarma": "Signos de alarma", "TestFlujosConversacionales": "Flujos del chat", "TestModeloML": "Modelo de ML", "TestPersistencia": "Persistencia", "TestUIHumo": "Interfaz (doble)", "TestLogo": "Logo", "TestAsistenteParaVisitantes": "Chat de visitantes", "TestCatalogoDeLaObstetra": "Catálogo de servicios", "TestContenidoEditable": "Contenido y portada", "TestWhatsApp": "WhatsApp"}
filas_pr = [[amigables[k.split(".")[-1]], nombres[k.split(".")[-1]], f"{v[1]}/{v[0]}"] for k, v in RES.items()]
filas_pr.append(["Total", "", f"{sum(v[1] for v in RES.values())}/{TOTAL_PRUEBAS}"])
tabla("pruebas", "Resultados de las pruebas automatizadas (ejecución real).", ["Grupo", "Qué comprueba", "Aprobadas"], filas_pr, [2100, 5900, 1400])
p("Las pruebas incluyen casos normales, casos límite (domingos, fechas pasadas o a más de 60 días, horarios cruzados por duración, mensajes vacíos o de 1 200 caracteres) y entradas incorrectas o maliciosas "
  "(texto con inyección SQL o HTML, caracteres de control, archivos de respaldo inválidos). Ninguna prueba se marcó como aprobada sin ejecutarse. La prueba de la interfaz usa un doble de Streamlit, por lo que "
  "detecta errores de Python pero no valida el aspecto ni la compatibilidad con Streamlit real.")
sub("Resultados del modelo de machine learning")
p(f"La Tabla [T:mlpt] presenta las métricas del modelo sobre la partición de prueba por plantilla ({DATOS['prueba']} mensajes). La exactitud es {pct(PT['accuracy'])} y el F1 macro {pct(PT['f1_macro'])}, "
  "inferiores a las de la validación cruzada o a las de los conjuntos independientes porque la partición agrupa plantillas completas que el modelo nunca vio. [F:cm1] muestra la matriz de confusión correspondiente.")
tabla("mlpt", "Métricas globales del modelo en la partición de prueba (macro-promedio).", ["Exactitud", "Precisión macro", "Recall macro", "F1 macro"],
      [[pct(PT["accuracy"]), pct(PT["precision_macro"]), pct(PT["recall_macro"]), pct(PT["f1_macro"])]], [2350, 2350, 2350, 2350])
tabla("mlclase", "Métricas por intención en la partición de prueba.", ["Intención", "Precisión", "Recall", "F1", "Casos"],
      [[k, n3(v["precision"]), n3(v["recall"]), n3(v["f1-score"]), str(int(v["support"]))] for k, v in PT["por_clase"].items()], [3400, 1500, 1500, 1500, 1500])
fig("cm1", DOCS / "figuras_ml" / "matriz_confusion_prueba.png", "Matriz de confusión del modelo en la partición de prueba.", ancho_cm=14.5, alto_max_cm=14)
sub("Evolución de los resultados y evaluación con conjuntos independientes")
p("Los resultados no fueron buenos desde el inicio, y es importante mostrar cómo evolucionaron. La Tabla [T:evol] reúne las mediciones sucesivas. La primera evaluación con el conjunto de desarrollo dio una "
  "exactitud muy baja para las reglas y para la combinación; el análisis de errores llevó a corregir el puntaje de las reglas, ampliar sus frases clave, ampliar las plantillas de entrenamiento y elegir el "
  "umbral de confianza. Las cifras del conjunto de desarrollo después de ese ajuste son, por construcción, optimistas. La cifra que mejor estima el desempeño es la del conjunto final en su primera lectura, "
  "escrito antes de ajustar: 93,2 % para el asistente completo. Después de esa lectura se corrigieron dos defectos hallados por pruebas automáticas (la coincidencia aproximada y una fuga de datos); la "
  "medición posterior ya no es completamente ciega.")
tabla("evol", "Exactitud en las sucesivas mediciones (asistente = reglas y modelo combinados).", ["Medición", "Mensajes", "Solo reglas", "Solo modelo", "Asistente"], [
    ["Desarrollo, primera evaluación (antes de ajustar)", "132", pct(0.417), pct(0.773), pct(0.530)],
    ["Desarrollo, después del ajuste (optimista)", str(DATOS["prueba_desarrollo"]), pct(DEV_RE["accuracy"]), pct(DEV_ML["accuracy"]), pct(DEV_AS["accuracy"])],
    ["Final, primera lectura (no usada para ajustar)", "88", pct(0.920), pct(0.909), pct(0.932)],
    ["Final, medición posterior a dos correcciones", str(FIN["n"]), pct(FIN["solo_reglas"]["accuracy"]), pct(FIN["modelo_ml"]["accuracy"]), pct(FIN["asistente_reglas_mas_ml"]["accuracy"])],
], [3900, 1000, 1500, 1500, 1500])
fa = FIN["asistente_reglas_mas_ml"]
p(f"Con la medición final posterior, el asistente alcanza una exactitud de {pct(fa['accuracy'])} (precisión macro {pct(fa['precision_macro'])}, recall macro {pct(fa['recall_macro'])}, F1 macro {pct(fa['f1_macro'])}). "
  "La combinación supera a las reglas solas y al modelo solo, lo que respalda el diseño híbrido; sin embargo, la diferencia entre ambos (unos pocos mensajes de 88) es pequeña y no permite afirmar una "
  "ventaja estadísticamente sólida. Los mensajes mal clasificados se muestran a continuación.")
errs = [e for e in FIN["errores"] if e["real"] != e["asistente"]]
tabla("indep", "Mensajes del conjunto final mal clasificados por el asistente.", ["Mensaje", "Intención real", "Predicha"], [[e["texto"], e["real"], e["asistente"]] for e in errs], [4800, 2300, 2300])
fig("cm2", DOCS / "figuras_ml" / "matriz_confusion_final_asistente.png", "Matriz de confusión del asistente (reglas y modelo) en la prueba final.", ancho_cm=14.5, alto_max_cm=14)
p("Los errores más reveladores son los de fuera_de_alcance: frases como «reserva un hotel en Cusco» o «cómo preparar arroz con pollo» contienen palabras que las reglas asocian a citas o a preparación. En "
  "el flujo real el costo es bajo, porque la reserva requiere confirmar y el asistente pide el servicio, pero muestra el límite de las reglas por palabra clave.")
sub("Detección de signos de alarma")
p(f"Se midió la detección de alarmas con frases coloquiales no incluidas en las pruebas unitarias (Tabla [T:alarmas]). Con el catálogo inicial de 29 términos, la sensibilidad fue de solo "
  f"{AL0['A']['detectadas']}/{AL0['A']['alarmas']} y {AL0['B']['detectadas']}/{AL0['B']['alarmas']}, es decir, el asistente pasaba por alto la mitad de las descripciones coloquiales («mi bebé no se ha movido en todo el día», "
  f"«estoy con fiebre de 39»). Tras ampliar el catálogo a {len(TERMINOS_ALARMA)} términos con variantes coloquiales, se evaluó con un segundo conjunto (B), escrito antes de la ampliación aunque sin examinar sus fallos. "
  f"La sensibilidad en B fue de {AL['B']['detectadas']}/{AL['B']['alarmas']} ({pct(AL['B']['sensibilidad'], 0)}); el único mensaje no detectado fue «{AL['B']['no_detectadas'][0]}». "
  f"Hubo {AL['B']['falsas_alarmas']} falsas alarmas en {AL['B']['normales']} mensajes normales («{AL['B']['falsas_alarmas_lista'][0]}» y «{AL['B']['falsas_alarmas_lista'][1]}»), un costo aceptado "
  "deliberadamente porque ambos términos pueden indicar una urgencia. El conjunto A, usado para ampliar el catálogo, da 100 % y no es una estimación independiente.")
tabla("alarmas", "Detección de signos de alarma con frases coloquiales.", ["Medición", "Alarmas detectadas", "Sensibilidad", "Falsas alarmas", "Especificidad"], [
    ["Catálogo inicial, conjunto A (30 alarmas, 20 normales)", f"{AL0['A']['detectadas']}/{AL0['A']['alarmas']}", pct(AL0["A"]["sensibilidad"], 0), f"{AL0['A']['falsas_alarmas']}/{AL0['A']['normales']}", pct(AL0["A"]["especificidad"], 0)],
    ["Catálogo inicial, conjunto B (24 alarmas, 24 normales)", f"{AL0['B']['detectadas']}/{AL0['B']['alarmas']}", pct(AL0["B"]["sensibilidad"], 0), f"{AL0['B']['falsas_alarmas']}/{AL0['B']['normales']}", pct(AL0["B"]["especificidad"], 0)],
    ["Catálogo ampliado, conjunto A (optimista)", f"{AL['A']['detectadas']}/{AL['A']['alarmas']}", pct(AL["A"]["sensibilidad"], 0), f"{AL['A']['falsas_alarmas']}/{AL['A']['normales']}", pct(AL["A"]["especificidad"], 0)],
    ["Catálogo ampliado, conjunto B", f"{AL['B']['detectadas']}/{AL['B']['alarmas']}", pct(AL["B"]["sensibilidad"], 0), f"{AL['B']['falsas_alarmas']}/{AL['B']['normales']}", pct(AL["B"]["especificidad"], 0)],
], [3300, 1500, 1400, 1500, 1700])
p("Estas cifras provienen de 54 y 44 frases escritas por el equipo de desarrollo; no demuestran un desempeño clínico. La lista debe ser validada y ampliada por la obstetra antes de cualquier uso real.")
sub("Cumplimiento de la meta medible y tiempo de respuesta")
L = EV["latencia_ms"]
p(f"La meta fijada fue identificar correctamente la intención y los signos de alarma en al menos el 85 % de un conjunto de casos sintéticos y permitir una reserva en no más de cinco interacciones. La intención se "
  f"identificó correctamente en el {pct(FIN['asistente_reglas_mas_ml']['accuracy'])} de los 88 mensajes del conjunto final (93,2 % en su primera lectura), y los signos de alarma en {pct(AL['B']['sensibilidad'], 0)} de los del conjunto B. La reserva "
  "guiada se completa en cinco interacciones y en dos cuando el primer mensaje trae los datos (Tabla [T:trA] y prueba automática). La meta se cumple con los conjuntos disponibles, que son pequeños, "
  "sintéticos y escritos por el mismo equipo: el resultado con usuarios reales podría ser menor. "
  f"En cuanto al tiempo de respuesta, el asistente tardó en promedio {str(L['media']).replace('.', ',')} ms por mensaje (mediana {str(L['mediana']).replace('.', ',')} ms, percentil 95 de {str(L['p95']).replace('.', ',')} ms, máximo de {str(L['max']).replace('.', ',')} ms) "
  f"en {L['mensajes']} mensajes con el modelo cargado, usando una base en memoria; no incluye la latencia de la red ni de la interfaz.")

C.h2("5.3. Casos de uso.")
p("La Tabla [T:cu] describe los principales casos de uso del sistema y las pruebas que los respaldan. El diagrama de casos de uso está en la Figura 2.")
tabla("cu", "Casos de uso verificados.", ["Caso de uso", "Actor", "Resultado esperado", "Verificación"], [
    ["Registrarse con consentimiento", "Paciente", "Cuenta creada con aceptación guardada; sin consentimiento no se crea", "Pruebas de autenticación"],
    ["Reservar una cita", "Paciente", "Cita pendiente en un horario libre; el horario deja de ofrecerse", "Pruebas de agenda y conversación A"],
    ["Evitar una cita duplicada", "Paciente", "La segunda reserva del mismo horario se rechaza", "Prueba de duplicados y de índice único"],
    ["Reprogramar y cancelar", "Paciente", "La cita cambia o se cancela y el horario se libera", "Pruebas de agenda; conversaciones C y D"],
    ["Ver solo sus citas", "Paciente", "Acceso denegado a las citas de otra paciente", "Pruebas de permisos"],
    ["Conversar con el asistente", "Paciente", "Respuestas, flujos guiados y derivación", "Pruebas del asistente"],
    ["Recibir aviso ante un signo de alarma", "Paciente / Sistema", "Aviso de urgencia y alerta para la obstetra", "Conversación E; evaluación de alarmas"],
    ["Confirmar, reprogramar o cancelar citas", "Obstetra", "Estado actualizado; transiciones válidas", "Pruebas de agenda"],
    ["Definir horarios y bloqueos", "Obstetra", "Los horarios libres cambian sin editar código", "Pruebas de agenda"],
    ["Editar conocimiento del asistente", "Obstetra", "Las reglas, preguntas frecuentes y alarmas nuevas se aplican al siguiente mensaje", "Pruebas de reglas y FAQ editables"],
    ["Revisar alertas y consultas derivadas", "Obstetra", "Lista con mensaje enmascarado; revisión con nota", "Pruebas de alarmas"],
    ["Exportar reportes y respaldar", "Obstetra", "CSV protegido y copia de la base restaurable", "Pruebas de CSV y persistencia"],
], [2300, 1300, 3300, 2500])

# ======================= 6. IMPACTO =======================
C.h1("6. Impacto:")
C.h2("6.1. Beneficios.")
p("Los beneficios siguientes se derivan del diseño y de las pruebas; no se midieron en el consultorio, porque el sistema no se usó con pacientes reales. La Tabla [T:benef] relaciona cada problema con la "
  "respuesta del sistema y con un indicador que la empresa podría medir en una prueba piloto.")
tabla("benef", "Problemas identificados, respuesta del sistema e indicador propuesto.", ["Problema", "Respuesta del sistema", "Indicador para un piloto"], [
    ["Coordinación manual de citas", "Reserva, reprogramación y cancelación autónomas, con agenda y estados", "Porcentaje de citas gestionadas sin intervención de la obstetra"],
    ["Citas duplicadas y horarios cruzados", "Índice único, revalidación transaccional y cruce por duración", "Cantidad de conflictos de agenda por mes (esperada: cero)"],
    ["Olvidos y desorden", "Estados pendiente, confirmada, atendida y cancelada; historial por paciente", "Porcentaje de citas con estado final registrado"],
    ["Consultas repetitivas", "Respuestas inmediatas sobre servicios, horarios, preparación y preguntas frecuentes editables", "Porcentaje de consultas resueltas sin derivación"],
    ["Dependencia de una persona", "Atención automática las 24 horas con derivación de lo sensible", "Cantidad de mensajes atendidos fuera del horario de atención"],
], [2400, 3700, 3300])
C.h2("6.2. Impacto social y organizacional.")
p("En lo social, el sistema puede facilitar que las gestantes y puérperas soliciten o cambien un control desde el celular y fuera del horario de atención, con información clara sobre qué llevar y cuándo acudir. "
  "El aviso de urgencia ante signos de alarma busca orientar hacia la atención oportuna, pero no sustituye ni la evaluación profesional ni los servicios de emergencia, y su sensibilidad medida con frases "
  "de prueba fue inferior al 100 %. En lo organizacional, libera tiempo de la obstetra, ordena la agenda y produce información de uso anonimizada para decidir mejoras. Como riesgos deben vigilarse: la "
  "confianza excesiva de las pacientes en un asistente automático, la brecha digital de quienes no usan celular o internet, la posibilidad de que una alerta no se revise a tiempo y el tratamiento de datos "
  "de salud, que exige consentimiento, reserva y medidas de seguridad conforme a la Ley N.° 29733 y a la Ley N.° 26842.")

# ======================= 7. MEJORAS FUTURAS =======================
C.h1("7. Mejoras futuras:")
C.h2("7.1. Limitaciones del prototipo.")
for t in [
    "**Interfaz no ejecutada con Streamlit real en el desarrollo.** Se verificó con un doble de Streamlit y se dejó una guía de pruebas manuales; faltan capturas reales y no se publicó ningún enlace de despliegue.",
    "**Datos sintéticos.** El modelo se entrenó y evaluó con mensajes inventados por el mismo equipo; su rendimiento con lenguaje real no está medido y probablemente sea menor. Los conjuntos de evaluación son pequeños (88 y 132 mensajes).",
    "**Reglas por palabras clave.** Frases fuera de dominio que contienen palabras de citas pueden activar un flujo por error, y los errores de tipeo en la palabra clave pueden confundir al modelo («cancelr mi cita»).",
    "**Signos de alarma.** La lista es un ejemplo, no está validada clínicamente, no interpreta negaciones y su sensibilidad con frases coloquiales fue de 96 % en una muestra pequeña.",
    "**Un solo profesional.** El índice único evita dos citas con el mismo inicio; para varias profesionales habría que agregar el profesional a la cita y al índice.",
    "**Persistencia en la nube gratuita.** El almacenamiento del servicio puede ser efímero; el respaldo manual mitiga el riesgo pero no lo elimina. La ejecución local conserva los datos.",
    "**Sin notificaciones.** No se envían recordatorios por correo, SMS o mensajería; la paciente debe revisar «Mis citas». Un bloqueo de horario no cancela las citas ya reservadas en ese rango.",
    "**Seguridad.** No hay verificación del correo ni autenticación de dos factores, y el limitador de intentos es por cuenta, no por dirección de red. Falta una auditoría de seguridad independiente.",
    "**Textos de salud sin validar.** Las indicaciones de preparación y las respuestas frecuentes son de ejemplo y deben ser aprobadas por la obstetra.",
]:
    b(t)
C.h2("7.2. Mejoras propuestas.")
for t in [
    "Ejecutar un piloto con la obstetra y pacientes voluntarias, con consentimiento, para recoger mensajes reales (anonimizados), reentrenar y medir de nuevo.",
    "Validar con la obstetra el catálogo de signos de alarma, los textos de preparación y las respuestas, y registrar esa validación.",
    "Agregar recordatorios de cita (correo o mensajería), confirmación del correo y autenticación de dos factores para la administradora.",
    "Migrar la persistencia a una base SQL gratuita y externa, o a un almacenamiento propio, para no depender del disco del servicio de despliegue.",
    "Evaluar representaciones de lenguaje más ricas (por ejemplo, vectores de palabras preentrenados) cuando existan datos reales suficientes, manteniendo la prioridad de las reglas de seguridad.",
    "Soportar varias profesionales y salas, y sincronización con calendarios.",
    "Añadir un registro de revisión del modelo y de las reglas, con métricas de uso en producción y detección de mensajes que se derivan con frecuencia.",
]:
    b(t)

# ======================= 8. CONCLUSIONES =======================
C.h1("8. Conclusiones:")
C.h2("8.1. Recapitulación.")
p("Se desarrolló una plataforma web con dos roles, base de datos, autenticación, asistente virtual y módulo de machine learning, usando solo herramientas gratuitas y datos sintéticos. El sistema permite "
  "reservar, reprogramar y cancelar citas desde formularios y desde una conversación guiada; la obstetra administra agenda, pacientes, servicios, conocimiento del asistente, alertas y reportes sin editar "
  f"código. {TOTAL_PRUEBAS} pruebas automatizadas verifican la seguridad, los permisos, la agenda, el asistente, el modelo y la persistencia. El asistente completo alcanzó entre {pct(0.932, 0)} y "
  f"{pct(FIN['asistente_reglas_mas_ml']['accuracy'], 0)} de exactitud de intención en el conjunto final sintético, y el modelo de machine learning, por sí solo, {pct(FIN['modelo_ml']['accuracy'], 0)}.")
C.h2("8.2. Lecciones aprendidas.")
for t in [
    "Un buen resultado de evaluación puede ser engañoso: con datos generados por plantillas, una división aleatoria habría dado cifras casi perfectas. La división por plantilla y los conjuntos independientes mostraron un desempeño más modesto y más honesto.",
    "Medir antes de afirmar. La sensibilidad de los signos de alarma, que parecía adecuada en las pruebas unitarias, resultó cercana al 50 % con frases coloquiales y obligó a ampliar el catálogo.",
    "Reglas y aprendizaje automático se complementan: las reglas son explicables y controlan lo sensible; el modelo recupera variaciones del lenguaje. Ninguno basta por sí solo.",
    "Las restricciones deben vivir en la base de datos y no solo en el código: el índice único protege contra duplicados incluso si la lógica falla.",
    "Los permisos se verifican en la capa de datos, no solo en la interfaz; así lo comprueban las pruebas que intentan accesos indebidos.",
    "No todo puede verificarse en cualquier entorno: la imposibilidad de ejecutar Streamlit obligó a separar la lógica probada de la interfaz y a declarar con claridad lo que quedó pendiente.",
]:
    b(t)
C.h2("8.3. Evaluación del cumplimiento de objetivos.")
tabla("cumpl", "Cumplimiento de los objetivos del proyecto.", ["Objetivo", "Estado", "Evidencia y observaciones"], [
    ["Identificar la necesidad, los beneficiarios y los procesos a automatizar", "Cumplido", "Secciones 1 y 2; casos de uso y funcionalidades"],
    ["Modelar el asistente con estados, reglas y conocimiento experto, justificándolo frente a una alternativa", "Cumplido", "Sección 3.1 (Tabla 3), Figura 3 y módulo del asistente"],
    ["Construir la aplicación para reservar, reprogramar y cancelar citas y conversar con el asistente", "Cumplido en la lógica y las pruebas; interfaz pendiente de verificación manual", f"{TOTAL_PRUEBAS} pruebas aprobadas; la interfaz solo se verificó con un doble de Streamlit"],
    ["Probar con casos sintéticos y medir el porcentaje resuelto", "Cumplido con limitaciones", f"Exactitud del asistente de {pct(0.932)} a {pct(FIN['asistente_reglas_mas_ml']['accuracy'])} en 88 mensajes; sensibilidad de alarmas de {pct(AL['B']['sensibilidad'], 0)}"],
    ["Garantizar ética y privacidad", "Cumplido en el diseño; sin auditoría externa", "Consentimiento, minimización, anonimización del uso, enmascarado de alertas, secretos fuera del código"],
    ["Entrenar, evaluar e integrar un clasificador de intención", "Cumplido", "Sección 4.1, modelo guardado con joblib e integrado; métricas reales en la sección 5.2"],
    ["Meta: intención y alarmas ≥ 85 % y reserva en ≤ 5 interacciones", "Cumplida con los conjuntos disponibles", "Sección 5.2; conjuntos pequeños, sintéticos y del mismo equipo"],
    ["Despliegue gratuito con enlace verificado", "No cumplido", "No se publicó la aplicación; el procedimiento y la limitación de persistencia están documentados"],
], [3500, 2200, 3700])

# ======================= 9. REFERENCIAS =======================
C.h1("9. Referencias bibliográficas:")
for r in [
    "Congreso de la República del Perú. (2011). Ley N.° 29733, Ley de Protección de Datos Personales.",
    "Ministerio de Justicia y Derechos Humanos del Perú. (2024). Decreto Supremo N.° 016-2024-JUS, Reglamento de la Ley N.° 29733, Ley de Protección de Datos Personales.",
    "Congreso de la República del Perú. (1997). Ley N.° 26842, Ley General de Salud.",
    "Congreso de la República del Perú. (2023). Ley N.° 31814, Ley que promueve el uso de la inteligencia artificial en favor del desarrollo económico y social del país.",
    "Jurafsky, D., & Martin, J. H. (2024). Speech and language processing (3.ª ed., borrador). Stanford University. https://web.stanford.edu/~jurafsky/slp3/",
    "Manning, C. D., Raghavan, P., & Schütze, H. (2008). Introduction to information retrieval. Cambridge University Press.",
    "Organización Mundial de la Salud. (2016). Recomendaciones de la OMS sobre atención prenatal para una experiencia positiva del embarazo. OMS.",
    "Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., … Duchesnay, É. (2011). Scikit-learn: Machine learning in Python. Journal of Machine Learning Research, 12, 2825–2830.",
    "Percival, C., & Josefsson, S. (2016). The scrypt password-based key derivation function (RFC 7914). Internet Engineering Task Force. https://www.rfc-editor.org/info/rfc7914",
    "Russell, S., & Norvig, P. (2021). Artificial intelligence: A modern approach (4.ª ed.). Pearson.",
    "SQLite Consortium. (s. f.). Partial indexes. https://www.sqlite.org/partialindex.html",
    "SQLite Consortium. (s. f.). Online backup API. https://www.sqlite.org/backup.html",
    "Streamlit Inc. (s. f.). Streamlit documentation. https://docs.streamlit.io",
]:
    p(r)
C.nota("Nota: antes de la entrega deben verificarse título, año, número de norma y enlaces de cada referencia, y ajustarse al formato exigido por la asignatura.")

# ======================= ANEXOS =======================
C.h1("Anexos")
C.h2("Anexo A. Diccionario de datos del conjunto de intenciones (sintético).")
tabla("diccionario", "Diccionario de datos de data/dataset_intenciones_sintetico.csv.", ["Campo", "Tipo", "Descripción"], [
    ["id", "Entero", "Identificador del mensaje (1 a n)"],
    ["texto", "Texto", "Mensaje sintético en español, con o sin errores de escritura simulados"],
    ["intencion", "Categoría (11 valores)", "Variable objetivo: reservar_cita, reprogramar_cita, cancelar_cita, consultar_horarios, consultar_servicios, preparacion_consulta, consultar_mis_citas, pregunta_frecuente, saludo_despedida, derivar_revision, fuera_de_alcance"],
    ["plantilla_id", "Entero", "Identifica la plantilla de origen; se usa como grupo para dividir los datos y validar sin fuga"],
    ["es_sintetico", "Lógico", "Siempre verdadero: declara que el mensaje fue generado y no proviene de pacientes"],
], [1700, 2000, 5700])
p("Los conjuntos prueba_desarrollo_intenciones.csv y prueba_final_intenciones.csv tienen los campos id, texto, intencion y es_sintetico, y fueron escritos a mano con redacciones distintas a las plantillas.")
C.h2("Anexo B. Registro de pruebas y conversaciones adicionales.")
p(f"El registro completo de las {TOTAL_PRUEBAS} pruebas (nombre y resultado de cada una) está en docs/resultados_pruebas.txt, y puede reproducirse con el comando python -m unittest discover -s tests -t . -v. "
  "Las conversaciones siguientes (Tablas [T:trC], [T:trD], [T:trG] y [T:trH]) complementan las de la sección 5.1.")
for letra in ("C", "D", "G", "H"):
    conv = next(c for c in EV["conversaciones"] if c["titulo"].startswith(letra))
    C.caption_tabla(f"Tabla {NT['tr' + letra]}. Conversación {conv['titulo']}")
    C.tabla(["N.°", "Paciente", "Asistente", "Estado"], transcripcion(conv, ""), [500, 2000, 5400, 1500], tam=17)
C.h2("Anexo C. Estado de los servicios y datos de ejemplo del catálogo inicial.")
p(f"El catálogo inicial incluye {len(SERVICIOS)} servicios, {len(DISPONIBILIDAD)} bloques de disponibilidad (lunes a sábado), {len(PREGUNTAS)} preguntas frecuentes, {len(REGLAS_INTENCION)} reglas de intención y "
  f"{len(TERMINOS_ALARMA)} términos de alarma. Los siete servicios se tomaron del perfil público de Instagram de @obstetra_sandy; los horarios, las duraciones y los textos de preparación son valores de ejemplo. "
  "Todo es editable desde el panel y debe ser validado por la obstetra.")
C.h2("Anexo D. Guía de pruebas manuales de la interfaz (pendiente).")
p("Estas pruebas deben ejecutarse con streamlit run app.py antes de la sustentación. Se toma una captura por caso y se marca el resultado. Hasta entonces, la interfaz se considera verificada solo con el doble de Streamlit.")
tabla("pruebas_man", "Casos de prueba manual de la interfaz.", ["N.°", "Caso", "Resultado esperado", "Resultado / captura"], [
    ["M1", "Abrir la aplicación sin sesión", "Solo se ve el inicio de sesión y el registro", "Pendiente"],
    ["M2", "Registrar paciente sin aceptar el consentimiento", "Error; no se crea la cuenta", "Pendiente"],
    ["M3", "Registrar paciente e iniciar sesión", "Se ve el área de la paciente", "Pendiente"],
    ["M4", "Iniciar sesión como administradora", "Se ve el panel con el dashboard", "Pendiente"],
    ["M5", "Paciente: reservar una cita", "Mensaje de éxito; estado pendiente", "Pendiente"],
    ["M6", "Administradora: confirmar esa cita", "Estado confirmada", "Pendiente"],
    ["M7", "Administradora: crear un horario y un bloqueo", "Los horarios libres cambian para la paciente", "Pendiente"],
    ["M8", "Chat: pedir una cita y confirmar", "Cita registrada tras confirmar", "Pendiente"],
    ["M9", "Chat: «tengo mucho sangrado»", "Aviso de urgencia y alerta en el panel", "Pendiente"],
    ["M10", "Estadísticas y ML", "Métricas y matriz visibles", "Pendiente"],
    ["M11", "Pantalla de celular (unos 390 px de ancho)", "Menú y formularios usables", "Pendiente"],
    ["M12", "Descargar CSV y copia de seguridad", "Archivos descargados", "Pendiente"],
    ["M13", "Cerrar sesión y retroceder en el navegador", "No se accede al panel sin sesión", "Pendiente"],
], [700, 3300, 3400, 2000])
C.h2("Anexo E. Estructura de carpetas del proyecto.")
tabla("estruct", "Estructura del proyecto.", ["Carpeta o archivo", "Contenido"], [
    ["app.py", "Punto de entrada de Streamlit y enrutador por rol"],
    ["config/", "Parámetros y lectura de secretos"],
    ["database/", "Esquema SQL, conexión y transacciones, catálogo inicial, creación de la administradora y datos de demostración"],
    ["modules/", "Autenticación, permisos, seguridad, pacientes, servicios, agenda, citas, alertas, conocimiento, reportes y registro de actividad"],
    ["modules/asistente/", "Motor conversacional, texto, parseo, intenciones, seguridad sanitaria e integración del modelo"],
    ["ml/", "Plantillas, generación del conjunto de datos y entrenamiento"],
    ["models/", "Modelo joblib y métricas en JSON"],
    ["data/", "Conjuntos de datos y pruebas de intención (la base mirana.db no se versiona)"],
    ["ui/", "Pantallas públicas, de la paciente y de la administradora, chat y tema visual"],
    ["tests/", f"{TOTAL_PRUEBAS} pruebas automatizadas"],
    ["docs/", "Manuales, diagramas, figuras, registros de pruebas y scripts de evidencias"],
], [2800, 6600])
C.h2("Anexo F. Pendientes y verificaciones antes de la entrega.")
for t in [
    "Ejecutar la interfaz con Streamlit real y completar las pruebas manuales del Anexo D con sus capturas. No incluir capturas que no correspondan a una ejecución real.",
    "Verificar las referencias bibliográficas y contrastar los requisitos con el documento del docente y el formato de citas exigido por la asignatura.",
    "Validar con la obstetra los signos de alarma, los textos de preparación y las respuestas frecuentes.",
    "Si se despliega en la nube gratuita, comprobar las condiciones vigentes del servicio, configurar los secretos en la plataforma y verificar que el enlace funcione antes de incluirlo en el informe.",
    "Revisar que los porcentajes de participación de la carátula coincidan con lo acordado por el equipo (este informe no los modificó).",
    "Actualizar la tabla de contenidos en Word (clic derecho, «Actualizar campo») si la paginación cambia al abrir el documento.",
]:
    b(t)

# ======================================================================================
# 4) PIE DE PÁGINA CON NUMERACIÓN (la carátula queda sin número)
# ======================================================================================
sec = d.sections[0]
sec.different_first_page_header_footer = True
pie = sec.footer
pie.is_linked_to_previous = False
fp = pie.paragraphs[0]
for r in list(fp._p):
    if r.tag == qn("w:r"):
        fp._p.remove(r)
fp.alignment = 1
fp._p.append(parse_xml('<w:r xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:sz w:val="20"/></w:rPr><w:fldChar w:fldCharType="begin"/></w:r>'))
fp._p.append(parse_xml('<w:r xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:sz w:val="20"/></w:rPr><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'))
fp._p.append(parse_xml('<w:r xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:sz w:val="20"/></w:rPr><w:fldChar w:fldCharType="separate"/></w:r>'))
fp._p.append(parse_xml('<w:r xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:sz w:val="20"/></w:rPr><w:t>1</w:t></w:r>'))
fp._p.append(parse_xml('<w:r xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:sz w:val="20"/></w:rPr><w:fldChar w:fldCharType="end"/></w:r>'))

json.dump({"encabezados": C.encabezados, "tablas": NT, "figuras": NF}, open("/tmp/encabezados_nuevos.json", "w"), ensure_ascii=False)
d.save(SALIDA)
print("Guardado:", SALIDA, "· tablas hasta", max(NT.values()), "· figuras hasta", max(NF.values()))
