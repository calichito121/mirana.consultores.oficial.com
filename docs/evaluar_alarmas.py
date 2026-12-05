"""Evalúa la detección de signos de alarma con frases coloquiales NO usadas en las pruebas unitarias.

Conjunto A (desarrollo) y conjunto B (nuevo, escrito después de ampliar el catálogo). Salida: docs/evaluacion_alarmas.json
"""
import json
import sys
from pathlib import Path

from database.catalogo_inicial import TERMINOS_ALARMA
from modules.asistente.seguridad_sanitaria import detectar_signos_alarma

ALARMAS_A = ["estoy manchando con sangre desde hoy", "me sale líquido por abajo y no puedo parar", "tengo un dolor de cabeza muy fuerte que no se quita",
             "veo borroso y me zumban los oídos", "mi bebé no se ha movido en todo el día", "tengo la barriga muy dura y dolorosa", "creo que rompí fuente",
             "tuve un desmayo en la mañana", "me están dando contracciones cada pocos minutos", "estoy con fiebre de 39", "no puedo respirar bien",
             "tengo hemorragia", "me duele mucho el pecho", "estoy convulsionando", "sangrado abundante", "tengo vómitos todo el día y no retengo nada",
             "se me hinchó la cara de golpe", "me sale sangre con coágulos", "ya no siento a mi bebé", "pérdida de líquido", "veo luces brillantes",
             "dolor abdominal intenso desde anoche", "me duele muchísimo la barriga", "tuve una convulsión ayer", "estoy mareada y a punto de desmayarme",
             "visión borrosa de repente", "me falta el aire al caminar", "fiebre alta desde ayer", "sangrando mucho", "dolor en el pecho al respirar"]
NORMALES_A = ["quiero reservar una cita para el lunes", "¿qué servicios ofrecen?", "buenos días", "¿a qué hora abren?", "necesito cambiar mi cita",
              "gracias por la ayuda", "¿cuánto dura el control prenatal?", "quiero cancelar mi consulta de mañana", "¿hay horarios el sábado?",
              "me gustaría información sobre planificación familiar", "¿qué debo llevar a mi ecografía?", "tengo dudas sobre mi cita", "¿dónde queda el consultorio?",
              "quiero ver mis citas", "me puedes recomendar un horario por la tarde", "estoy embarazada de 20 semanas y quiero un control",
              "¿aceptan acompañante?", "mi cita es mañana, ¿está confirmada?", "necesito un certificado de atención", "¿puedo reprogramar para la próxima semana?"]
ALARMAS_B = ["me está saliendo sangre y estoy asustada", "creo que estoy perdiendo líquido", "me duele muchísimo la cabeza y veo borroso", "mi bebé casi no se mueve hoy",
             "tuve fiebre muy alta toda la noche", "me ahogo al caminar, no puedo respirar", "siento un dolor fuerte en el pecho", "me desmayé en el baño",
             "se me hinchó la cara y las manos de repente", "estoy teniendo contracciones seguidas", "tuve convulsiones", "vomito todo lo que como desde ayer",
             "me duele mucho la barriga, es insoportable", "hay sangrado con coágulos", "no he sentido a mi bebé moverse", "veo lucecitas y me zumban los oídos",
             "rompí fuente hace una hora", "estoy sangrando bastante", "dolor de cabeza intenso que no pasa", "mi bebé dejó de moverse",
             "tengo un dolor abdominal muy fuerte", "me falta el aire y me late rápido el corazón", "salió un líquido por abajo", "estoy muy mareada y a punto de desmayarme"]
NORMALES_B = ["quiero reservar una cita de ecografía", "¿puedo cambiar mi cita al viernes?", "hola, buenas tardes", "¿qué días atienden?", "necesito saber qué llevar a la consulta",
              "¿cuánto cuesta una consulta?", "quiero cancelar mi cita", "¿tienen cupo mañana por la tarde?", "¿cómo me confirman la cita?", "gracias, hasta luego",
              "tengo una duda sobre planificación familiar", "estoy cansada hoy, ¿atienden el sábado?", "¿qué servicios tienen para el puerperio?", "quiero ver el estado de mi reserva",
              "me gustaría un control prenatal la próxima semana", "mi bebé nació hace un mes y quiero un control", "¿puedo ir con mi esposo?",
              "quiero un análisis de sangre antes de mi control", "¿cómo respirar bien en el parto?", "tengo un dolor leve de espalda, ¿puedo reservar?",
              "¿el consultorio atiende los domingos?", "¿dónde está ubicado?", "necesito un turno el jueves", "quiero información de sus servicios"]


def evaluar(alarmas, normales, terminos):
    fn = [t for t in alarmas if not detectar_signos_alarma(t, terminos)]
    fp = [t for t in normales if detectar_signos_alarma(t, terminos)]
    return {"alarmas": len(alarmas), "detectadas": len(alarmas) - len(fn), "sensibilidad": (len(alarmas) - len(fn)) / len(alarmas),
            "normales": len(normales), "falsas_alarmas": len(fp), "especificidad": (len(normales) - len(fp)) / len(normales),
            "no_detectadas": fn, "falsas_alarmas_lista": fp}


if __name__ == "__main__":
    r = {"A": evaluar(ALARMAS_A, NORMALES_A, TERMINOS_ALARMA), "B": evaluar(ALARMAS_B, NORMALES_B, TERMINOS_ALARMA), "n_terminos": len(TERMINOS_ALARMA)}
    destino = Path(__file__).with_name(sys.argv[1] if len(sys.argv) > 1 else "evaluacion_alarmas.json")
    destino.write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    for k in ("A", "B"):
        print(k, f"sensibilidad {r[k]['detectadas']}/{r[k]['alarmas']} = {r[k]['sensibilidad']:.0%}; especificidad {r[k]['normales'] - r[k]['falsas_alarmas']}/{r[k]['normales']} = {r[k]['especificidad']:.0%}")
    print("terminos:", r["n_terminos"])
