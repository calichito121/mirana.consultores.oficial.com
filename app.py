"""Punto de entrada de la aplicación Streamlit (Mirana Consultores).

Ejecutar:  streamlit run app.py

Control de acceso: todas las pantallas pasan por este enrutador. Una persona sin sesión solo ve el
login/registro; una paciente solo ve su área; solo la administradora ve el panel. Además, cada
operación de negocio vuelve a verificar permisos en la capa de datos (modules/permisos.py).
"""
import streamlit as st

from config import settings
from database import db
from modules import auth
from modules.seguridad import ErrorValidacion
from ui import sesion, tema, vistas_admin, vistas_paciente, vistas_publicas

def _icono():
    """Ícono de la pestaña del navegador: el logo (o un emoji si el archivo no está)."""
    try:
        from PIL import Image
        return Image.open(settings.BASE_DIR / "assets" / "logo_sandy_icono.png")
    except Exception:  # noqa: BLE001 - un ícono nunca debe impedir que la app abra
        return "💗"


st.set_page_config(page_title=settings.NOMBRE_APP, page_icon=_icono(), layout="wide", initial_sidebar_state="auto")


@st.cache_resource(show_spinner=False)
def preparar_sistema() -> bool:
    """Crea las tablas y el catálogo la primera vez. La cuenta de la administradora se crea en main(), en cada carga,
    para que un secreto mal escrito muestre un aviso claro en pantalla en lugar de romper la aplicación."""
    conn = db.conectar()
    try:
        db.inicializar(conn)
    finally:
        conn.close()
    return True


def main() -> None:
    tema.aplicar_tema()
    preparar_sistema()
    conn = db.conectar()
    try:
        if not auth.hay_administrador(conn):  # reintenta en cada carga: así los Secrets nuevos se aplican sin reiniciar
            try:
                auth.crear_administrador_desde_entorno(conn)
                st.session_state.pop("error_admin", None)
            except ErrorValidacion as exc:
                st.session_state["error_admin"] = str(exc)
        actor = sesion.actor_actual()
        if actor is None:
            vistas_publicas.pantalla_acceso(conn)
        elif actor["rol"] == "administrador":
            vistas_admin.mostrar(conn, actor)
        elif actor["rol"] == "paciente" and actor.get("paciente_id"):
            vistas_paciente.mostrar(conn, actor)
        else:
            st.error("Tu cuenta no tiene un rol válido. Cierra sesión e inténtalo nuevamente.")
            sesion.cerrar()
    finally:
        conn.close()


main()
