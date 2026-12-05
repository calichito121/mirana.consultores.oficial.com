"""Control de permisos por rol. Todas las operaciones de negocio llaman a estas funciones."""
from __future__ import annotations


class AccesoDenegado(PermissionError):
    """Se intentó una operación que el rol o la persona no tiene permitida."""


def es_admin(actor: dict | None) -> bool:
    return bool(actor) and actor.get("rol") == "administrador"


def exigir_sesion(actor: dict | None) -> dict:
    if not actor or not actor.get("id"):
        raise AccesoDenegado("Debes iniciar sesión para realizar esta operación.")
    return actor


def exigir_admin(actor: dict | None) -> dict:
    exigir_sesion(actor)
    if not es_admin(actor):
        raise AccesoDenegado("Esta operación es exclusiva de la obstetra o administradora.")
    return actor


def exigir_propietario_o_admin(actor: dict | None, paciente_id: int) -> dict:
    """El administrador puede todo; una paciente solo opera sobre sus propios datos."""
    exigir_sesion(actor)
    if es_admin(actor):
        return actor
    if actor.get("rol") == "paciente" and actor.get("paciente_id") == paciente_id:
        return actor
    raise AccesoDenegado("No tienes permiso para acceder a información de otra paciente.")
