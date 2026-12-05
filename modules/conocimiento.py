"""Preguntas frecuentes, reglas del asistente y signos de alarma (editables desde el panel)."""
from __future__ import annotations

import sqlite3

from modules import actividad
from modules.permisos import exigir_admin
from modules.seguridad import ErrorValidacion, limpiar_texto

INTENCIONES = ["reservar_cita", "reprogramar_cita", "cancelar_cita", "consultar_horarios", "consultar_servicios",
               "preparacion_consulta", "consultar_mis_citas", "pregunta_frecuente", "saludo_despedida",
               "derivar_revision"]


# ---------- Preguntas frecuentes ----------
def listar_faq(conn, solo_activas: bool = False):
    sql = "SELECT * FROM preguntas_frecuentes" + (" WHERE activa=1" if solo_activas else "") + " ORDER BY id"
    return conn.execute(sql).fetchall()


def _validar_faq(pregunta, respuesta, palabras_clave):
    pregunta, respuesta = limpiar_texto(pregunta, 200), limpiar_texto(respuesta, 1000)
    if len(pregunta) < 5 or len(respuesta) < 5:
        raise ErrorValidacion("La pregunta y la respuesta deben tener al menos 5 caracteres.")
    return pregunta, respuesta, limpiar_texto(palabras_clave, 300)


def crear_faq(conn, actor, pregunta, respuesta, palabras_clave="") -> int:
    exigir_admin(actor)
    cur = conn.execute("INSERT INTO preguntas_frecuentes(pregunta, respuesta, palabras_clave) VALUES (?,?,?)",
                       _validar_faq(pregunta, respuesta, palabras_clave))
    actividad.registrar(conn, actor["id"], "faq_creada", f"id={cur.lastrowid}")
    return cur.lastrowid


def editar_faq(conn, actor, faq_id, pregunta, respuesta, palabras_clave="", activa=True) -> None:
    exigir_admin(actor)
    p, r, k = _validar_faq(pregunta, respuesta, palabras_clave)
    cur = conn.execute("UPDATE preguntas_frecuentes SET pregunta=?, respuesta=?, palabras_clave=?, activa=? WHERE id=?",
                       (p, r, k, int(activa), faq_id))
    if cur.rowcount == 0:
        raise ErrorValidacion("La pregunta indicada no existe.")
    actividad.registrar(conn, actor["id"], "faq_editada", f"id={faq_id}")


def eliminar_faq(conn, actor, faq_id) -> None:
    exigir_admin(actor)
    conn.execute("DELETE FROM preguntas_frecuentes WHERE id=?", (faq_id,))
    actividad.registrar(conn, actor["id"], "faq_eliminada", f"id={faq_id}")


# ---------- Reglas de intención ----------
def listar_reglas(conn):
    return conn.execute("SELECT * FROM reglas_intencion ORDER BY intencion").fetchall()


def reglas_como_diccionario(conn) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for r in conn.execute("SELECT intencion, palabras_clave FROM reglas_intencion WHERE activa=1"):
        out[r["intencion"]] = [k.strip() for k in r["palabras_clave"].split(";") if k.strip()]
    return out


def guardar_regla(conn, actor, intencion: str, palabras_clave: str, activa: bool = True) -> None:
    exigir_admin(actor)
    if intencion not in INTENCIONES:
        raise ErrorValidacion("La intención indicada no es válida.")
    palabras = [limpiar_texto(k, 60) for k in str(palabras_clave).replace("\n", ";").split(";")]
    palabras = [k for k in palabras if k]
    if intencion != "saludo_despedida" and not palabras and activa:
        raise ErrorValidacion("Una regla activa necesita al menos una palabra o frase clave.")
    conn.execute(
        """INSERT INTO reglas_intencion(intencion, palabras_clave, activa) VALUES (?,?,?)
           ON CONFLICT(intencion) DO UPDATE SET palabras_clave=excluded.palabras_clave, activa=excluded.activa""",
        (intencion, "; ".join(palabras), int(activa)))
    actividad.registrar(conn, actor["id"], "regla_editada", intencion)


# ---------- Signos de alarma ----------
def listar_terminos_alarma(conn, solo_activos: bool = False):
    sql = "SELECT * FROM terminos_alarma" + (" WHERE activo=1" if solo_activos else "") + " ORDER BY termino"
    return conn.execute(sql).fetchall()


def agregar_termino_alarma(conn, actor, termino: str) -> int:
    exigir_admin(actor)
    termino = limpiar_texto(termino, 80).lower()
    if len(termino) < 4:
        raise ErrorValidacion("El término debe tener al menos 4 caracteres.")
    try:
        cur = conn.execute("INSERT INTO terminos_alarma(termino) VALUES (?)", (termino,))
    except sqlite3.IntegrityError as exc:
        raise ErrorValidacion("Ese término ya existe.") from exc
    actividad.registrar(conn, actor["id"], "alarma_termino_agregado", termino)
    return cur.lastrowid


def cambiar_estado_termino(conn, actor, termino_id: int, activo: bool) -> None:
    exigir_admin(actor)
    if not activo:
        activos = conn.execute("SELECT COUNT(*) FROM terminos_alarma WHERE activo=1 AND id<>?", (termino_id,)).fetchone()[0]
        if activos == 0:
            raise ErrorValidacion("Debe quedar al menos un signo de alarma activo.")
    conn.execute("UPDATE terminos_alarma SET activo=? WHERE id=?", (int(activo), termino_id))
    actividad.registrar(conn, actor["id"], "alarma_termino_estado", f"id={termino_id}, activo={int(activo)}")
