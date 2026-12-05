"""Contenido educativo y anuncios de la portada (editable por la obstetra)."""
from __future__ import annotations

from modules import actividad
from modules.permisos import exigir_admin
from modules.seguridad import ErrorValidacion, limpiar_texto

TIPOS = ("educativo", "anuncio")


def listar(conn, tipo: str | None = None, solo_activos: bool = True):
    sql, params = "SELECT * FROM contenidos WHERE 1=1", []
    if tipo:
        sql += " AND tipo=?"
        params.append(tipo)
    if solo_activos:
        sql += " AND activo=1"
    return conn.execute(sql + " ORDER BY tipo, orden, id", params).fetchall()


def _validar(tipo, titulo, resumen, etiqueta, orden):
    if tipo not in TIPOS:
        raise ErrorValidacion("El tipo debe ser «educativo» o «anuncio».")
    titulo, resumen = limpiar_texto(titulo, 90), limpiar_texto(resumen, 300)
    if len(titulo) < 3 or len(resumen) < 5:
        raise ErrorValidacion("El título (mínimo 3 caracteres) y el resumen (mínimo 5) son obligatorios.")
    try:
        orden = int(orden)
    except (TypeError, ValueError) as exc:
        raise ErrorValidacion("El orden debe ser un número.") from exc
    return tipo, titulo, resumen, limpiar_texto(etiqueta, 8) or "🌸", orden


def crear(conn, actor, tipo, titulo, resumen, etiqueta="🌸", orden=0) -> int:
    exigir_admin(actor)
    cur = conn.execute("INSERT INTO contenidos(tipo, titulo, resumen, etiqueta, orden) VALUES (?,?,?,?,?)",
                       _validar(tipo, titulo, resumen, etiqueta, orden))
    actividad.registrar(conn, actor["id"], "contenido_creado", f"id={cur.lastrowid}")
    return cur.lastrowid


def editar(conn, actor, contenido_id, tipo, titulo, resumen, etiqueta, orden, activo=True) -> None:
    exigir_admin(actor)
    t, ti, r, e, o = _validar(tipo, titulo, resumen, etiqueta, orden)
    cur = conn.execute("UPDATE contenidos SET tipo=?, titulo=?, resumen=?, etiqueta=?, orden=?, activo=? WHERE id=?",
                       (t, ti, r, e, o, int(activo), contenido_id))
    if cur.rowcount == 0:
        raise ErrorValidacion("El contenido indicado no existe.")
    actividad.registrar(conn, actor["id"], "contenido_editado", f"id={contenido_id}")


def eliminar(conn, actor, contenido_id) -> None:
    exigir_admin(actor)
    conn.execute("DELETE FROM contenidos WHERE id=?", (contenido_id,))
    actividad.registrar(conn, actor["id"], "contenido_eliminado", f"id={contenido_id}")
