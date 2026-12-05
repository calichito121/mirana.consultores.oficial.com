# Mirana Consultores · Plataforma web con asistente virtual para citas y consultas obstétricas

Proyecto final del curso **Inteligencia Artificial y Machine Learning** (UAP). Sistema de gestión de citas con dos roles
(**obstetra/administradora** y **paciente**), asistente virtual de **IA clásica** (reglas + conocimiento experto) y un
módulo de **machine learning** (clasificación de intención con scikit-learn). Todo es **gratuito y de código abierto**
(Python, Streamlit, SQLite, pandas, scikit-learn, joblib).

> ⚠️ **Prototipo académico.** Todos los datos de demostración y de entrenamiento son **sintéticos**. El asistente **no
> diagnostica, no receta y no recomienda tratamientos**; las consultas sensibles se derivan a la obstetra. Los signos de
> alarma, los textos de preparación y los horarios incluidos son **ejemplos** que la obstetra debe validar antes de un uso real.

## Qué incluye
| Parte | Descripción |
|---|---|
| Aplicación web | Streamlit: login, registro con consentimiento, panel de la obstetra y área de la paciente |
| Base de datos | SQLite con 13 tablas, claves foráneas, restricciones y un **índice único que impide citas duplicadas** |
| Seguridad | Hash `scrypt`, bloqueo tras 5 intentos, permisos por rol en la capa de datos, consultas parametrizadas, secretos fuera del código |
| Asistente | Máquina de estados (reserva / reprogramación / cancelación), signos de alarma con prioridad absoluta, FAQ y reglas editables |
| Machine learning | `ml/`: dataset sintético, EDA, comparación de 4 modelos, validación cruzada, evaluación, guardado con joblib |
| Portada | Portada pública femenina con el asistente virtual con IA como protagonista, servicios, contenido educativo y WhatsApp |
| Pruebas | 122 pruebas automatizadas (`python -m unittest discover -s tests -t .`) |
| Manuales | `docs/MANUAL_*.md` |

## Instalación rápida (desde cero)
```bash
# 1) Python 3.10 o superior instalado. Abre una terminal en esta carpeta.
python -m venv .venv
# Windows:  .venv\Scripts\activate        macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt

# 2) Crea la cuenta de la administradora (la contraseña NO se guarda en el código)
python -m database.crear_admin

# 3) (Opcional) Carga datos sintéticos de demostración
python -m database.semillas_demo

# 4) Ejecuta la aplicación
streamlit run app.py
```
Se abrirá `http://localhost:8501`. Más detalle en `docs/MANUAL_INSTALACION_Y_EJECUCION.md`.

## Estructura de carpetas
```
app.py                    Punto de entrada y enrutador por rol
config/settings.py        Parámetros y lectura de secretos (entorno / st.secrets)
config/marca.py           Nombre, textos de la portada y WhatsApp (editable)
database/                 schema.sql, db.py (conexión, transacciones, respaldo), catálogo inicial, crear_admin, semillas_demo
modules/                  Lógica de negocio: auth, permisos, seguridad, pacientes, servicios, agenda, citas, alertas, conocimiento, reportes, actividad
modules/asistente/        motor (estados), texto, parseo, intenciones, seguridad_sanitaria, ml_intent
ml/                       plantillas, generar_dataset, entrenar
models/                   modelo_intenciones.joblib, metricas_modelo.json
data/                     dataset sintético y conjuntos de prueba (la base mirana.db NO se sube a Git)
assets/                   Logo (versiones 1024, 256 y 64 px)
ui/                       Pantallas Streamlit (portada, paciente, administradora, chat), tema, portada.py e ilustraciones.py
tests/                    122 pruebas automatizadas
docs/                     Manuales, diagramas, figuras de ML, registro de pruebas
.streamlit/               config.toml (tema) y secrets.toml.example
```

## Entrenar de nuevo el modelo
```bash
python -m ml.generar_dataset     # regenera datos sintéticos y conjuntos de prueba
python -m ml.entrenar            # compara modelos, evalúa y guarda models/*.joblib y metricas_modelo.json
```
Si Python o scikit-learn muestran una advertencia al cargar el `.joblib`, vuelve a entrenar (tarda ~1 minuto).
Versiones con las que se desarrolló y probó: Python 3.12, scikit-learn 1.9.1, pandas 3.0.6, numpy 2.5.4, matplotlib 3.11.2, joblib 1.6.0.

## Persistencia y despliegue gratuito
* **Local:** los datos se guardan en `data/mirana.db` y se conservan.
* **Nube gratuita (p. ej. Streamlit Community Cloud):** el disco puede reiniciarse y **perder la base**. Por eso el panel incluye
  «Reportes y respaldo» (descargar/restaurar la base). Los secretos se configuran en el panel de la plataforma, no en GitHub.
  Ver `docs/MANUAL_DESPLIEGUE.md`.

## Límites conocidos (resumen; el detalle está en el informe)
* Interfaz Streamlit **no ejecutada con Streamlit real** en el entorno donde se desarrolló (sin acceso a internet para instalarlo);
  se verificó con una prueba de humo con un doble de `streamlit`. Debe probarse manualmente (ver manual de pruebas).
* Un solo profesional: el índice único evita dos citas en el mismo horario de inicio.
* El modelo de ML se entrenó con datos sintéticos; su rendimiento con usuarios reales no está medido.

## Portada, WhatsApp y contenido
* El número de WhatsApp (+51 955 247 457) está en `config/marca.py`; se puede cambiar sin tocar código con el secreto `MIRANA_WHATSAPP` (solo dígitos, con código de país).
* Los servicios proceden del perfil público de Instagram de @obstetra_sandy. Horarios, duraciones y textos de preparación son **ejemplos**.
* El contenido educativo y los anuncios se editan desde el panel: **Contenido y anuncios**.
* Los textos de la portada («Sobre mí», titular, etc.) están en `config/marca.py`. Para cambiar la foto o las ilustraciones: `ui/ilustraciones.py` y `assets/`.
