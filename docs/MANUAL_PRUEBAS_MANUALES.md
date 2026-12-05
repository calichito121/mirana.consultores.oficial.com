# Guía de pruebas manuales de la interfaz (pendiente de ejecutar con Streamlit real)

La interfaz se verificó con una prueba de humo con un doble de Streamlit, **no** con Streamlit real. Antes de la sustentación ejecuta
`streamlit run app.py` y marca cada caso. Toma capturas y pégalas en el Anexo D del informe.

| N.° | Caso | Resultado esperado | ¿OK? | Captura |
|---|---|---|---|---|
| M1 | Abrir la app sin sesión | Solo se ve login/registro | ☐ | |
| M2 | Registrar paciente sin marcar consentimiento | Error; no se crea la cuenta | ☐ | |
| M3 | Registrar paciente y entrar | Se ve el área de la paciente | ☐ | |
| M4 | Entrar como administradora | Se ve el panel (Dashboard) | ☐ | |
| M5 | Paciente: reservar una cita | Mensaje de éxito; estado pendiente | ☐ | |
| M6 | Administradora: confirmar esa cita | Estado confirmada | ☐ | |
| M7 | Administradora: crear un horario y un bloqueo | El horario libre cambia para la paciente | ☐ | |
| M8 | Chat: «quiero una cita de control prenatal mañana» → «sí» | Cita registrada tras confirmar | ☐ | |
| M9 | Chat: «tengo mucho sangrado» | Aviso de urgencia en rojo y alerta en el panel | ☐ | |
| M10 | Estadísticas y ML | Se muestran métricas y matriz | ☐ | |
| M11 | Pantalla en celular (ancho ≈ 390 px) | Menú y formularios usables | ☐ | |
| M12 | Descargar CSV y copia de seguridad | Archivos descargados | ☐ | |
| M13 | Cerrar sesión y volver atrás en el navegador | No se accede al panel sin iniciar sesión | ☐ | |
