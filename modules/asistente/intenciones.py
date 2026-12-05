"""Reconocimiento de intención por reglas y conocimiento experto (palabras clave editables)."""
from __future__ import annotations

from modules.asistente.texto import contiene_frase, tokens

# En empate gana la intención más "delicada" (primero en la lista).
PRIORIDAD = ["derivar_revision", "cancelar_cita", "reprogramar_cita", "consultar_mis_citas", "reservar_cita",
             "preparacion_consulta", "consultar_horarios", "consultar_servicios", "pregunta_frecuente", "saludo_despedida"]
# Intenciones con verbos de acción de alta precisión (cancelar, reprogramar) o de seguridad (derivar):
# reciben una bonificación para que no las superen frases genéricas como "quiero una cita".
BONO = {"derivar_revision": 1.0, "cancelar_cita": 1.0, "reprogramar_cita": 1.0}


def reconocer_por_reglas(mensaje: str, reglas: dict[str, list[str]]) -> tuple[str | None, float, list[str]]:
    """Devuelve (intención, puntaje, frases_coincidentes).

    Puntaje = tokens de la frase clave más larga hallada + 0,1 por cada frase adicional + bonificación de
    la intención. Los sinónimos de una misma intención no se suman por completo para que no se impongan
    sobre otra intención. En empate gana la intención más delicada (orden de PRIORIDAD).
    """
    toks = tokens(mensaje)
    mejor, mejor_puntaje, mejores_frases = None, 0.0, []
    for intencion in PRIORIDAD:
        largos, frases = [], []
        for frase in reglas.get(intencion, []):
            p = contiene_frase(toks, frase)
            if p:
                largos.append(p)
                frases.append(frase)
        if not largos:
            continue
        puntaje = max(largos) + 0.1 * (len(largos) - 1) + BONO.get(intencion, 0.0)
        if puntaje > mejor_puntaje:
            mejor, mejor_puntaje, mejores_frases = intencion, puntaje, frases
    return mejor, mejor_puntaje, mejores_frases


def buscar_servicio(mensaje: str, servicios) -> int | None:
    """Identifica un servicio mencionado por nombre o palabras clave. None si no hay o es ambiguo."""
    toks = tokens(mensaje)
    puntajes: dict[int, int] = {}
    for s in servicios:
        p = contiene_frase(toks, s["nombre"])
        for k in (s["palabras_clave"] or "").split(";"):
            if k.strip():
                p = max(p, contiene_frase(toks, k.strip()))
        if p:
            puntajes[s["id"]] = p
    if not puntajes:
        return None
    maximo = max(puntajes.values())
    ganadores = [i for i, p in puntajes.items() if p == maximo]
    return ganadores[0] if len(ganadores) == 1 else None


def buscar_faq(mensaje: str, faqs) -> dict | None:
    """Pregunta frecuente más parecida (por palabras clave o por palabras de la pregunta). None si no alcanza."""
    toks = tokens(mensaje)
    mejor, mejor_p = None, 0
    for f in faqs:
        p = 0
        for k in (f["palabras_clave"] or "").split(";"):
            if k.strip():
                p += contiene_frase(toks, k.strip()) * 2
        comunes = {t for t in tokens(f["pregunta"]) if len(t) > 3} & {t for t in toks if len(t) > 3}
        p += len(comunes)
        if p > mejor_p:
            mejor, mejor_p = f, p
    return mejor if mejor_p >= 2 else None
