"""Genera los diagramas del informe (Graphviz + Matplotlib). Uso: python docs/generar_diagramas.py"""
import re
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

SALIDA = Path(__file__).resolve().parent / "diagramas"
SALIDA.mkdir(exist_ok=True)
ROSA, ROSA_C, VERDE, VERDE_C, GRIS, TXT = "#C45C7A", "#FBEFF2", "#5E9EA0", "#E4F1F1", "#F4F1F2", "#3B2F34"
BASE = f'''graph [fontname="DejaVu Sans", bgcolor="white", pad="0.3"]
node [fontname="DejaVu Sans", fontsize=11, color="{ROSA}", fontcolor="{TXT}"]
edge [fontname="DejaVu Sans", fontsize=10, color="#7a6a71", fontcolor="{TXT}"]'''


def dot(nombre, cuerpo, dpi=170):
    ruta = SALIDA / f"{nombre}.dot"
    ruta.write_text(f"digraph G {{\n{BASE}\n{cuerpo}\n}}", encoding="utf-8")
    subprocess.run(["dot", "-Tpng", f"-Gdpi={dpi}", str(ruta), "-o", str(SALIDA / f"{nombre}.png")], check=True)


# 1) Arquitectura general (formato vertical y compacto) ------------------------------------------------
dot("fig1_arquitectura", f'''
rankdir=TB; nodesep=0.25; ranksep=0.4; size="7.2,10"
node [shape=box, style="rounded,filled", fillcolor="{ROSA_C}", fontsize=13, margin="0.12,0.07"]
edge [fontsize=11]
pac [label="Paciente\\n(navegador / celular)", shape=ellipse, fillcolor="white"]
obs [label="Obstetra / administradora\\n(navegador)", shape=ellipse, fillcolor="white"]
{{rank=same; pac; obs}}
subgraph cluster_ui {{ label="Presentación · Streamlit (app.py, ui/)"; fontsize=13; style="rounded,filled"; fillcolor="#FFFDFD"; color="{ROSA}";
  r [label="Enrutador por rol\\n(sesión e inactividad)"]; vp [label="Área de la paciente"]; va [label="Panel de la obstetra"]; {{rank=same; vp; va}} }}
subgraph cluster_neg {{ label="Negocio y seguridad (modules/)"; fontsize=13; style="rounded,filled"; fillcolor="#FFFDFD"; color="{ROSA}";
  perm [label="permisos.py\\ncontrol por rol"]; auth [label="auth + seguridad\\nscrypt, validación"]; neg [label="pacientes, servicios, agenda,\\ncitas, alertas, reportes"]; {{rank=same; perm; auth}} }}
subgraph cluster_ia {{ label="Asistente virtual (modules/asistente/)"; fontsize=13; style="rounded,filled"; fillcolor="#F4FAFA"; color="{VERDE}";
  seg [label="1. Signos de alarma\\n(prioridad absoluta)", fillcolor="#F6D9DD"]; reg [label="2. Reglas y conocimiento\\nexperto (editables)", fillcolor="{VERDE_C}"];
  ml [label="3. Modelo ML de intención\\n(apoyo, joblib)", fillcolor="{VERDE_C}"]; fsm [label="Máquina de estados\\n(reservar, reprogramar, cancelar)", fillcolor="{VERDE_C}"]; {{rank=same; seg; reg}} {{rank=same; ml; fsm}} }}
db [label="SQLite\\nusuarios, pacientes, citas, servicios, disponibilidad,\\nalertas, FAQ, reglas, uso anonimizado, actividad", shape=cylinder, fillcolor="#FFF6E5"]
subgraph cluster_off {{ label="Fuera de línea"; fontsize=12; style="rounded,dashed"; color="#999999"; tr [label="ml/entrenar.py\\nscikit-learn", fillcolor="#F4F1F2"]; mod [label="models/*.joblib\\n+ métricas JSON", shape=note, fillcolor="#F4F1F2"] }}
pac -> r; obs -> r; r -> vp; r -> va; vp -> perm; va -> perm; perm -> neg; auth -> neg [style=dashed]
vp -> seg [label=" chat"]; seg -> reg [label=" sin alarma"]; reg -> ml [label=" no reconoce"]; reg -> fsm; ml -> fsm; fsm -> neg
neg -> db; seg -> db [label=" alerta", style=dashed]; tr -> mod; mod -> ml [label=" carga", style=dashed]
''')

# 2) Casos de uso (Matplotlib, formato vertical) ---------------------------------------------------------
from matplotlib.patches import Ellipse
fig, ax = plt.subplots(figsize=(8, 10.6)); ax.set_xlim(0, 8); ax.set_ylim(0, 10.6); ax.axis("off")
ax.add_patch(FancyBboxPatch((1.45, 0.15), 5.1, 10.3, boxstyle="round,pad=0.02", fc="white", ec=ROSA, lw=1.2))
ax.text(4, 10.22, "Sistema web de citas y consultas · Mirana", ha="center", fontsize=10, color=TXT, weight="bold")
pacientes = ["Registrarse y aceptar\nconsentimiento", "Iniciar y cerrar sesión", "Ver servicios y\nhorarios libres", "Reservar cita", "Reprogramar o cancelar\nsus citas",
             "Ver estado e historial", "Conversar con el\nasistente virtual"]
admin = ["Gestionar pacientes", "Administrar servicios", "Crear y bloquear horarios", "Ver agenda\n(día, semana, mes)", "Confirmar, reprogramar\ny cancelar citas",
         "Revisar consultas\ny alertas", "Editar FAQ, reglas y\nsignos de alarma", "Ver estadísticas\ny modelo ML", "Exportar CSV y\nrespaldar datos"]
pos = {}
for i, t in enumerate(pacientes):
    y = 9.45 - i * 0.86; pos[t] = (2.9, y)
for i, t in enumerate(admin):
    y = 9.45 - i * 0.86; pos[t] = (5.1, y)
def caso(t, color=ROSA_C, ec=ROSA):
    x, y = pos[t]; ax.add_patch(Ellipse((x, y), 2.0, 0.78, fc=color, ec=ec)); ax.text(x, y, t, ha="center", va="center", fontsize=8.2, color=TXT)
for t in pos: caso(t)
sist = {"Detectar signos\nde alarma": (2.45, 0.95), "Reconocer intención\n(reglas + ML)": (4.0, 1.7), "Derivar a\nrevisión humana": (5.55, 0.95)}
for t, (x, y) in sist.items():
    ax.add_patch(Ellipse((x, y), 1.85, 0.78, fc="#FFF6E5", ec="#C9A24D")); ax.text(x, y, t, ha="center", va="center", fontsize=8, color=TXT)
def actor(x, y, t, fc=VERDE_C, ec=VERDE):
    ax.add_patch(FancyBboxPatch((x - 0.62, y - 0.33), 1.24, 0.66, boxstyle="round,pad=0.03", fc=fc, ec=ec)); ax.text(x, y, t, ha="center", va="center", fontsize=9, color=TXT)
actor(0.75, 6.4, "Paciente"); actor(7.25, 6.0, "Obstetra /\nadministradora"); actor(0.75, 1.1, "Asistente\nvirtual", "#FFF6E5", "#C9A24D")
for t in pacientes: ax.plot([1.37, pos[t][0] - 0.98], [6.4, pos[t][1]], color="#8a7a81", lw=0.8)
for t in admin: ax.plot([6.63, pos[t][0] + 0.98], [6.0, pos[t][1]], color="#8a7a81", lw=0.8)
ax.plot([1.37, 1.52], [1.1, 0.98], color="#8a7a81", lw=0.8); ax.plot([1.37, 3.1], [1.15, 1.6], color="#8a7a81", lw=0.8)
def flecha(a_, b_, texto="", dx=0.05, dy=0.0):
    ax.annotate("", xy=b_, xytext=a_, arrowprops=dict(arrowstyle="->", ls="--", color="#8a7a81", lw=1))
    if texto: ax.text((a_[0] + b_[0]) / 2 + dx, (a_[1] + b_[1]) / 2 + dy, texto, fontsize=7.5, color=TXT)
base = 9.45 - 6 * 0.86 - 0.40   # borde inferior de «Conversar con el asistente»
flecha((3.2, base), (3.75, 2.1), "«include»", dx=0.1)
flecha((2.6, base), (2.45, 1.35), "«include»", dx=-0.75)
flecha((4.7, 1.45), (5.3, 1.3), "«extend»", dx=-0.2, dy=0.28)
flecha((3.4, 0.9), (4.6, 0.9), "«extend»", dy=0.08)
fig.tight_layout(); fig.savefig(SALIDA / "fig2_casos_de_uso.png", dpi=170); plt.close(fig)

# 3) Flujo del asistente ----------------------------------------------------------------------------------
dot("fig3_flujo_asistente", f'''
rankdir=TB; nodesep=0.22; ranksep=0.32; size="7.2,10.2"
node [shape=box, style="rounded,filled", fillcolor="{ROSA_C}", fontsize=13, margin="0.1,0.06"]
edge [fontsize=11]
ini [label="Mensaje de la paciente", shape=ellipse, fillcolor="white"]
val [label="Limpiar y validar el texto"]
alm [label="¿Signo de\\nalarma?", shape=diamond, fillcolor="#F6D9DD", color="#BB4444"]
av [label="Aviso de urgencia + alerta\\n(cancela el flujo) → CIERRE", fillcolor="#F6D9DD", color="#BB4444"]
flu [label="¿Flujo activo?", shape=diamond, fillcolor="{VERDE_C}", color="{VERDE}"]
paso [label="Procesar el paso:\\nservicio/cita → fecha →\\nhorario → CONFIRMACIÓN", fillcolor="{VERDE_C}", color="{VERDE}"]
conf [label="¿Confirma\\ncon «sí»?", shape=diamond, fillcolor="{VERDE_C}", color="{VERDE}"]
reg [label="REGISTRO de la operación\\n(valida permisos y horario)\\n→ CIERRE", fillcolor="{VERDE_C}", color="{VERDE}"]
no [label="No registra nada\\n→ CIERRE", fillcolor="{VERDE_C}", color="{VERDE}"]
reglas [label="IDENTIFICACIÓN DE INTENCIÓN\\npor reglas (texto normalizado,\\ntolerancia a errores)"]
rec [label="¿Reconocida?", shape=diamond]
faq [label="¿Coincide con una\\nFAQ editable?", shape=diamond]
mlq [label="Modelo ML:\\n¿probabilidad ≥ umbral?", shape=diamond, fillcolor="{VERDE_C}", color="{VERDE}"]
resp [label="Responder o iniciar flujo\\n(servicios, horarios, mis citas,\\npreparación, FAQ, saludo)"]
der [label="Derivar a revisión humana\\n(diagnóstico, receta, tratamiento)", fillcolor="#FFF6E5", color="#C9A24D"]
nent [label="No entendido:\\npedir reformular;\\ntras 2 intentos, derivar", fillcolor="#FFF6E5", color="#C9A24D"]
log [label="Registro de uso anonimizado\\n(sin texto ni identificadores)", shape=note, fillcolor="{GRIS}"]
ini -> val -> alm
alm -> av [label=" sí"]; alm -> flu [label=" no"]
flu -> paso [label=" sí"]; paso -> conf; conf -> reg [label=" sí"]; conf -> no [label=" no"]
flu -> reglas [label=" no"]; reglas -> rec
rec -> resp [label=" sí"]; rec -> faq [label=" no"]; faq -> resp [label=" sí"]; faq -> mlq [label=" no"]
mlq -> resp [label=" sí"]; mlq -> nent [label=" no"]; resp -> der [label=" si es\\n sensible", style=dashed]
{{rank=same; av; flu}} {{rank=same; reg; no}} {{rank=same; resp; nent}}
reg -> log [style=dotted]; no -> log [style=dotted]; resp -> log [style=dotted]; nent -> log [style=dotted]
''')

# 4) Modelo entidad-relación (a partir del esquema SQL real) ----------------------------------------
sql = (Path(__file__).resolve().parent.parent / "database" / "schema.sql").read_text(encoding="utf-8")
tablas = re.findall(r"CREATE TABLE IF NOT EXISTS (\w+) \((.*?)\n\);", sql, re.S)
colores = {"usuarios": ROSA_C, "pacientes": ROSA_C, "consentimientos": ROSA_C, "citas": "#FFF6E5", "servicios": "#FFF6E5",
           "disponibilidad": "#FFF6E5", "bloqueos": "#FFF6E5", "preguntas_frecuentes": VERDE_C, "reglas_intencion": VERDE_C,
           "terminos_alarma": VERDE_C, "consultas_asistente": GRIS, "alertas": "#F6D9DD", "registro_actividad": GRIS, "metadatos": GRIS}
nodos = []
fks = []
for nombre, cuerpo in tablas:
    filas = []
    for linea in cuerpo.split("\n"):
        m = re.match(r"\s+(\w+)\s+(INTEGER|TEXT|REAL)(.*)", linea)
        if not m or m[1] in ("CHECK",):
            continue
        col, tipo, resto = m.groups()
        marca = "PK " if "PRIMARY KEY" in resto else ("FK " if "REFERENCES" in resto else "")
        if "REFERENCES" in resto:
            destino = re.search(r"REFERENCES (\w+)", resto)[1]
            fks.append((nombre, destino, col))
        negrita = "<b>" if marca else ""
        cierre = "</b>" if marca else ""
        filas.append(f'<tr><td align="left">{negrita}{marca}{col}{cierre}</td><td align="left"><font color="#777777">{tipo}</font></td></tr>')
    nodos.append(f'{nombre} [shape=none, margin=0, label=<<table border="1" cellborder="0" cellspacing="0" cellpadding="2" color="{ROSA}">'
                 f'<tr><td colspan="2" bgcolor="{colores.get(nombre, "white")}"><b>{nombre}</b></td></tr>{"".join(filas)}</table>>]')
aristas = [f'{o} -> {d} [label="{c}", fontsize=8, arrowhead=tee, arrowtail=crow, dir=both]' for o, d, c in fks]
filas_er = [["usuarios", "pacientes", "consentimientos"], ["citas", "servicios", "alertas"],
            ["disponibilidad", "bloqueos", "registro_actividad"], ["preguntas_frecuentes", "reglas_intencion", "terminos_alarma"],
            ["consultas_asistente"]]
grupos = "\n".join("{rank=same; " + "; ".join(f) + "}" for f in filas_er)
orden = "\n".join(f'{a[0]} -> {b[0]} [style=invis]' for a, b in zip(filas_er, filas_er[1:]))
dot("fig4_entidad_relacion", "rankdir=TB; nodesep=0.3; ranksep=0.55; newrank=true; size=\"7.4,10\"\n" + "\n".join(nodos) + "\n" + grupos + "\n" + "\n".join(aristas) + "\n" + orden, dpi=150)

# 5) Secuencia de reserva (Matplotlib) -------------------------------------------------------------
fig, ax = plt.subplots(figsize=(8.2, 9.4)); ax.set_xlim(0, 8.2); ax.set_ylim(0, 10); ax.axis("off")
actores = ["Paciente", "Interfaz", "Asistente", "Seguridad\nsanitaria", "Agenda\ny citas", "SQLite"]
xs = [0.75, 2.25, 3.75, 5.2, 6.65, 7.6]
for x, a in zip(xs, actores):
    ax.add_patch(FancyBboxPatch((x - 0.52, 9.0), 1.04, 0.8, boxstyle="round,pad=0.05", fc=ROSA_C, ec=ROSA))
    ax.text(x, 9.4, a, ha="center", va="center", fontsize=8.5, color=TXT)
    ax.plot([x, x], [0.3, 9.0], ls="--", lw=0.8, color="#B9A9AF")
msgs = [(0, 1, 8.5, "«quiero una cita…»"), (1, 2, 8.1, "responder()"),
        (2, 3, 7.7, "¿signo de alarma?"), (3, 2, 7.35, "sin alarma", True),
        (2, 4, 6.95, "horarios_libres()"), (4, 5, 6.6, "disponibilidad,\nbloqueos, citas"),
        (5, 4, 6.05, "datos", True), (4, 2, 5.75, "lista de horarios", True),
        (2, 1, 5.4, "horarios (DISPONIBILIDAD)", True), (1, 0, 5.05, "«1) 09:00  2) 09:30…»", True),
        (0, 1, 4.6, "«1» (elige el horario)"), (1, 2, 4.25, "responder()"), (2, 1, 3.9, "«¿confirmas?» (CONFIRMACIÓN)", True),
        (0, 1, 3.45, "«sí»"), (1, 2, 3.1, "responder()"), (2, 4, 2.75, "reservar()"),
        (4, 5, 2.4, "transacción: revalidar\ny INSERT (índice único)"), (5, 4, 1.85, "OK / IntegrityError", True),
        (4, 2, 1.55, "cita N.° (pendiente)", True), (2, 5, 1.2, "uso anonimizado"),
        (2, 0, 0.75, "«Cita registrada, pendiente» (CIERRE)", True)]
for m in msgs:
    o, d, y, texto = m[0], m[1], m[2], m[3]
    retorno = len(m) > 4
    ax.annotate("", xy=(xs[d], y), xytext=(xs[o], y), arrowprops=dict(arrowstyle="->", color=VERDE if retorno else ROSA, lw=1.3, ls="--" if retorno else "-"))
    ax.text((xs[o] + xs[d]) / 2, y + 0.06, texto, ha="center", va="bottom", fontsize=8, color=TXT)
ax.set_title("Diagrama de secuencia: reserva de una cita mediante el asistente", fontsize=11, color=TXT)
fig.tight_layout(); fig.savefig(SALIDA / "fig5_secuencia_reserva.png", dpi=170); plt.close(fig)

# 6) Proceso de clasificación con machine learning --------------------------------------------------
dot("fig6_proceso_ml", f'''
rankdir=TB; nodesep=0.2; ranksep=0.22; size="7.2,10"
node [shape=box, style="rounded,filled", fillcolor="{ROSA_C}", fontsize=13, margin="0.1,0.05"]
edge [fontsize=11]
subgraph cluster_a {{ label="Entrenamiento (python -m ml.entrenar)"; style="rounded"; color="{ROSA}";
 d1 [label="Plantillas inventadas\\n(11 intenciones)"]; d2 [label="Dataset SINTÉTICO\\n(variantes + errores de escritura)"]; d3 [label="División por plantilla\\n80 % entrenamiento / 20 % prueba"];
 d4 [label="TF-IDF palabras (1-2)\\n+ caracteres (2-5)"]; d5 [label="4 modelos comparados\\n(validación cruzada por plantilla)"]; d6 [label="Búsqueda de\\nhiperparámetros\\n(GridSearchCV)"];
 d7 [label="Evaluación:\\naccuracy, precision,\\nrecall, F1, matriz"]; d8 [label="Guardar con joblib\\n+ métricas JSON", shape=note, fillcolor="#FFF6E5"] }}
subgraph cluster_b {{ label="Uso en la aplicación"; style="rounded"; color="{VERDE}";
 u1 [label="Mensaje de la paciente", shape=ellipse, fillcolor="white"]; u2 [label="¿Signo de alarma?\\n(reglas de seguridad)", shape=diamond, fillcolor="#F6D9DD", color="#BB4444"];
 u3 [label="¿Reglas reconocen\\nla intención?", shape=diamond, fillcolor="{VERDE_C}", color="{VERDE}"]; u4 [label="Modelo ML:\\nintención + probabilidad", fillcolor="{VERDE_C}", color="{VERDE}"];
 u5 [label="¿Probabilidad ≥ umbral?", shape=diamond, fillcolor="{VERDE_C}", color="{VERDE}"]; u6 [label="Acción del asistente\\n(guiada y con confirmación)", fillcolor="{VERDE_C}", color="{VERDE}"]; u7 [label="Pedir reformular /\\nderivar a la obstetra", fillcolor="#FFF6E5"] }}
d1 -> d2 -> d3 -> d4 -> d5 -> d6 -> d7 -> d8
d8 -> u4 [style=dashed, label="carga el modelo"]
u1 -> u2; u2 -> u6 [label="sí → aviso de urgencia\\n(el modelo NO decide)", color="#BB4444", fontcolor="#BB4444"]; u2 -> u3 [label="no"]
u3 -> u6 [label="sí"]; u3 -> u4 [label="no"]; u4 -> u5; u5 -> u6 [label="sí"]; u5 -> u7 [label="no"]
''')
print("Diagramas generados en", SALIDA)
