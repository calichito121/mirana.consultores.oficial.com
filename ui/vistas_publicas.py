"""Pantallas sin sesión: inicio de sesión y registro de pacientes."""
from __future__ import annotations

import streamlit as st

from config import settings
from modules import auth, contenidos, servicios
from modules.seguridad import ErrorValidacion
from ui import chat, portada, sesion, tema


def pantalla_acceso(conn) -> None:
    st.markdown(portada.cabecera_y_hero(tema.logo_base64()), unsafe_allow_html=True)
    if msg := st.session_state.pop("aviso_login", None):
        st.warning(msg)
    if not auth.hay_administrador(conn):
        diag = auth.diagnostico_admin()
        st.error("El sistema aún no tiene una cuenta de administradora. Configúrala con los Secrets MIRANA_ADMIN_CORREO y "
                 "MIRANA_ADMIN_CLAVE o ejecutando `python -m database.crear_admin` (ver el manual de instalación).")
        st.info(f"Diagnóstico: correo configurado = {'sí' if diag['correo'] else 'NO'} · clave configurada = {'sí' if diag['clave'] else 'NO'}.")
        if st.session_state.get("error_admin"):
            st.warning(f"No se pudo crear la cuenta: {st.session_state['error_admin']}")
    tab_chat, tab_ingresar, tab_registro = st.tabs(["🤖 Asistente virtual", "🔐 Ingresar", "📝 Crear cuenta"])

    with tab_chat:
        chat.mostrar_chat_publico(conn)

    with tab_ingresar:
        with st.form("form_login"):
            correo = st.text_input("Correo electrónico", max_chars=120)
            clave = st.text_input("Contraseña", type="password", max_chars=128)
            enviar = st.form_submit_button("Ingresar")
        if enviar:
            try:
                actor = auth.autenticar(conn, correo, clave)
            except auth.ErrorAutenticacion as exc:
                st.error(str(exc))
            else:
                sesion.iniciar(actor)
                st.rerun()

    with tab_registro:
        st.caption("Tus datos se usan solo para gestionar tus citas (Ley N.° 29733).")
        with st.form("form_registro"):
            nombre = st.text_input("Nombre y apellidos", max_chars=80)
            correo_r = st.text_input("Correo electrónico", max_chars=120, key="correo_registro")
            telefono = st.text_input("Celular (9 dígitos)", max_chars=15, placeholder="987654321")
            c1, c2 = st.columns(2)
            clave1 = c1.text_input("Contraseña (mínimo 8, letras y números)", type="password", max_chars=128, key="clave_r1")
            clave2 = c2.text_input("Repite la contraseña", type="password", max_chars=128, key="clave_r2")
            with st.expander("Leer el consentimiento para el tratamiento de datos personales"):
                st.write(settings.TEXTO_CONSENTIMIENTO)
            acepto = st.checkbox("He leído y acepto el tratamiento de mis datos personales")
            enviar_r = st.form_submit_button("Crear mi cuenta")
        if enviar_r:
            try:
                if clave1 != clave2:
                    raise ErrorValidacion("Las contraseñas no coinciden.")
                auth.registrar_paciente(conn, nombre, correo_r, telefono, clave1, acepto)
            except ErrorValidacion as exc:
                st.error(str(exc))
            else:
                st.success("¡Cuenta creada! Ahora puedes iniciar sesión en la pestaña «Ingresar».")

    servicios_ord = sorted((dict(s) for s in servicios.listar(conn)), key=lambda s: s["id"])
    st.markdown(portada.resto(servicios_ord, [dict(c) for c in contenidos.listar(conn, "educativo")],
                              [dict(c) for c in contenidos.listar(conn, "anuncio")], tema.logo_base64()), unsafe_allow_html=True)
