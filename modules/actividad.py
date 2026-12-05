"""Registro de actividad (auditoría) de operaciones sensibles."""
from __future__ import annotations

from config import settings


def registrar(conn, usuario_id: int | None, accion: str, detalle: str = "", ahora=None) -> None:
    ahora = ahora or settings.ahora_lima()
    conn.execute(
        "INSERT INTO registro_actividad(usuario_id, accion, detalle, creado_en) VALUES (?,?,?,?)",
        (usuario_id, accion[:60], detalle[:300], ahora.isoformat(sep=" ")))


def listar(conn, limite: int = 200):
    return conn.execute(
        """SELECT r.id, r.creado_en, COALESCE(u.nombre, '(sistema)') AS usuario, r.accion, r.detalle
           FROM registro_actividad r LEFT JOIN usuarios u ON u.id = r.usuario_id
           ORDER BY r.id DESC LIMIT ?""", (int(limite),)).fetchall()
