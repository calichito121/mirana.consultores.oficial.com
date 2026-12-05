"""Catálogo de servicios obstétricos."""
from __future__ import annotations

import sqlite3

from modules import actividad
from modules.permisos import exigir_admin
from modules.seguridad import ErrorValidacion, limpiar_texto


def listar(conn, solo_activos: bool = True):
    sql = "SELECT * FROM servicios" + (" WHERE activo = 1" if solo_activos else "") + " ORDER BY nombre COLLATE NOCASE"
    return conn.execute(sql).fetchall()


def obtener(conn, servicio_id: int):
    return conn.execute("SELECT * FROM servicios WHERE id=?", (servicio_id,)).fetchone()


def _validar(nombre, descripcion, duracion_min, preparacion, palabras_clave):
    nombre = limpiar_texto(nombre, 80)
    if len(nombre) < 3:
        raise ErrorValidacion("El nombre del servicio debe tener al menos 3 caracteres.")
    try:
        duracion_min = int(duracion_min)
    except (TypeError, ValueError) as exc:
        raise ErrorValidacion("La duración debe ser un número de minutos.") from exc
    if not 10 <= duracion_min <= 180:
        raise ErrorValidacion("La duración debe estar entre 10 y 180 minutos.")
    return (nombre, limpiar_texto(descripcion, 300), duracion_min, limpiar_texto(preparacion, 500),
            limpiar_texto(palabras_clave, 300))


def crear(conn, actor, nombre, descripcion, duracion_min, preparacion="", palabras_clave="") -> int:
    exigir_admin(actor)
    datos = _validar(nombre, descripcion, duracion_min, preparacion, palabras_clave)
    try:
        cur = conn.execute(
            "INSERT INTO servicios(nombre, descripcion, duracion_min, preparacion, palabras_clave) VALUES (?,?,?,?,?)", datos)
    except sqlite3.IntegrityError as exc:
        raise ErrorValidacion("Ya existe un servicio con ese nombre.") from exc
    actividad.registrar(conn, actor["id"], "servicio_creado", f"servicio_id={cur.lastrowid}")
    return cur.lastrowid


def editar(conn, actor, servicio_id, nombre, descripcion, duracion_min, preparacion="", palabras_clave="") -> None:
    exigir_admin(actor)
    datos = _validar(nombre, descripcion, duracion_min, preparacion, palabras_clave)
    try:
        cur = conn.execute(
            "UPDATE servicios SET nombre=?, descripcion=?, duracion_min=?, preparacion=?, palabras_clave=? WHERE id=?",
            datos + (servicio_id,))
    except sqlite3.IntegrityError as exc:
        raise ErrorValidacion("Ya existe otro servicio con ese nombre.") from exc
    if cur.rowcount == 0:
        raise ErrorValidacion("El servicio indicado no existe.")
    actividad.registrar(conn, actor["id"], "servicio_editado", f"servicio_id={servicio_id}")


def cambiar_estado(conn, actor, servicio_id, activo: bool) -> None:
    exigir_admin(actor)
    cur = conn.execute("UPDATE servicios SET activo=? WHERE id=?", (int(activo), servicio_id))
    if cur.rowcount == 0:
        raise ErrorValidacion("El servicio indicado no existe.")
    actividad.registrar(conn, actor["id"], "servicio_activado" if activo else "servicio_desactivado",
                        f"servicio_id={servicio_id}")
