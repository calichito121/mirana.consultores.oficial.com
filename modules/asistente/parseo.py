"""Interpretación de fechas, horas, afirmaciones y elecciones numéricas escritas en español."""
from __future__ import annotations

import re
from datetime import date, timedelta

from modules.asistente.texto import normalizar, similares, tokens

_DIAS = {"lunes": 0, "martes": 1, "miercoles": 2, "jueves": 3, "viernes": 4, "sabado": 5, "domingo": 6}
_MESES = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7,
          "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}
_SI = {"si", "sii", "claro", "ok", "okey", "dale", "confirmo", "confirmar", "confirmado", "correcto", "acepto", "listo", "perfecto", "exacto", "afirmativo", "vale"}
_NO = {"no", "nop", "nel", "negativo", "nada", "jamas", "nunca"}
_SALIR = ("salir", "olvidalo", "olvida", "mejor no", "ya no quiero", "dejalo", "no gracias", "cancelar operacion", "empezar de nuevo", "reiniciar")


def es_afirmacion(texto: str) -> bool | None:
    """True = sí, False = no, None = no se entiende."""
    n = normalizar(texto)
    if any(frase in n for frase in ("mejor no", "no quiero", "no confirmo", "no gracias")):
        return False
    toks = n.split()
    if not toks:
        return None
    if toks[0] in _NO or "no" in toks[:2]:
        return False
    if any(t in _SI or similares(t, "confirmo") or similares(t, "correcto") for t in toks):
        return True
    return None


def quiere_salir(texto: str) -> bool:
    n = normalizar(texto)
    return n == "cancelar" or any(f in n for f in _SALIR)


def parsear_fecha(texto: str, hoy: date) -> date | None:
    n = normalizar(texto)
    if not n:
        return None
    toks = n.split()
    if "pasado" in toks and any(similares(t, "manana", 0.8) for t in toks):
        return hoy + timedelta(days=2)
    if any(t == "manana" for t in toks) and "en" not in toks[:0]:
        # 'manana' (día) vs 'en la mañana' (momento del día): si va tras 'la'/'en la', se trata como momento del día
        idx = toks.index("manana")
        if not (idx > 0 and toks[idx - 1] == "la"):
            return hoy + timedelta(days=1)
    if "hoy" in toks:
        return hoy
    # ISO yyyy-mm-dd (normalizar quita '-', así que se busca en el original)
    m = re.search(r"\b(\d{4})-(\d{2})-(\d{2})\b", texto)
    if m:
        try:
            return date(int(m[1]), int(m[2]), int(m[3]))
        except ValueError:
            return None
    m = re.search(r"\b(\d{1,2})[/\-](\d{1,2})(?:[/\-](\d{2,4}))?\b", texto)
    if m:
        d, mes = int(m[1]), int(m[2])
        anio = int(m[3]) if m[3] else hoy.year
        if anio < 100:
            anio += 2000
        try:
            f = date(anio, mes, d)
        except ValueError:
            return None
        if not m[3] and f < hoy:
            try:
                f = date(anio + 1, mes, d)
            except ValueError:
                return None
        return f
    m = re.search(r"\b(\d{1,2}) de ([a-z]+)", n)
    if m and m[2] in _MESES:
        try:
            f = date(hoy.year, _MESES[m[2]], int(m[1]))
        except ValueError:
            return None
        return f if f >= hoy else date(hoy.year + 1, _MESES[m[2]], int(m[1]))
    for t in toks:
        for nombre, num in _DIAS.items():
            if t == nombre or similares(t, nombre, 0.8):
                delta = (num - hoy.weekday()) % 7
                return hoy + timedelta(days=delta if delta else 7)
    return None


def parsear_hora(texto: str) -> str | None:
    """'10:30' -> '10:30'; '3 pm' -> '15:00'; 'a las 9' -> '09:00'."""
    n = normalizar(texto)
    m = re.search(r"\b([01]?\d|2[0-3]):([0-5]\d)\b", n)
    if m:
        return f"{int(m[1]):02d}:{m[2]}"
    m = re.search(r"\b(1[0-2]|0?[1-9])\s*(am|pm|a m|p m)\b", n)
    if m:
        h = int(m[1]) % 12
        if m[2].startswith("p"):
            h += 12
        return f"{h:02d}:00"
    m = re.search(r"\ba las (\d{1,2})\b", n)
    if m and 0 <= int(m[1]) <= 23:
        h = int(m[1])
        if h < 7:  # 'a las 3' en horario de consultorio se interpreta como tarde
            h += 12
        return f"{h:02d}:00"
    return None


def elegir_numero(texto: str, total: int) -> int | None:
    """Si el texto es solo un número entre 1 y total, devuelve el índice (base 0)."""
    m = re.fullmatch(r"\s*(?:opcion\s*)?(\d{1,2})\s*", normalizar(texto))
    if m and 1 <= int(m[1]) <= total:
        return int(m[1]) - 1
    return None
