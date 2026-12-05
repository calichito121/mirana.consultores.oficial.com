"""Panel de la obstetra (parte 2): alertas, configuración del asistente, estadísticas/ML, reportes y respaldo."""
from __future__ import annotations

from datetime import timedelta

import pandas as pd
import streamlit as st

from config import settings
from database import db
from modules import actividad as act
from modules import alertas, conocimiento, contenidos, reportes
from modules.asistente import ml_intent
from modules.permisos import AccesoDenegado
from modules.seguridad import ErrorValidacion
from ui import tema


def consultas_y_alertas(conn, actor):
    tema.encabezado("Consultas y alertas", "Signos de alarma detectados y consultas derivadas para tu revisión")
    tema.aviso("Los mensajes se guardan con teléfonos, correos y números enmascarados. Contacta a la paciente por los medios del consultorio.")
    c1, c2 = st.columns(2)
    estado = c1.selectbox("Estado", ["pendiente", "revisada", "(todos)"])
    tipo = c2.selectbox("Tipo", ["(todos)", "alarma", "revision"])
    filas = alertas.listar(conn, actor, None if estado == "(todos)" else estado, None if tipo == "(todos)" else tipo)
    if not filas:
        st.success("No hay alertas con ese filtro.")
        return
    for f in filas:
        icono = "🚨" if f["tipo"] == "alarma" else "📝"
        with st.expander(f"{icono} #{f['id']} · {f['creado_en'][:16]} · {f['paciente']} · {f['estado']}"):
            st.write(f["mensaje"])
            if f["terminos"]:
                st.caption(f"Términos detectados: {f['terminos']}")
            if f["telefono"]:
                st.caption(f"Celular de la paciente: {f['telefono']}")
            if f["estado"] == "pendiente":
                nota = st.text_input("Nota de revisión", key=f"nota_{f['id']}", max_chars=300)
                if st.button("Marcar como revisada", key=f"rev_{f['id']}"):
                    alertas.marcar_revisada(conn, actor, f["id"], nota)
                    st.rerun()
            else:
                st.caption(f"Revisada el {f['revisado_en']}. Nota: {f['nota_revision'] or '—'}")


def configurar(conn, actor):
    tema.encabezado("Configurar el asistente", "Edita respuestas, palabras clave y signos de alarma sin tocar el código")
    t1, t2, t3 = st.tabs(["Preguntas frecuentes", "Palabras clave por intención", "Signos de alarma"])
    with t1:
        faqs = conocimiento.listar_faq(conn)
        if faqs:
            st.dataframe(pd.DataFrame([{"ID": f["id"], "Pregunta": f["pregunta"], "Activa": bool(f["activa"])} for f in faqs]), hide_index=True)
        with st.expander("➕ Nueva pregunta frecuente"):
            with st.form("form_faq_nueva"):
                p = st.text_input("Pregunta", max_chars=200)
                r = st.text_area("Respuesta (no incluyas diagnósticos ni tratamientos)", max_chars=1000)
                k = st.text_input("Palabras clave (separadas por «;»)", max_chars=300)
                ok = st.form_submit_button("Crear")
            if ok:
                try:
                    conocimiento.crear_faq(conn, actor, p, r, k)
                except (ErrorValidacion, AccesoDenegado) as exc:
                    st.error(str(exc))
                else:
                    st.success("Pregunta creada; el asistente ya puede usarla.")
                    st.rerun()
        if faqs:
            with st.expander("✏️ Editar o eliminar"):
                f = st.selectbox("Pregunta", faqs, format_func=lambda x: f"{x['id']} · {x['pregunta']}")
                with st.form("form_faq_editar"):
                    p = st.text_input("Pregunta", value=f["pregunta"], max_chars=200)
                    r = st.text_area("Respuesta", value=f["respuesta"], max_chars=1000)
                    k = st.text_input("Palabras clave", value=f["palabras_clave"], max_chars=300)
                    a = st.checkbox("Activa", value=bool(f["activa"]))
                    ok = st.form_submit_button("Guardar")
                if ok:
                    try:
                        conocimiento.editar_faq(conn, actor, f["id"], p, r, k, a)
                    except (ErrorValidacion, AccesoDenegado) as exc:
                        st.error(str(exc))
                    else:
                        st.success("Guardado.")
                        st.rerun()
                if st.button("🗑️ Eliminar pregunta"):
                    conocimiento.eliminar_faq(conn, actor, f["id"])
                    st.rerun()
    with t2:
        st.caption("Escribe frases separadas por «;». No hace falta incluir tildes ni todas las variantes de escritura.")
        reglas = {r["intencion"]: r for r in conocimiento.listar_reglas(conn)}
        intencion = st.selectbox("Intención", conocimiento.INTENCIONES)
        actual = reglas.get(intencion)
        with st.form("form_regla"):
            texto = st.text_area("Palabras y frases clave", value=(actual["palabras_clave"] if actual else ""), height=160)
            activa = st.checkbox("Regla activa", value=bool(actual["activa"]) if actual else True)
            ok = st.form_submit_button("Guardar regla")
        if ok:
            try:
                conocimiento.guardar_regla(conn, actor, intencion, texto, activa)
            except (ErrorValidacion, AccesoDenegado) as exc:
                st.error(str(exc))
            else:
                st.success("Regla guardada; se aplica al siguiente mensaje.")
    with t3:
        tema.aviso("Los signos de alarma tienen <b>prioridad absoluta</b> sobre cualquier otra regla o predicción del modelo. "
                   "La lista inicial es un ejemplo y debe ser validada por la obstetra.")
        terminos = conocimiento.listar_terminos_alarma(conn)
        st.dataframe(pd.DataFrame([{"ID": t["id"], "Término": t["termino"], "Activo": bool(t["activo"])} for t in terminos]), hide_index=True)
        with st.form("form_alarma"):
            nuevo = st.text_input("Agregar signo de alarma", max_chars=80, help="Ejemplo: mareos fuertes")
            ok = st.form_submit_button("Agregar")
        if ok:
            try:
                conocimiento.agregar_termino_alarma(conn, actor, nuevo)
            except (ErrorValidacion, AccesoDenegado) as exc:
                st.error(str(exc))
            else:
                st.success("Término agregado.")
                st.rerun()
        t = st.selectbox("Activar / desactivar", terminos, format_func=lambda x: f"{x['termino']} ({'activo' if x['activo'] else 'inactivo'})")
        if st.button("Cambiar estado del término"):
            try:
                conocimiento.cambiar_estado_termino(conn, actor, t["id"], not t["activo"])
            except (ErrorValidacion, AccesoDenegado) as exc:
                st.error(str(exc))
            else:
                st.rerun()


def estadisticas(conn, actor):
    tema.encabezado("Estadísticas y machine learning", "Uso del asistente e indicadores del modelo")
    tab_u, tab_ml = st.tabs(["Uso del asistente", "Modelo de machine learning"])
    with tab_u:
        est = reportes.estadisticas_asistente(conn, actor)
        c = st.columns(3)
        c[0].metric("Mensajes procesados", est["total"])
        c[1].metric("Alarmas detectadas", est["por_decision"].get("alarma", 0))
        c[2].metric("Derivadas a revisión", est["por_decision"].get("derivacion", 0))
        if est["total"]:
            st.subheader("Cómo se resolvieron los mensajes")
            st.bar_chart(pd.DataFrame({"mensajes": est["por_decision"]}))
            por_int = reportes.consultas_por_intencion(conn, actor)
            if not por_int.empty:
                st.subheader("Mensajes por intención")
                st.bar_chart(por_int.set_index("intencion"))
            if est["comparables"]:
                st.write(f"Coincidencia reglas vs. modelo: **{est['coinciden']}/{est['comparables']}** "
                         f"({100 * est['coinciden'] / est['comparables']:.0f} %) en mensajes donde ambos opinaron.")
            if est["confianza_media_ml"] is not None:
                st.write(f"Confianza media del modelo: **{est['confianza_media_ml']:.2f}**")
        else:
            st.info("Todavía no hay conversaciones registradas.")
    with tab_ml:
        m = ml_intent.metricas()
        if not m:
            st.warning("No se encontró el modelo entrenado. Ejecuta `python -m ml.entrenar` (ver manual).")
            return
        st.success(f"Modelo cargado: **{m['modelo_elegido']}** · entrenado el {m['fecha_entrenamiento'][:10]} · scikit-learn {m['versiones']['scikit_learn']}")
        tema.aviso("🧪 El modelo se entrenó con mensajes <b>sintéticos</b> y solo <b>ayuda a reconocer la intención</b> cuando las reglas no entienden. "
                   "Nunca decide asuntos clínicos y nunca se evalúa antes de las reglas de seguridad.")
        pt, f = m["particion_prueba"], m["prueba_final"]
        c = st.columns(4)
        c[0].metric("Exactitud (partición de prueba)", f"{pt['accuracy']:.1%}")
        c[1].metric("F1 macro (partición de prueba)", f"{pt['f1_macro']:.1%}")
        c[2].metric("Exactitud (prueba final, modelo)", f"{f['modelo_ml']['accuracy']:.1%}")
        c[3].metric("Exactitud (prueba final, asistente)", f"{f['asistente_reglas_mas_ml']['accuracy']:.1%}")
        st.caption(f"Umbral de confianza del modelo: {m['umbral_confianza']} · Prueba final: {f['n']} mensajes escritos aparte, sin usar para ajustar.")
        st.subheader("Comparación de modelos (validación cruzada por plantilla)")
        st.dataframe(pd.DataFrame([{"Modelo": k, "Exactitud CV": round(v["cv_accuracy_media"], 3), "F1 macro CV": round(v["cv_f1_macro_media"], 3)}
                                   for k, v in m["comparacion_cv"].items()]), hide_index=True)
        st.subheader("Métricas por intención (partición de prueba)")
        st.dataframe(pd.DataFrame([{"Intención": k, "Precisión": round(v["precision"], 2), "Recall": round(v["recall"], 2), "F1": round(v["f1-score"], 2), "Casos": int(v["support"])}
                                   for k, v in pt["por_clase"].items()]), hide_index=True)
        for archivo, titulo in [("matriz_confusion_prueba.png", "Matriz de confusión (partición de prueba)"),
                                ("comparacion_modelos.png", "Comparación de modelos")]:
            ruta = settings.BASE_DIR / "docs" / "figuras_ml" / archivo
            if ruta.exists():
                st.image(str(ruta), caption=titulo)


def reportes_y_respaldo(conn, actor):
    tema.encabezado("Reportes y respaldo", "Exporta CSV y protege la información")
    hoy = settings.ahora_lima().date()
    c1, c2 = st.columns(2)
    desde = c1.date_input("Desde", value=hoy - timedelta(days=30), key="rep_desde")
    hasta = c2.date_input("Hasta", value=hoy + timedelta(days=30), key="rep_hasta")
    st.download_button("⬇️ Citas (CSV)", reportes.a_csv(reportes.exportar_citas(conn, actor, desde, hasta)), "citas.csv", "text/csv")
    st.download_button("⬇️ Pacientes (CSV)", reportes.a_csv(reportes.exportar_pacientes(conn, actor)), "pacientes.csv", "text/csv")
    st.download_button("⬇️ Alertas y derivaciones (CSV)", reportes.a_csv(reportes.exportar_alertas(conn, actor)), "alertas.csv", "text/csv")
    st.download_button("⬇️ Uso anonimizado del asistente (CSV)", reportes.a_csv(reportes.exportar_consultas(conn, actor)), "uso_asistente.csv", "text/csv")
    st.divider()
    st.subheader("Copia de seguridad de la base de datos")
    tema.aviso("En un servicio gratuito en la nube el almacenamiento puede reiniciarse y <b>perder los datos</b>. "
               "Descarga una copia con frecuencia y restáurala si hace falta. En tu computadora los datos se conservan en el archivo de la base.")
    st.download_button("💾 Descargar copia de seguridad (.db)", db.respaldo_a_bytes(conn), f"respaldo_mirana_{hoy}.db", "application/octet-stream")
    archivo = st.file_uploader("Restaurar desde una copia (.db)", type=["db"])
    if archivo is not None:
        st.warning("Restaurar reemplaza TODOS los datos actuales y cerrará tu sesión.")
        confirmar = st.checkbox("Entiendo que se reemplazarán los datos actuales")
        if st.button("Restaurar copia", disabled=not confirmar):
            try:
                db.restaurar_desde_bytes(archivo.getvalue())
            except ValueError as exc:
                st.error(str(exc))
            else:
                from ui import sesion
                sesion.cerrar()
                st.success("Copia restaurada. Inicia sesión nuevamente.")
                st.rerun()


def actividad(conn, actor):
    tema.encabezado("Registro de actividad", "Operaciones sensibles realizadas en el sistema")
    filas = act.listar(conn, 300)
    if filas:
        st.dataframe(pd.DataFrame([{"Fecha": f["creado_en"][:19], "Usuario": f["usuario"], "Acción": f["accion"], "Detalle": f["detalle"]} for f in filas]), hide_index=True)
    else:
        st.info("Sin actividad registrada.")


def contenido(conn, actor):
    tema.encabezado("Contenido y anuncios", "Lo que ven las visitantes en la portada y las pacientes en su inicio")
    tema.aviso("Escribe información general y clara. Evita diagnósticos, tratamientos o promesas médicas.")
    todos = contenidos.listar(conn, solo_activos=False)
    if todos:
        st.dataframe(pd.DataFrame([{"ID": c["id"], "Tipo": c["tipo"], "Título": c["titulo"], "Orden": c["orden"], "Activo": bool(c["activo"])} for c in todos]), hide_index=True)
    with st.expander("➕ Nuevo contenido o anuncio"):
        with st.form("form_contenido_nuevo"):
            tipo = st.selectbox("Tipo", contenidos.TIPOS)
            titulo = st.text_input("Título", max_chars=90)
            resumen = st.text_area("Resumen", max_chars=300)
            c1, c2 = st.columns(2)
            etiqueta = c1.text_input("Emoji", value="🌸", max_chars=8)
            orden = c2.number_input("Orden", 0, 99, 0)
            ok = st.form_submit_button("Crear")
        if ok:
            try:
                contenidos.crear(conn, actor, tipo, titulo, resumen, etiqueta, orden)
            except (ErrorValidacion, AccesoDenegado) as exc:
                st.error(str(exc))
            else:
                st.success("Contenido creado.")
                st.rerun()
    if todos:
        with st.expander("✏️ Editar, desactivar o eliminar"):
            c = st.selectbox("Contenido", todos, format_func=lambda x: f"{x['id']} · {x['tipo']} · {x['titulo']}")
            with st.form("form_contenido_editar"):
                tipo = st.selectbox("Tipo", contenidos.TIPOS, index=contenidos.TIPOS.index(c["tipo"]))
                titulo = st.text_input("Título", value=c["titulo"], max_chars=90)
                resumen = st.text_area("Resumen", value=c["resumen"], max_chars=300)
                c1, c2 = st.columns(2)
                etiqueta = c1.text_input("Emoji", value=c["etiqueta"], max_chars=8)
                orden = c2.number_input("Orden", 0, 99, int(c["orden"]))
                activo = st.checkbox("Visible", value=bool(c["activo"]))
                ok = st.form_submit_button("Guardar")
            if ok:
                try:
                    contenidos.editar(conn, actor, c["id"], tipo, titulo, resumen, etiqueta, orden, activo)
                except (ErrorValidacion, AccesoDenegado) as exc:
                    st.error(str(exc))
                else:
                    st.success("Guardado.")
                    st.rerun()
            if st.button("🗑️ Eliminar este contenido"):
                contenidos.eliminar(conn, actor, c["id"])
                st.rerun()
