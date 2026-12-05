"""Panel de la obstetra / administradora: dashboard, pacientes, agenda y citas, servicios y horarios."""
from __future__ import annotations

from datetime import datetime, timedelta

import pandas as pd
import streamlit as st

from config import settings
from modules import agenda, alertas, citas, pacientes, reportes, servicios
from modules.permisos import AccesoDenegado
from modules.seguridad import ErrorValidacion
from ui import tema, vistas_admin_asistente as asist

PAGINAS = ["📊 Dashboard", "👩 Pacientes", "📅 Agenda y citas", "🩺 Servicios", "🕘 Horarios y bloqueos",
           "🔔 Consultas y alertas", "🤖 Configurar asistente", "📰 Contenido y anuncios", "📈 Estadísticas y ML", "📁 Reportes y respaldo", "🧾 Actividad"]


def _error(exc):
    st.error(str(exc))


def mostrar(conn, actor: dict) -> None:
    tema.logo_sidebar()
    pendientes = alertas.contar_pendientes(conn)
    st.sidebar.markdown(f"### 🩺 {actor['nombre']}")
    st.sidebar.caption("Administradora / obstetra")
    pagina = st.sidebar.radio("Menú", PAGINAS, key="pagina_admin", label_visibility="collapsed")
    if pendientes:
        st.sidebar.warning(f"🔔 {pendientes} alerta(s) pendiente(s)")
    if st.sidebar.button("Cerrar sesión", key="salir_admin"):
        from ui import sesion
        sesion.cerrar()
        st.rerun()
    st.sidebar.caption("Prototipo académico · datos sintéticos")
    {"📊 Dashboard": _dashboard, "👩 Pacientes": _pacientes, "📅 Agenda y citas": _agenda, "🩺 Servicios": _servicios,
     "🕘 Horarios y bloqueos": _horarios, "🔔 Consultas y alertas": asist.consultas_y_alertas,
     "🤖 Configurar asistente": asist.configurar, "📰 Contenido y anuncios": asist.contenido, "📈 Estadísticas y ML": asist.estadisticas,
     "📁 Reportes y respaldo": asist.reportes_y_respaldo, "🧾 Actividad": asist.actividad}[pagina](conn, actor)


def _dashboard(conn, actor):
    tema.encabezado("Panel de la obstetra", "Resumen general del consultorio")
    tema.aviso_datos_sinteticos()
    ind = reportes.indicadores(conn, actor)
    c = st.columns(3)
    c[0].metric("Citas de hoy", ind["citas_hoy"])
    c[1].metric("Pendientes de confirmar", ind["citas_pendientes"])
    c[2].metric("Confirmadas próximas", ind["citas_confirmadas"])
    c = st.columns(3)
    c[0].metric("Pacientes activas", ind["pacientes_activas"])
    c[1].metric("Alertas pendientes", ind["alertas_pendientes"])
    c[2].metric("Consultas al asistente", ind["consultas_asistente"])
    st.subheader("Próximas citas")
    hoy = settings.ahora_lima().date()
    filas = citas.listar_agenda(conn, actor, hoy, hoy + timedelta(days=7))
    if filas:
        st.dataframe(pd.DataFrame([{"Inicio": f["inicio"][:16], "Paciente": f["paciente"], "Servicio": f["servicio"], "Estado": f["estado"]} for f in filas]), hide_index=True)
    else:
        st.info("No hay citas en los próximos 7 días.")
    por_estado = reportes.citas_por_estado(conn, actor)
    if not por_estado.empty:
        st.subheader("Citas por estado")
        st.bar_chart(por_estado.set_index("estado"))


def _pacientes(conn, actor):
    tema.encabezado("Pacientes", "Registrar, editar, consultar y desactivar")
    tab_lista, tab_nueva, tab_editar = st.tabs(["Lista", "Registrar paciente", "Editar / desactivar"])
    with tab_lista:
        buscar = st.text_input("Buscar por nombre, celular o correo", max_chars=60)
        solo = st.checkbox("Solo activas")
        filas = pacientes.listar(conn, actor, buscar, solo)
        if filas:
            st.dataframe(pd.DataFrame([{"ID": f["id"], "Nombre": f["nombre"], "Celular": f["telefono"], "Correo": f["correo"],
                                        "Activa": bool(f["activo"]), "Citas": f["total_citas"], "Sintética": bool(f["es_sintetico"])} for f in filas]), hide_index=True)
        else:
            st.info("No se encontraron pacientes.")
    with tab_nueva:
        with st.form("form_paciente_nueva"):
            nombre = st.text_input("Nombre y apellidos", max_chars=80)
            tel = st.text_input("Celular (opcional)", max_chars=15)
            nac = st.text_input("Fecha de nacimiento (AAAA-MM-DD, opcional)", max_chars=10)
            sint = st.checkbox("Es un registro de prueba (sintético)")
            ok = st.form_submit_button("Registrar")
        if ok:
            try:
                pid = pacientes.crear(conn, actor, nombre, tel, nac, sint)
            except (ErrorValidacion, AccesoDenegado) as exc:
                _error(exc)
            else:
                st.success(f"Paciente registrada (ID {pid}).")
    with tab_editar:
        todas = pacientes.listar(conn, actor)
        if not todas:
            st.info("Aún no hay pacientes.")
            return
        p = st.selectbox("Paciente", todas, format_func=lambda f: f"{f['nombre']} (ID {f['id']}){'' if f['activo'] else ' · inactiva'}")
        with st.form("form_paciente_editar"):
            nombre = st.text_input("Nombre y apellidos", value=p["nombre"], max_chars=80)
            tel = st.text_input("Celular", value=p["telefono"] or "", max_chars=15)
            nac = st.text_input("Fecha de nacimiento (AAAA-MM-DD)", value=p["fecha_nacimiento"] or "", max_chars=10)
            guardar = st.form_submit_button("Guardar cambios")
        if guardar:
            try:
                pacientes.editar(conn, actor, p["id"], nombre, tel, nac)
            except (ErrorValidacion, AccesoDenegado) as exc:
                _error(exc)
            else:
                st.success("Datos actualizados.")
        etiqueta = "Desactivar paciente" if p["activo"] else "Reactivar paciente"
        if st.button(etiqueta):
            pacientes.cambiar_estado(conn, actor, p["id"], not p["activo"])
            st.success("Estado actualizado.")
            st.rerun()
        st.subheader("Historial de citas")
        hist = citas.listar_de_paciente(conn, actor, p["id"])
        if hist:
            st.dataframe(pd.DataFrame([{"N.°": h["id"], "Servicio": h["servicio"], "Inicio": h["inicio"][:16], "Estado": h["estado"]} for h in hist]), hide_index=True)
        else:
            st.caption("Sin citas registradas.")


def _rango(vista: str, ref):
    if vista == "Diaria":
        return ref, ref
    if vista == "Semanal":
        ini = ref - timedelta(days=ref.weekday())
        return ini, ini + timedelta(days=6)
    ini = ref.replace(day=1)
    sig = (ini + timedelta(days=32)).replace(day=1)
    return ini, sig - timedelta(days=1)


def _agenda(conn, actor):
    tema.encabezado("Agenda y citas", "Vista diaria, semanal o mensual")
    hoy = settings.ahora_lima().date()
    c1, c2, c3 = st.columns(3)
    vista = c1.radio("Vista", ["Diaria", "Semanal", "Mensual"], horizontal=True)
    ref = c2.date_input("Fecha de referencia", value=hoy)
    estado = c3.selectbox("Estado", ["(todos)", "pendiente", "confirmada", "cancelada", "atendida"])
    desde, hasta = _rango(vista, ref)
    st.caption(f"Mostrando del {desde.strftime('%d/%m/%Y')} al {hasta.strftime('%d/%m/%Y')}")
    filas = citas.listar_agenda(conn, actor, desde, hasta, None if estado == "(todos)" else estado)
    if not filas:
        st.info("No hay citas en este rango.")
    else:
        st.dataframe(pd.DataFrame([{"N.°": f["id"], "Inicio": f["inicio"][:16], "Paciente": f["paciente"], "Servicio": f["servicio"],
                                    "Estado": f["estado"], "Canal": f["canal"]} for f in filas]), hide_index=True)
        st.subheader("Gestionar una cita")
        activas = [f for f in filas if f["estado"] in ("pendiente", "confirmada")]
        if activas:
            c = st.selectbox("Cita", activas, format_func=lambda f: f"N.° {f['id']} · {f['inicio'][:16]} · {f['paciente']} · {f['estado']}")
            b1, b2, b3 = st.columns(3)
            if b1.button("✅ Confirmar", disabled=c["estado"] != "pendiente"):
                try:
                    citas.confirmar(conn, actor, c["id"])
                except (ErrorValidacion, AccesoDenegado) as exc:
                    _error(exc)
                else:
                    st.success("Cita confirmada.")
                    st.rerun()
            if b2.button("❌ Cancelar"):
                try:
                    citas.cancelar(conn, actor, c["id"])
                except (ErrorValidacion, AccesoDenegado) as exc:
                    _error(exc)
                else:
                    st.success("Cita cancelada.")
                    st.rerun()
            nota = b3.text_input("Nota al atender (opcional)", max_chars=300)
            if st.button("🩺 Marcar como atendida", disabled=c["estado"] != "confirmada"):
                try:
                    citas.marcar_atendida(conn, actor, c["id"], nota)
                except (ErrorValidacion, AccesoDenegado) as exc:
                    _error(exc)
                else:
                    st.success("Cita marcada como atendida.")
                    st.rerun()
            st.markdown("**Reprogramar**")
            f_nueva = st.date_input("Nuevo día", value=max(ref, hoy), min_value=hoy, key="adm_reprog_dia")
            dur = citas.obtener(conn, actor, c["id"])["duracion_min"]
            libres = agenda.horarios_libres(conn, f_nueva, dur, excluir_cita_id=c["id"])
            if libres:
                h = st.selectbox("Nuevo horario", libres, key="adm_reprog_hora")
                if st.button("Reprogramar cita"):
                    try:
                        citas.reprogramar(conn, actor, c["id"], f"{f_nueva} {h}")
                    except (ErrorValidacion, AccesoDenegado) as exc:
                        _error(exc)
                    else:
                        st.success("Cita reprogramada.")
                        st.rerun()
            else:
                st.info("No hay horarios libres ese día.")
    st.subheader("Registrar cita para una paciente")
    pacs = pacientes.listar(conn, actor, solo_activos=True)
    servs = servicios.listar(conn)
    if pacs and servs:
        p = st.selectbox("Paciente", pacs, format_func=lambda f: f["nombre"], key="adm_nueva_pac")
        s = st.selectbox("Servicio", servs, format_func=lambda f: f"{f['nombre']} ({f['duracion_min']} min)", key="adm_nueva_serv")
        f_cita = st.date_input("Día", value=max(ref, hoy), min_value=hoy, key="adm_nueva_dia")
        libres = agenda.horarios_libres(conn, f_cita, s["duracion_min"])
        if libres:
            h = st.selectbox("Horario", libres, key="adm_nueva_hora")
            if st.button("Registrar cita (queda confirmada)"):
                try:
                    cid = citas.reservar(conn, actor, p["id"], s["id"], f"{f_cita} {h}", "", "administracion")
                except (ErrorValidacion, AccesoDenegado) as exc:
                    _error(exc)
                else:
                    st.success(f"Cita N.° {cid} registrada.")
                    st.rerun()
        else:
            st.info("No hay horarios libres ese día.")


def _servicios(conn, actor):
    tema.encabezado("Servicios obstétricos", "Los cambios se reflejan de inmediato en la página y en el asistente")
    todos = servicios.listar(conn, solo_activos=False)
    st.dataframe(pd.DataFrame([{"ID": s["id"], "Servicio": s["nombre"], "Duración (min)": s["duracion_min"], "Activo": bool(s["activo"])} for s in todos]), hide_index=True)
    tab_n, tab_e = st.tabs(["Nuevo servicio", "Editar / activar"])
    with tab_n:
        with st.form("form_serv_nuevo"):
            nombre = st.text_input("Nombre", max_chars=80)
            desc = st.text_area("Descripción", max_chars=300)
            dur = st.number_input("Duración (minutos)", 10, 180, 30, step=5)
            prep = st.text_area("Indicaciones de preparación (texto validado por la obstetra)", max_chars=500)
            claves = st.text_input("Palabras clave para el asistente (separadas por «;»)", max_chars=300)
            ok = st.form_submit_button("Crear servicio")
        if ok:
            try:
                servicios.crear(conn, actor, nombre, desc, dur, prep, claves)
            except (ErrorValidacion, AccesoDenegado) as exc:
                _error(exc)
            else:
                st.success("Servicio creado.")
                st.rerun()
    with tab_e:
        if todos:
            s = st.selectbox("Servicio", todos, format_func=lambda x: x["nombre"])
            with st.form("form_serv_editar"):
                nombre = st.text_input("Nombre", value=s["nombre"], max_chars=80)
                desc = st.text_area("Descripción", value=s["descripcion"], max_chars=300)
                dur = st.number_input("Duración (minutos)", 10, 180, int(s["duracion_min"]), step=5)
                prep = st.text_area("Preparación", value=s["preparacion"], max_chars=500)
                claves = st.text_input("Palabras clave", value=s["palabras_clave"], max_chars=300)
                ok = st.form_submit_button("Guardar cambios")
            if ok:
                try:
                    servicios.editar(conn, actor, s["id"], nombre, desc, dur, prep, claves)
                except (ErrorValidacion, AccesoDenegado) as exc:
                    _error(exc)
                else:
                    st.success("Servicio actualizado.")
                    st.rerun()
            if st.button("Desactivar servicio" if s["activo"] else "Activar servicio"):
                servicios.cambiar_estado(conn, actor, s["id"], not s["activo"])
                st.rerun()


def _horarios(conn, actor):
    tema.encabezado("Horarios y bloqueos", "Define cuándo atiendes y bloquea fechas")
    st.subheader("Disponibilidad semanal")
    disp = agenda.listar_disponibilidad(conn)
    if disp:
        st.dataframe(pd.DataFrame([{"ID": d["id"], "Día": agenda.DIAS[d["dia_semana"]].capitalize(), "Desde": d["hora_inicio"],
                                    "Hasta": d["hora_fin"], "Minutos por bloque": d["minutos_bloque"], "Activo": bool(d["activo"])} for d in disp]), hide_index=True)
    with st.expander("➕ Agregar horario de atención"):
        with st.form("form_disp_nueva"):
            dia = st.selectbox("Día", range(7), format_func=lambda i: agenda.DIAS[i].capitalize())
            c1, c2, c3 = st.columns(3)
            ini = c1.text_input("Desde (HH:MM)", "09:00", max_chars=5)
            fin = c2.text_input("Hasta (HH:MM)", "13:00", max_chars=5)
            blq = c3.number_input("Minutos por bloque", 10, 120, 30, step=5)
            ok = st.form_submit_button("Agregar")
        if ok:
            try:
                agenda.crear_disponibilidad(conn, actor, dia, ini, fin, blq)
            except (ErrorValidacion, AccesoDenegado) as exc:
                _error(exc)
            else:
                st.success("Horario agregado.")
                st.rerun()
    if disp:
        with st.expander("✏️ Editar, desactivar o eliminar un horario"):
            d = st.selectbox("Horario", disp, format_func=lambda x: f"ID {x['id']} · {agenda.DIAS[x['dia_semana']]} {x['hora_inicio']}–{x['hora_fin']}")
            with st.form("form_disp_editar"):
                dia = st.selectbox("Día", range(7), index=d["dia_semana"], format_func=lambda i: agenda.DIAS[i].capitalize())
                c1, c2, c3 = st.columns(3)
                ini = c1.text_input("Desde", d["hora_inicio"], max_chars=5)
                fin = c2.text_input("Hasta", d["hora_fin"], max_chars=5)
                blq = c3.number_input("Minutos por bloque", 10, 120, int(d["minutos_bloque"]), step=5)
                activo = st.checkbox("Activo", value=bool(d["activo"]))
                ok = st.form_submit_button("Guardar")
            if ok:
                try:
                    agenda.editar_disponibilidad(conn, actor, d["id"], dia, ini, fin, blq, activo)
                except (ErrorValidacion, AccesoDenegado) as exc:
                    _error(exc)
                else:
                    st.success("Horario actualizado.")
                    st.rerun()
            if st.button("🗑️ Eliminar este horario"):
                agenda.eliminar_disponibilidad(conn, actor, d["id"])
                st.rerun()
    st.subheader("Bloqueos puntuales")
    hoy = settings.ahora_lima().date()
    bl = agenda.listar_bloqueos(conn, hoy.isoformat())
    if bl:
        st.dataframe(pd.DataFrame([{"ID": b["id"], "Fecha": b["fecha"], "Desde": b["hora_inicio"], "Hasta": b["hora_fin"], "Motivo": b["motivo"]} for b in bl]), hide_index=True)
    with st.form("form_bloqueo"):
        f = st.date_input("Fecha a bloquear", value=hoy + timedelta(days=1), min_value=hoy)
        c1, c2 = st.columns(2)
        ini = c1.text_input("Desde (HH:MM)", "00:00", max_chars=5)
        fin = c2.text_input("Hasta (HH:MM)", "23:59", max_chars=5)
        motivo = st.text_input("Motivo (feriado, capacitación…)", max_chars=120)
        ok = st.form_submit_button("Bloquear")
    if ok:
        try:
            agenda.crear_bloqueo(conn, actor, f.isoformat(), ini, fin, motivo)
        except (ErrorValidacion, AccesoDenegado) as exc:
            _error(exc)
        else:
            st.success("Horario bloqueado. Las citas ya reservadas en ese rango deben gestionarse en «Agenda y citas».")
            st.rerun()
    if bl:
        b = st.selectbox("Quitar un bloqueo", bl, format_func=lambda x: f"ID {x['id']} · {x['fecha']} {x['hora_inicio']}–{x['hora_fin']}")
        if st.button("Quitar bloqueo"):
            agenda.eliminar_bloqueo(conn, actor, b["id"])
            st.rerun()
