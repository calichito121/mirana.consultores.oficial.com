"""Detección de signos de alarma. Estas reglas tienen PRIORIDAD sobre el modelo de ML y las demás reglas.

Criterio de diseño: ante la duda se prefiere una falsa alarma antes que omitir una real. No se
intenta interpretar negaciones ("no tengo sangrado"), porque un error en ese análisis podría
ocultar una urgencia.
"""
from __future__ import annotations

from modules.asistente.texto import contiene_frase, tokens

AVISO_URGENCIA = (
    "⚠️ **Lo que describes puede ser un signo de alarma.** No esperes una cita: acude **ahora** al "
    "establecimiento de salud o servicio de emergencia más cercano, o pide que te acompañen para ir. "
    "Este asistente no puede diagnosticarte ni indicarte tratamientos. "
    "He avisado a la obstetra para que revise tu mensaje, pero esto **no reemplaza** la atención de urgencia."
)


def detectar_signos_alarma(mensaje: str, terminos: list[str]) -> list[str]:
    """Devuelve los términos de alarma encontrados en el mensaje (lista vacía si no hay)."""
    toks = tokens(mensaje)
    encontrados = []
    for termino in terminos:
        if contiene_frase(toks, termino, umbral=0.86):
            encontrados.append(termino)
    return encontrados
