"""Indicadores y exportación CSV (solo administrador)."""
from __future__ import annotations

import io
from datetime import date

import pandas as pd

from config import settings
from modules.permisos import exigir_admin
from modules.seguridad import proteger_celda_csv


def _df(conn, sql, params=()):
    return pd.DataFrame([dict(r) for r in conn.execute(sql, params).fetchall()])


def indicadores(conn, actor, hoy: date | None = None) -> dict:
    exigir_admin(actor)
    hoy = hoy or settings.ahora_lima().date()
    q = lambda sql, p=(): conn.execute(sql, p).fetchone()[0]  # noqa: E731
    return {
        "pacientes_activas": q("SELECT COUNT(*) FROM pacientes WHERE activo=1"),
        "citas_hoy": q("SELECT COUNT(*) FROM citas WHERE date(inicio)=? AND estado IN ('pendiente','confirmada')", (hoy.isoformat(),)),
        "citas_pendientes": q("SELECT COUNT(*) FROM citas WHERE estado='pendiente'"),
        "citas_confirmadas": q("SELECT COUNT(*) FROM citas WHERE estado='confirmada' AND date(inicio)>=?", (hoy.isoformat(),)),
        "alertas_pendientes": q("SELECT COUNT(*) FROM alertas WHERE estado='pendiente'"),
        "consultas_asistente": q("SELECT COUNT(*) FROM consultas_asistente"),
    }


def citas_por_estado(conn, actor):
    exigir_admin(actor)
    return _df(conn, "SELECT estado, COUNT(*) AS cantidad FROM citas GROUP BY estado ORDER BY cantidad DESC")


def citas_por_servicio(conn, actor):
    exigir_admin(actor)
    return _df(conn, """SELECT s.nombre AS servicio, COUNT(c.id) AS cantidad FROM servicios s
                        LEFT JOIN citas c ON c.servicio_id=s.id AND c.estado<>'cancelada' GROUP BY s.id ORDER BY cantidad DESC""")


def citas_por_dia(conn, actor, dias: int = 30):
    exigir_admin(actor)
    df = _df(conn, """SELECT date(inicio) AS fecha, COUNT(*) AS citas FROM citas
                        WHERE estado<>'cancelada' GROUP BY date(inicio) ORDER BY fecha DESC LIMIT ?""", (int(dias),))
    return df.sort_values("fecha") if not df.empty else df


def consultas_por_intencion(conn, actor):
    exigir_admin(actor)
    return _df(conn, """SELECT COALESCE(intencion_regla, intencion_ml, '(sin intención)') AS intencion, COUNT(*) AS cantidad
                        FROM consultas_asistente GROUP BY 1 ORDER BY cantidad DESC""")


def estadisticas_asistente(conn, actor) -> dict:
    """Resultados del asistente: decisiones, derivaciones y comparación reglas vs. modelo ML."""
    exigir_admin(actor)
    total = conn.execute("SELECT COUNT(*) FROM consultas_asistente").fetchone()[0]
    por_decision = {r["decision"]: r["n"] for r in conn.execute(
        "SELECT decision, COUNT(*) AS n FROM consultas_asistente GROUP BY decision")}
    comparables = conn.execute(
        "SELECT COUNT(*) AS n, SUM(intencion_regla = intencion_ml) AS ok FROM consultas_asistente "
        "WHERE intencion_regla IS NOT NULL AND intencion_ml IS NOT NULL").fetchone()
    conf = conn.execute("SELECT AVG(confianza_ml) FROM consultas_asistente WHERE confianza_ml IS NOT NULL").fetchone()[0]
    return {"total": total, "por_decision": por_decision,
            "comparables": comparables["n"] or 0, "coinciden": comparables["ok"] or 0,
            "confianza_media_ml": conf}


def a_csv(df: pd.DataFrame) -> bytes:
    """CSV con BOM UTF-8 (se abre bien en Excel) y celdas protegidas contra fórmulas."""
    limpio = df.copy()
    for col in limpio.columns:
        limpio[col] = limpio[col].map(proteger_celda_csv)
    buffer = io.StringIO()
    limpio.to_csv(buffer, index=False)
    return ("\ufeff" + buffer.getvalue()).encode("utf-8")


def exportar_citas(conn, actor, desde: date, hasta: date) -> pd.DataFrame:
    exigir_admin(actor)
    return _df(conn, """SELECT c.id, p.nombre AS paciente, s.nombre AS servicio, c.inicio, c.fin, c.estado, c.canal, c.reprogramaciones
                        FROM citas c JOIN pacientes p ON p.id=c.paciente_id JOIN servicios s ON s.id=c.servicio_id
                        WHERE date(c.inicio) BETWEEN ? AND ? ORDER BY c.inicio""", (desde.isoformat(), hasta.isoformat()))


def exportar_pacientes(conn, actor) -> pd.DataFrame:
    exigir_admin(actor)
    return _df(conn, """SELECT p.id, p.nombre, p.telefono, u.correo, p.activo, p.es_sintetico, p.creado_en
                        FROM pacientes p LEFT JOIN usuarios u ON u.id=p.usuario_id ORDER BY p.nombre""")


def exportar_alertas(conn, actor) -> pd.DataFrame:
    exigir_admin(actor)
    return _df(conn, "SELECT id, tipo, creado_en, estado, terminos, mensaje_anonimizado, nota_revision FROM alertas ORDER BY id DESC")


def exportar_consultas(conn, actor) -> pd.DataFrame:
    exigir_admin(actor)
    return _df(conn, "SELECT id, fecha, intencion_regla, intencion_ml, confianza_ml, decision, alarma, derivada, longitud FROM consultas_asistente ORDER BY id DESC")
