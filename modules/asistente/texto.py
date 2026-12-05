"""Normalización de texto y coincidencia tolerante a errores de escritura."""
from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher

_PARADAS = {"de", "la", "el", "los", "las", "un", "una", "unos", "unas", "al", "del", "lo", "le", "se", "me", "te", "es", "en", "y", "o", "a", "que", "por", "con", "para", "mi"}
# "mi" y "que" se descartan SOLO al comparar frases clave; ver tokens() con conservar_stop.


def normalizar(texto: str) -> str:
    """Minúsculas, sin tildes ni signos, con espacios simples. 'Mañana' -> 'manana'."""
    texto = unicodedata.normalize("NFKD", (texto or "").lower())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = re.sub(r"[^a-z0-9:/\s]", " ", texto)
    return re.sub(r"\s+", " ", texto).strip()


def tokens(texto: str, quitar_paradas: bool = True) -> list[str]:
    toks = normalizar(texto).split()
    return [t for t in toks if t not in _PARADAS] if quitar_paradas else toks


def similares(a: str, b: str, umbral: float = 0.85) -> bool:
    """Dos palabras coinciden si son iguales o (largas y) muy parecidas: tolera 'reserbar'/'reservar'."""
    if a == b:
        return True
    if len(a) < 5 or len(b) < 5 or abs(len(a) - len(b)) > 2:
        return False
    # Los errores de tipeo casi nunca cambian la primera letra (salvo la 'h' muda: 'orario'/'horario').
    if a.lstrip("h")[:1] != b.lstrip("h")[:1]:
        return False
    return SequenceMatcher(None, a, b).ratio() >= umbral


def contiene_frase(toks_mensaje: list[str], frase: str, umbral: float = 0.85) -> int:
    """Devuelve cuántos tokens tiene la frase si TODOS sus tokens aparecen (con tolerancia) en el mensaje; si no, 0."""
    toks_frase = tokens(frase)
    if not toks_frase:
        return 0
    for tf in toks_frase:
        if not any(similares(tf, tm, umbral) for tm in toks_mensaje):
            return 0
    return len(toks_frase)
