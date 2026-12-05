"""Gestión de pacientes (administrador) y datos propios (paciente)."""
from __future__ import annotations

import sqlite3

from config import settings
from modules import actividad
from modules.permisos import exigir_admin, exigir_propietario_o_admin
from modules.seguridad import (ErrorValidacion, limpiar_texto, validar_fecha_iso, validar_nombre,
                               validar_telefono)


def listar(conn, actor, buscar: str = "", solo_activos: bool = False):
    exigir_admin(actor)
    buscar = limpiar_texto(buscar, 60)
    sql = """SELECT p.id, p.nombre, p.telefono, p.fecha_nacimiento, p.activo, p.es_sintetico, p.creado_en,
                    u.correo,
                    (SELECT COUNT(*) FROM citas c WHERE c.paciente_id = p.id) AS total_citas
             FROM pacientes p LEFT JOIN usuarios u ON u.id = p.usuario_id WHERE 1=1"""
    params: list = []
    if buscar:
        sql += " AND (p.nombre LIKE ? OR p.telefono LIKE ? OR u.correo LIKE ?)"
        patron = f"%{buscar}%"
        params += [patron, patron, patron]
    if solo_activos:
        sql += " AND p.activo = 1"
    sql += " ORDER BY p.nombre COLLATE NOCASE"
    return conn.execute(sql, params).fetchall()


def obtener(conn, actor, paciente_id: int):
    exigir_propietario_o_admin(actor, paciente_id)
    return conn.execute(
        """SELECT p.*, u.correo FROM pacientes p LEFT JOIN usuarios u ON u.id = p.usuario_id
           WHERE p.id = ?""", (paciente_id,)).fetchone()


def crear(conn, actor, nombre: str, telefono: str, fecha_nacimiento: str = "", es_sintetico: bool = False, ahora=None) -> int:
    """Alta de paciente por el administrador (sin cuenta de acceso)."""
    exigir_admin(actor)
    ahora = ahora or settings.ahora_lima()
    cur = conn.execute(
        "INSERT INTO pacientes(nombre, telefono, fecha_nacimiento, es_sintetico, creado_en) VALUES (?,?,?,?,?)",
        (validar_nombre(nombre), validar_telefono(telefono, obligatorio=False),
         validar_fecha_iso(fecha_nacimiento), int(es_sintetico), ahora.isoformat(sep=" ")))
    actividad.registrar(conn, actor["id"], "paciente_creado", f"paciente_id={cur.lastrowid}", ahora)
    return cur.lastrowid


def editar(conn, actor, paciente_id: int, nombre: str, telefono: str, fecha_nacimiento: str = "") -> None:
    exigir_propietario_o_admin(actor, paciente_id)
    nombre, telefono = validar_nombre(nombre), validar_telefono(telefono, obligatorio=False)
    fecha = validar_fecha_iso(fecha_nacimiento)
    cur = conn.execute("UPDATE pacientes SET nombre=?, telefono=?, fecha_nacimiento=? WHERE id=?",
                       (nombre, telefono, fecha, paciente_id))
    if cur.rowcount == 0:
        raise ErrorValidacion("La paciente indicada no existe.")
    conn.execute("UPDATE usuarios SET nombre=? WHERE id=(SELECT usuario_id FROM pacientes WHERE id=?)",
                 (nombre, paciente_id))
    actividad.registrar(conn, actor["id"], "paciente_editado", f"paciente_id={paciente_id}")


def cambiar_estado(conn, actor, paciente_id: int, activo: bool) -> None:
    """Desactiva (o reactiva) a una paciente. Al desactivar, también se bloquea su acceso."""
    exigir_admin(actor)
    cur = conn.execute("UPDATE pacientes SET activo=? WHERE id=?", (int(activo), paciente_id))
    if cur.rowcount == 0:
        raise ErrorValidacion("La paciente indicada no existe.")
    conn.execute("UPDATE usuarios SET activo=? WHERE id=(SELECT usuario_id FROM pacientes WHERE id=?)",
                 (int(activo), paciente_id))
    actividad.registrar(conn, actor["id"], "paciente_activada" if activo else "paciente_desactivada",
                        f"paciente_id={paciente_id}")


def consentimientos(conn, actor, paciente_id: int):
    exigir_propietario_o_admin(actor, paciente_id)
    return conn.execute("SELECT version, aceptado_en FROM consentimientos WHERE paciente_id=? ORDER BY id DESC",
                        (paciente_id,)).fetchall()
