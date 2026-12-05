"""Área personal de la paciente: inicio, servicios, reserva, mis citas, asistente y perfil."""
from __future__ import annotations

from datetime import datetime, timedelta

import pandas as pd
import streamlit as st

from config import settings
from modules import agenda, auth, citas, contenidos, pacientes, servicios
from modules.permisos import AccesoDenegado
from modules.seguridad import ErrorValidacion
from ui import chat, portada, tema

PAGINAS = ["🏠 Inicio", "🩺 Servicios y horarios", "📅 Reservar cita", "🗂️ Mis citas", "🤖 Asistente virtual con IA", "👤 Mi perfil y privacidad"]


def _fmt(inicio: str) -> str:
    d = datetime.strptime(inicio, "%Y-%m-%d %H:%M:%S")
    return f"{agenda.DIAS[d.weekday()].capitalize()} {d.strftime('%d/%m/%Y %H:%M')}"


def mostrar(conn, actor: dict) -> None:
    tema.logo_sidebar()
    st.sidebar.markdown(f"### 💗 Hola, {actor['nombre'].split(' ')[0]}")
    pagina = st.sidebar.radio("Menú", PAGINAS, key="pagina_paciente", label_visibility="collapsed")
    if st.sidebar.button("Cerrar sesión", key="salir_paciente"):
        from ui import sesion
        sesion.cerrar()
        st.rerun()
    st.sidebar.caption("Prototipo académico · datos sintéticos")
    {"🏠 Inicio": _inicio, "🩺 Servicios y horarios": _servicios, "📅 Reservar cita": _reservar,
     "🗂️ Mis citas": _mis_citas, "🤖 Asistente virtual con IA": lambda c, a: chat.mostrar_chat(c, a),
     "👤 Mi perfil y privacidad": _perfil}[pagina](conn, actor)


def _inicio(conn, actor):
    tema.encabezado(f"Bienvenida, {actor['nombre'].split(' ')[0]}", "Gestiona tus citas de forma simple y segura")
    proximas = citas.listar_de_paciente(conn, actor, actor["paciente_id"], True)
    c1, c2 = st.columns(2)
    c1.metric("Citas próximas", len(proximas))
    c2.metric("Citas en total", len(citas.listar_de_paciente(conn, actor, actor["paciente_id"])))
    st.subheader("Tu próxima cita")
    if proximas:
        c = proximas[0]
        st.markdown(f'<div class="mir-card"><b>{c["servicio"]}</b><br>{_fmt(c["inicio"])}<br>{tema.insignia_estado(c["estado"])}</div>', unsafe_allow_html=True)
    else:
        st.info("Aún no tienes citas próximas. Puedes reservar en «📅 Reservar cita» o conversando con el asistente.")
    bloque = portada.bloque_contenido([dict(c) for c in contenidos.listar(conn, "educativo")][:4], [dict(c) for c in contenidos.listar(conn, "anuncio")], "Para ti")
    if bloque:
        st.markdown(bloque, unsafe_allow_html=True)
    tema.aviso("Si tienes sangrado, pérdida de líquido, dolor intenso, fiebre alta, convulsiones o sientes que tu bebé se mueve menos, "
               "<b>acude de inmediato a un servicio de emergencia</b>. Este sistema no atiende urgencias.")


def _servicios(conn, actor):
    tema.encabezado("Servicios y horarios", "Lo que ofrece el consultorio")
    for s in servicios.listar(conn):
        st.markdown(f'<div class="mir-card"><b>{s["nombre"]}</b> · {s["duracion_min"]} min<br>{s["descripcion"]}<br>'
                    f'<small><b>Preparación:</b> {s["preparacion"] or "Se indicará al confirmar."}</small></div>', unsafe_allow_html=True)
    st.subheader("Horario de atención")
    for dia, rangos in agenda.resumen_semanal(conn):
        st.write(f"**{dia.capitalize()}:** {' y '.join(rangos)}")


def _reservar(conn, actor):
    tema.encabezado("Reservar cita", "Elige el servicio, el día y el horario")
    lista = servicios.listar(conn)
    if not lista:
        st.warning("No hay servicios disponibles por ahora.")
        return
    hoy = settings.ahora_lima().date()
    serv = st.selectbox("Servicio", lista, format_func=lambda s: f"{s['nombre']} ({s['duracion_min']} min)")
    fecha = st.date_input("Día", value=hoy + timedelta(days=1), min_value=hoy,
                          max_value=hoy + timedelta(days=settings.DIAS_MAXIMOS_RESERVA))
    libres = agenda.horarios_libres(conn, fecha, serv["duracion_min"])
    if not libres:
        st.info("No hay horarios libres ese día. Prueba con otra fecha.")
        return
    hora = st.selectbox("Horario disponible", libres)
    motivo = st.text_input("Motivo breve (opcional)", max_chars=200, help="No escribas datos médicos detallados.")
    if st.button("Reservar cita"):
        try:
            cid = citas.reservar(conn, actor, actor["paciente_id"], serv["id"], f"{fecha} {hora}", motivo, "web")
        except (ErrorValidacion, AccesoDenegado) as exc:
            st.error(str(exc))
        else:
            st.success(f"✅ Cita N.° {cid} registrada para el {fecha.strftime('%d/%m/%Y')} a las {hora}. "
                       "Queda pendiente hasta que la obstetra la confirme.")


def _mis_citas(conn, actor):
    tema.encabezado("Mis citas", "Estado, historial y cambios")
    todas = citas.listar_de_paciente(conn, actor, actor["paciente_id"])
    if not todas:
        st.info("Todavía no tienes citas registradas.")
        return
    df = pd.DataFrame([{"N.°": c["id"], "Servicio": c["servicio"], "Fecha y hora": _fmt(c["inicio"]), "Estado": c["estado"],
                        "Reprogramaciones": c["reprogramaciones"]} for c in reversed(todas)])
    st.dataframe(df, hide_index=True)
    activas = [c for c in todas if c["estado"] in ("pendiente", "confirmada") and c["inicio"] > settings.ahora_lima().strftime("%Y-%m-%d %H:%M:%S")]
    if not activas:
        return
    st.subheader("Modificar una cita")
    elegida = st.selectbox("Cita", activas, format_func=lambda c: f"N.° {c['id']} · {c['servicio']} · {_fmt(c['inicio'])}")
    t1, t2 = st.tabs(["Reprogramar", "Cancelar"])
    with t1:
        hoy = settings.ahora_lima().date()
        fecha = st.date_input("Nuevo día", value=hoy + timedelta(days=1), min_value=hoy,
                              max_value=hoy + timedelta(days=settings.DIAS_MAXIMOS_RESERVA), key="nuevo_dia")
        dur = citas.obtener(conn, actor, elegida["id"])["duracion_min"]
        libres = agenda.horarios_libres(conn, fecha, dur, excluir_cita_id=elegida["id"])
        if libres:
            hora = st.selectbox("Nuevo horario", libres, key="nueva_hora")
            if st.button("Confirmar reprogramación"):
                try:
                    citas.reprogramar(conn, actor, elegida["id"], f"{fecha} {hora}")
                except (ErrorValidacion, AccesoDenegado) as exc:
                    st.error(str(exc))
                else:
                    st.success("Cita reprogramada. Queda pendiente de confirmación.")
                    st.rerun()
        else:
            st.info("No hay horarios libres ese día.")
    with t2:
        st.warning("Al cancelar, el horario quedará libre para otras pacientes.")
        if st.button("Cancelar esta cita"):
            try:
                citas.cancelar(conn, actor, elegida["id"])
            except (ErrorValidacion, AccesoDenegado) as exc:
                st.error(str(exc))
            else:
                st.success("Cita cancelada.")
                st.rerun()


def _perfil(conn, actor):
    tema.encabezado("Mi perfil y privacidad", "Tus datos y tu consentimiento")
    p = pacientes.obtener(conn, actor, actor["paciente_id"])
    with st.form("form_perfil"):
        nombre = st.text_input("Nombre y apellidos", value=p["nombre"], max_chars=80)
        telefono = st.text_input("Celular", value=p["telefono"] or "", max_chars=15)
        guardar = st.form_submit_button("Guardar cambios")
    if guardar:
        try:
            pacientes.editar(conn, actor, actor["paciente_id"], nombre, telefono, p["fecha_nacimiento"] or "")
        except (ErrorValidacion, AccesoDenegado) as exc:
            st.error(str(exc))
        else:
            st.success("Datos actualizados.")
    st.write(f"**Correo:** {p['correo']}")
    for c in pacientes.consentimientos(conn, actor, actor["paciente_id"]):
        st.caption(f"Consentimiento {c['version']} aceptado el {c['aceptado_en']}")
    with st.expander("Cambiar contraseña"):
        with st.form("form_clave"):
            actual = st.text_input("Contraseña actual", type="password")
            nueva = st.text_input("Contraseña nueva (mínimo 8, letras y números)", type="password")
            ok = st.form_submit_button("Cambiar contraseña")
        if ok:
            try:
                auth.cambiar_clave(conn, actor, actual, nueva)
            except (ErrorValidacion, auth.ErrorAutenticacion) as exc:
                st.error(str(exc))
            else:
                st.success("Contraseña actualizada.")
    with st.expander("Cómo se usan tus datos"):
        st.write(settings.TEXTO_CONSENTIMIENTO)
