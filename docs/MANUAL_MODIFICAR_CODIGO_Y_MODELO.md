# Manual para modificar el código y reentrenar el modelo

## Qué archivo tocar para cada cambio
| Quiero… | Archivo |
|---|---|
| Cambiar el catálogo inicial (servicios, horarios, FAQ, reglas, signos de alarma de una base **nueva**) | `database/catalogo_inicial.py` (en una base existente se edita desde el panel) |
| Agregar una tabla o columna | `database/schema.sql` (en una base existente hace falta una migración manual) |
| Cambiar reglas de negocio de citas | `modules/citas.py`, `modules/agenda.py` |
| Cambiar el flujo del chat | `modules/asistente/motor.py` |
| Cambiar cómo se interpretan fechas/horas | `modules/asistente/parseo.py` |
| Cambiar pantallas | `ui/vistas_paciente.py`, `ui/vistas_admin*.py` |
| Cambiar colores | `.streamlit/config.toml` y `ui/tema.py` |
| Cambiar límites de seguridad | `config/settings.py` |

Después de cualquier cambio, ejecuta `python -m unittest discover -s tests -t .`.

## Reentrenar el modelo de intención
1. Para **agregar ejemplos**, edita `ml/plantillas.py` (listas de frases por intención; `{serv}`, `{dia}` y `{hora}` se reemplazan por variantes).
2. `python -m ml.generar_dataset`
3. `python -m ml.entrenar` (≈1 minuto). Imprime la comparación de modelos y actualiza `models/modelo_intenciones.joblib`, `models/metricas_modelo.json` y las figuras de `docs/figuras_ml/`.
4. Reinicia la aplicación.

**Rigor:** no agregues a `ml/plantillas.py` frases copiadas de los conjuntos de prueba (`PRUEBA_INDEPENDIENTE`, `PRUEBA_FINAL`); hay una prueba automática que detecta la fuga. El umbral de confianza se elige con el conjunto de *desarrollo*; el conjunto *final* solo sirve para informar el resultado.

## Agregar una nueva intención
1. Agregar la clave en `modules/conocimiento.INTENCIONES`, sus reglas en `database/catalogo_inicial.py` y su manejador en `Asistente._despachar`.
2. Agregar plantillas en `ml/plantillas.py` y reentrenar.
