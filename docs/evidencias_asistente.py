"""Ejecuta conversaciones REALES con el motor del asistente (reloj fijo) y mide latencia. Salida: docs/evidencias_asistente.json"""
import json
import statistics
import time
from datetime import datetime, timedelta
from pathlib import Path

from database.db import conectar, inicializar
from modules import alertas, auth, citas
from modules.asistente.motor import Asistente, estado_inicial

AHORA = datetime(2026, 12, 1, 8, 0, 0)
conn = conectar(":memory:"); inicializar(conn)
auth.crear_administrador(conn, "obstetra@prueba.test", "Obstetra Prueba", "Admin-Prueba-2026x", AHORA)
admin = auth.autenticar(conn, "obstetra@prueba.test", "Admin-Prueba-2026x", AHORA)
auth.registrar_paciente(conn, "Ana Prueba", "ana@prueba.test", "987654321", "ClavePrueba123", True, AHORA)
ana = auth.autenticar(conn, "ana@prueba.test", "ClavePrueba123", AHORA)
bot = Asistente(conn, ana, ahora_fn=lambda: AHORA)
miercoles = AHORA.date() + timedelta(days=1)
f = f"{miercoles.day}/{miercoles.month}"


def conversar(titulo, mensajes):
    estado, turnos = estado_inicial(), []
    for m in mensajes:
        r, estado = bot.responder(m, estado)
        turnos.append({"paciente": m, "asistente": r["texto"], "estado": r["estado"], "tipo": r["tipo"], "decision": r["decision"]})
    return {"titulo": titulo, "turnos": turnos}


conv = [
    conversar("A. Reserva guiada completa (5 interacciones)", ["quiero una cita", "1", f, "1", "sí"]),
    conversar("B. Reserva con datos en el primer mensaje", [f"quiero una cita de control prenatal el {f} a las 10:30", "sí"]),
    conversar("C. Reprogramación por conversación", ["quiero cambiar mi cita", "1", f"{f} a las 11:30", "sí"]),
    conversar("D. Cancelación por conversación", ["quiero cancelar mi cita", "1", "sí"]),
    conversar("E. Signo de alarma durante una reserva", ["quiero reservar una cita", "tengo mucho sangrado"]),
    conversar("F. Consulta sensible derivada", ["¿qué pastilla puedo tomar para el dolor?"]),
    conversar("G. Mensajes no entendidos", ["asdf qwerty zzz", "lorem ipsum dolor"]),
    conversar("H. Fuera de alcance y pregunta frecuente", ["cuéntame un chiste", "¿dónde queda el consultorio?"]),
]
# Latencia (mensajes informativos variados, con el modelo ML cargado)
muestras = ["hola buenas tardes", "qué servicios ofrecen", "¿a qué hora atienden?", "quiero reserbar cita", "¿qué debo llevar a mi cita?",
            "cuándo es mi cita", "¿dónde queda el consultorio?", "tengo mucho sangrado", "¿qué medicamento puedo tomar?",
            "cuéntame un chiste", "necesito cancelr mi cita", "quiero turnito para mañana"]
bot.responder("hola", estado_inicial())  # calentamiento (carga del modelo)
tiempos = []
for i in range(300):
    t0 = time.perf_counter(); bot.responder(muestras[i % len(muestras)], estado_inicial()); tiempos.append((time.perf_counter() - t0) * 1000)
tiempos.sort()
salida = {"conversaciones": conv,
          "latencia_ms": {"mensajes": len(tiempos), "media": round(statistics.mean(tiempos), 1), "mediana": round(statistics.median(tiempos), 1),
                          "p95": round(tiempos[int(len(tiempos) * 0.95) - 1], 1), "max": round(max(tiempos), 1)},
          "alertas_generadas": [dict(a)["tipo"] for a in alertas.listar(conn, admin)],
          "citas_en_bd": [dict(c) for c in citas.listar_agenda(conn, admin, AHORA.date(), AHORA.date() + timedelta(days=30))]}
Path(__file__).with_name("evidencias_asistente.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
for c in conv:
    print("\n##", c["titulo"])
    for t in c["turnos"]:
        print(f"  Paciente: {t['paciente']}\n  [{t['estado']}/{t['tipo']}/{t['decision']}] {t['asistente'][:150]}")
print("\nLatencia:", salida["latencia_ms"]); print("Alertas:", salida["alertas_generadas"], "| citas:", len(salida["citas_en_bd"]))
