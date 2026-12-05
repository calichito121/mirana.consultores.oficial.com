"""Interfaz de chat del asistente virtual: para pacientes con sesión y versión informativa para visitantes."""
from __future__ import annotations

import streamlit as st

from config import marca, settings
from modules.asistente.motor import Asistente, estado_inicial
from ui import tema

BIENVENIDA = ("¡Hola! Soy el asistente virtual con inteligencia artificial de Obstetra Sandy. Puedo ayudarte a reservar, reprogramar o cancelar "
              "citas, ver tus citas, contarte sobre servicios y horarios, y resolver preguntas frecuentes. ¿En qué te ayudo?")
BIENVENIDA_PUBLICA = ("¡Hola! 👋 Soy el asistente virtual con inteligencia artificial. Sin iniciar sesión puedo contarte sobre **servicios, horarios y "
                      "preguntas frecuentes**. Para reservar o cambiar una cita, inicia sesión o crea tu cuenta. Prueba escribiendo: «¿qué servicios ofrecen?»")
MAX_MENSAJES_VISITANTE = 40


def _conversar(conn, actor, pref: str, bienvenida: str, limite: int | None = None) -> None:
    k_msgs, k_est = f"{pref}_mensajes", f"{pref}_estado"
    if k_msgs not in st.session_state:
        st.session_state[k_msgs] = [{"rol": "assistant", "texto": bienvenida, "tipo": "normal"}]
        st.session_state[k_est] = estado_inicial()
    for m in st.session_state[k_msgs]:
        with st.chat_message(m["rol"]):
            if m.get("tipo") == "alarma":
                st.error(m["texto"])
            else:
                st.markdown(m["texto"])
    enviados = sum(1 for m in st.session_state[k_msgs] if m["rol"] == "user")
    if limite is not None and enviados >= limite:
        wa = f" Escríbenos al WhatsApp {marca.whatsapp_visible()}." if marca.whatsapp_link() else ""
        st.info("Llegaste al límite de mensajes de esta demostración. Crea tu cuenta para seguir conversando." + wa)
        return
    entrada = st.chat_input("Escribe tu mensaje…", max_chars=settings.MAX_LONGITUD_MENSAJE * 3, key=f"entrada_{pref}")
    if entrada:
        st.session_state[k_msgs].append({"rol": "user", "texto": entrada, "tipo": "normal"})
        respuesta, nuevo = Asistente(conn, actor).responder(entrada, st.session_state[k_est])
        st.session_state[k_est] = nuevo
        st.session_state[k_msgs].append({"rol": "assistant", "texto": respuesta["texto"], "tipo": respuesta["tipo"]})
        st.rerun()
    if st.button("🔄 Empezar una conversación nueva", key=f"nuevo_{pref}"):
        st.session_state.pop(k_msgs, None)
        st.session_state.pop(k_est, None)
        st.rerun()


def mostrar_chat(conn, actor: dict) -> None:
    tema.encabezado("Asistente virtual con IA", "Reserva y consulta conversando")
    tema.aviso_asistente_automatico()
    _conversar(conn, actor, "chat", BIENVENIDA)


def mostrar_chat_publico(conn) -> None:
    """Chat para visitantes sin sesión: solo información general (no puede crear ni modificar citas)."""
    tema.aviso_asistente_automatico()
    _conversar(conn, None, "chat_pub", BIENVENIDA_PUBLICA, MAX_MENSAJES_VISITANTE)
