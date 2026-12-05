"""Agenda: disponibilidad semanal, bloqueos y cálculo de horarios libres."""
from __future__ import annotations

from datetime import date, datetime, timedelta

from config import settings
from modules import actividad
from modules.permisos import exigir_admin
from modules.seguridad import ErrorValidacion, limpiar_texto, validar_hora

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
_FMT = "%Y-%m-%d %H:%M:%S"


def _dt(fecha: str, hora: str) -> datetime:
    return datetime.fromisoformat(f"{fecha} {hora}")


def _dt_texto(d: datetime) -> str:
    return d.strftime(_FMT)


# ---------- Disponibilidad semanal ----------
def listar_disponibilidad(conn, solo_activos: bool = False):
    sql = "SELECT * FROM disponibilidad" + (" WHERE activo=1" if solo_activos else "") + " ORDER BY dia_semana, hora_inicio"
    return conn.execute(sql).fetchall()


def _validar_rango(dia_semana, hora_inicio, hora_fin, minutos_bloque):
    try:
        dia_semana, minutos_bloque = int(dia_semana), int(minutos_bloque)
    except (TypeError, ValueError) as exc:
        raise ErrorValidacion("Día y minutos por bloque deben ser números.") from exc
    if not 0 <= dia_semana <= 6:
        raise ErrorValidacion("El día de la semana debe estar entre 0 (lunes) y 6 (domingo).")
    if not 10 <= minutos_bloque <= 120:
        raise ErrorValidacion("Los minutos por bloque deben estar entre 10 y 120.")
    hora_inicio, hora_fin = validar_hora(hora_inicio), validar_hora(hora_fin)
    if hora_inicio >= hora_fin:
        raise ErrorValidacion("La hora de inicio debe ser anterior a la hora de fin.")
    return dia_semana, hora_inicio, hora_fin, minutos_bloque


def crear_disponibilidad(conn, actor, dia_semana, hora_inicio, hora_fin, minutos_bloque=30) -> int:
    exigir_admin(actor)
    datos = _validar_rango(dia_semana, hora_inicio, hora_fin, minutos_bloque)
    # evita rangos que se crucen el mismo día
    for r in conn.execute("SELECT hora_inicio, hora_fin FROM disponibilidad WHERE dia_semana=? AND activo=1", (datos[0],)):
        if datos[1] < r["hora_fin"] and datos[2] > r["hora_inicio"]:
            raise ErrorValidacion("El rango se cruza con otro horario ya definido para ese día.")
    cur = conn.execute(
        "INSERT INTO disponibilidad(dia_semana, hora_inicio, hora_fin, minutos_bloque) VALUES (?,?,?,?)", datos)
    actividad.registrar(conn, actor["id"], "disponibilidad_creada", f"id={cur.lastrowid}")
    return cur.lastrowid


def editar_disponibilidad(conn, actor, disp_id, dia_semana, hora_inicio, hora_fin, minutos_bloque, activo=True) -> None:
    exigir_admin(actor)
    datos = _validar_rango(dia_semana, hora_inicio, hora_fin, minutos_bloque)
    if activo:
        for r in conn.execute(
                "SELECT hora_inicio, hora_fin FROM disponibilidad WHERE dia_semana=? AND activo=1 AND id<>?",
                (datos[0], disp_id)):
            if datos[1] < r["hora_fin"] and datos[2] > r["hora_inicio"]:
                raise ErrorValidacion("El rango se cruza con otro horario ya definido para ese día.")
    cur = conn.execute(
        "UPDATE disponibilidad SET dia_semana=?, hora_inicio=?, hora_fin=?, minutos_bloque=?, activo=? WHERE id=?",
        datos + (int(activo), disp_id))
    if cur.rowcount == 0:
        raise ErrorValidacion("El horario indicado no existe.")
    actividad.registrar(conn, actor["id"], "disponibilidad_editada", f"id={disp_id}")


def eliminar_disponibilidad(conn, actor, disp_id) -> None:
    exigir_admin(actor)
    conn.execute("DELETE FROM disponibilidad WHERE id=?", (disp_id,))
    actividad.registrar(conn, actor["id"], "disponibilidad_eliminada", f"id={disp_id}")


# ---------- Bloqueos ----------
def listar_bloqueos(conn, desde: str | None = None):
    if desde:
        return conn.execute("SELECT * FROM bloqueos WHERE fecha >= ? ORDER BY fecha, hora_inicio", (desde,)).fetchall()
    return conn.execute("SELECT * FROM bloqueos ORDER BY fecha DESC, hora_inicio").fetchall()


def crear_bloqueo(conn, actor, fecha: str, hora_inicio: str, hora_fin: str, motivo: str = "", ahora=None) -> int:
    exigir_admin(actor)
    try:
        fecha = date.fromisoformat(fecha).isoformat()
    except (TypeError, ValueError) as exc:
        raise ErrorValidacion("La fecha del bloqueo no es válida.") from exc
    hora_inicio, hora_fin = validar_hora(hora_inicio), validar_hora(hora_fin)
    if hora_inicio >= hora_fin:
        raise ErrorValidacion("La hora de inicio debe ser anterior a la hora de fin.")
    ahora = ahora or settings.ahora_lima()
    cur = conn.execute(
        "INSERT INTO bloqueos(fecha, hora_inicio, hora_fin, motivo, creado_en) VALUES (?,?,?,?,?)",
        (fecha, hora_inicio, hora_fin, limpiar_texto(motivo, 120), ahora.isoformat(sep=" ")))
    actividad.registrar(conn, actor["id"], "bloqueo_creado", f"id={cur.lastrowid}", ahora)
    return cur.lastrowid


def eliminar_bloqueo(conn, actor, bloqueo_id) -> None:
    exigir_admin(actor)
    conn.execute("DELETE FROM bloqueos WHERE id=?", (bloqueo_id,))
    actividad.registrar(conn, actor["id"], "bloqueo_eliminado", f"id={bloqueo_id}")


# ---------- Horarios libres ----------
def horarios_libres(conn, fecha: date | str, duracion_min: int | None = None, ahora: datetime | None = None,
                    excluir_cita_id: int | None = None) -> list[str]:
    """Lista de horas de inicio libres (formato 'HH:MM') para una fecha.

    Un horario está libre si cabe en la disponibilidad semanal, no se cruza con un bloqueo
    ni con otra cita activa (pendiente/confirmada) y no es anterior a la hora actual.
    """
    ahora = ahora or settings.ahora_lima()
    if isinstance(fecha, str):
        fecha = date.fromisoformat(fecha)
    if fecha < ahora.date() or fecha > ahora.date() + timedelta(days=settings.DIAS_MAXIMOS_RESERVA):
        return []
    f = fecha.isoformat()
    bloqueos = [(_dt(f, b["hora_inicio"]), _dt(f, b["hora_fin"]))
                for b in conn.execute("SELECT hora_inicio, hora_fin FROM bloqueos WHERE fecha=?", (f,))]
    sql = "SELECT inicio, fin FROM citas WHERE estado IN ('pendiente','confirmada') AND date(inicio)=?"
    params: list = [f]
    if excluir_cita_id:
        sql += " AND id<>?"
        params.append(excluir_cita_id)
    ocupadas = [(datetime.strptime(c["inicio"], _FMT), datetime.strptime(c["fin"], _FMT))
                for c in conn.execute(sql, params)]
    libres: list[str] = []
    for r in conn.execute("SELECT * FROM disponibilidad WHERE activo=1 AND dia_semana=? ORDER BY hora_inicio",
                          (fecha.weekday(),)):
        dur = timedelta(minutes=duracion_min or r["minutos_bloque"])
        paso = timedelta(minutes=r["minutos_bloque"])
        inicio, limite = _dt(f, r["hora_inicio"]), _dt(f, r["hora_fin"])
        while inicio + dur <= limite:
            fin = inicio + dur
            if (inicio > ahora
                    and not any(inicio < b1 and fin > b0 for b0, b1 in bloqueos)
                    and not any(inicio < o1 and fin > o0 for o0, o1 in ocupadas)):
                libres.append(inicio.strftime("%H:%M"))
            inicio += paso
    return sorted(set(libres))


def resumen_semanal(conn) -> list[tuple[str, list[str]]]:
    """Resumen legible de la disponibilidad semanal activa: [(día, ['09:00–13:00', ...])]."""
    por_dia: dict[int, list[str]] = {}
    for r in listar_disponibilidad(conn, solo_activos=True):
        por_dia.setdefault(r["dia_semana"], []).append(f"{r['hora_inicio']}–{r['hora_fin']}")
    return [(DIAS[d], rangos) for d, rangos in sorted(por_dia.items())]
