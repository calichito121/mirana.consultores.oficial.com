"""Genera el dataset SINTÉTICO de intenciones y el conjunto de prueba independiente.

Uso:  python -m ml.generar_dataset
Salida: data/dataset_intenciones_sintetico.csv  y  data/prueba_desarrollo_intenciones.csv y data/prueba_final_intenciones.csv
"""
from __future__ import annotations

import random
import re

import pandas as pd

from config import settings
from ml.plantillas import DIA, HORA, PLANTILLAS, PRUEBA_FINAL, PRUEBA_INDEPENDIENTE, SERV

SEMILLA = 42
VARIANTES_POR_PLANTILLA = 8


def _con_errores(texto: str, rng: random.Random) -> str:
    """Simula errores de escritura frecuentes: letra omitida, letras intercambiadas, sin tildes, sin signos."""
    modo = rng.choice(["omitir", "intercambiar", "sin_tildes", "sin_signos", "minusculas"])
    if modo == "sin_tildes":
        return texto.translate(str.maketrans("áéíóúÁÉÍÓÚ", "aeiouAEIOU"))
    if modo == "sin_signos":
        return re.sub(r"[¿?¡!,.]", "", texto)
    if modo == "minusculas":
        return texto.lower()
    palabras = texto.split()
    candidatas = [i for i, p in enumerate(palabras) if len(p) >= 5 and p.isalpha()]
    if not candidatas:
        return texto
    i = rng.choice(candidatas)
    p = palabras[i]
    j = rng.randrange(1, len(p) - 2)
    palabras[i] = p[:j] + p[j + 1:] if modo == "omitir" else p[:j] + p[j + 1] + p[j] + p[j + 2:]
    return " ".join(palabras)


def _tabla(d):
    return pd.DataFrame([{"id": i + 1, "texto": t, "intencion": k, "es_sintetico": True}
                         for i, (k, t) in enumerate((k, t) for k, ts in d.items() for t in ts)])


def generar():
    rng = random.Random(SEMILLA)
    filas, vistos = [], set()
    plantilla_id = 0
    for intencion, plantillas in PLANTILLAS.items():
        for plantilla in plantillas:
            plantilla_id += 1
            intentos = 0
            generadas = 0
            while generadas < VARIANTES_POR_PLANTILLA and intentos < 60:
                intentos += 1
                texto = plantilla.format(serv=rng.choice(SERV), dia=rng.choice(DIA), hora=rng.choice(HORA))
                texto = re.sub(r"\s+", " ", texto).strip()
                if rng.random() < 0.30:
                    texto = _con_errores(texto, rng)
                if (intencion, texto) in vistos:
                    continue
                vistos.add((intencion, texto))
                filas.append({"id": len(filas) + 1, "texto": texto, "intencion": intencion,
                              "plantilla_id": plantilla_id, "es_sintetico": True})
                generadas += 1
    dataset = pd.DataFrame(filas).sample(frac=1, random_state=SEMILLA).reset_index(drop=True)
    dataset["id"] = range(1, len(dataset) + 1)

    return dataset, _tabla(PRUEBA_INDEPENDIENTE), _tabla(PRUEBA_FINAL)


if __name__ == "__main__":
    ds, pr, fin = generar()
    ds.to_csv(settings.DATASET_PATH, index=False, encoding="utf-8")
    pr.to_csv(settings.PRUEBA_INDEPENDIENTE_PATH, index=False, encoding="utf-8")
    fin.to_csv(settings.PRUEBA_FINAL_PATH, index=False, encoding="utf-8")
    print(f"Dataset de entrenamiento: {len(ds)} mensajes, {ds['intencion'].nunique()} intenciones -> {settings.DATASET_PATH}")
    print(f"Prueba de desarrollo: {len(pr)} mensajes; prueba final: {len(fin)} mensajes")
