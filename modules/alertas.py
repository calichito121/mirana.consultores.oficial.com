"""Alertas por signos de alarma y consultas derivadas a revisión humana."""
from __future__ import annotations

from config import settings
from modules import actividad
from modules.permisos import exigir_admin
from modules.seguridad import ErrorValidacion, enmascarar_datos_personales, limpiar_texto


def crear(conn, tipo: str, paciente_id: int | None, mensaje: str, terminos: str = "", ahora=None) -> int:
    """Registra la alerta con el mensaje ya enmascarado (sin teléfonos, correos ni documentos)."""
    if tipo not in ("alarma", "revision"):
        raise ErrorValidacion("Tipo de alerta no válido.")
    ahora = ahora or settings.ahora_lima()
    texto = enmascarar_datos_personales(limpiar_texto(mensaje, settings.MAX_LONGITUD_MENSAJE))
    cur = conn.execute(
        "INSERT INTO alertas(tipo, paciente_id, mensaje_anonimizado, terminos, creado_en) VALUES (?,?,?,?,?)",
        (tipo, paciente_id, texto, limpiar_texto(terminos, 200), ahora.isoformat(sep=" ")))
    return cur.lastrowid


def listar(conn, actor, estado: str | None = None, tipo: str | None = None):
    exigir_admin(actor)
    sql = """SELECT a.id, a.tipo, a.creado_en, a.estado, COALESCE(p.nombre, '(sin paciente)') AS paciente,
                    p.telefono, a.mensaje_anonimizado AS mensaje, a.terminos, a.revisado_en, a.nota_revision
             FROM alertas a LEFT JOIN pacientes p ON p.id = a.paciente_id WHERE 1=1"""
    params: list = []
    if estado:
        sql += " AND a.estado=?"
        params.append(estado)
    if tipo:
        sql += " AND a.tipo=?"
        params.append(tipo)
    return conn.execute(sql + " ORDER BY a.estado='revisada', a.id DESC", params).fetchall()


def marcar_revisada(conn, actor, alerta_id: int, nota: str = "", ahora=None) -> None:
    exigir_admin(actor)
    ahora = ahora or settings.ahora_lima()
    cur = conn.execute(
        "UPDATE alertas SET estado='revisada', revisado_en=?, nota_revision=? WHERE id=?",
        (ahora.isoformat(sep=" "), limpiar_texto(nota, 300), alerta_id))
    if cur.rowcount == 0:
        raise ErrorValidacion("La alerta indicada no existe.")
    actividad.registrar(conn, actor["id"], "alerta_revisada", f"id={alerta_id}", ahora)


def contar_pendientes(conn) -> int:
    return conn.execute("SELECT COUNT(*) FROM alertas WHERE estado='pendiente'").fetchone()[0]
