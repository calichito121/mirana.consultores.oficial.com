"""Integración del modelo de ML (clasificador de intención entrenado con scikit-learn y guardado con joblib).

El modelo SOLO sugiere una intención cuando las reglas no reconocen el mensaje. Nunca decide
asuntos clínicos y nunca se evalúa antes que las reglas de seguridad.
"""
from __future__ import annotations

import json
from functools import lru_cache

from config import settings


@lru_cache(maxsize=1)
def _cargar():
    import joblib

    if not settings.MODELO_PATH.exists():
        return None
    try:
        return joblib.load(settings.MODELO_PATH)
    except Exception:  # noqa: BLE001 - versión de scikit-learn/Python incompatible: el asistente sigue solo con reglas
        return None


def recargar() -> None:
    _cargar.cache_clear()


def disponible() -> bool:
    return _cargar() is not None


def predecir(mensaje: str) -> tuple[str | None, float | None]:
    """(intención, probabilidad). Devuelve (None, None) si el modelo no está disponible."""
    modelo = _cargar()
    if modelo is None or not mensaje.strip():
        return None, None
    try:
        probas = modelo.predict_proba([mensaje])[0]
        i = int(probas.argmax())
        return str(modelo.classes_[i]), float(probas[i])
    except Exception:  # noqa: BLE001 - el modelo nunca debe romper el asistente
        return None, None


def metricas() -> dict | None:
    if not settings.METRICAS_PATH.exists():
        return None
    return json.loads(settings.METRICAS_PATH.read_text(encoding="utf-8"))


def umbral() -> float:
    """Umbral de confianza elegido durante el entrenamiento (guardado en las métricas); si no hay, el de settings."""
    m = metricas()
    try:
        return float(m["umbral_confianza"]) if m else settings.UMBRAL_CONFIANZA_ML
    except (KeyError, TypeError, ValueError):
        return settings.UMBRAL_CONFIANZA_ML
