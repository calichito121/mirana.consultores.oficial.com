"""Estilos visuales (tema suave de consultorio obstétrico) y componentes de interfaz reutilizables."""
from __future__ import annotations

import base64
from functools import lru_cache

import streamlit as st

from config import settings
from ui import portada

RUTA_LOGO = settings.BASE_DIR / "assets" / "logo_sandy_256.png"

CSS = """
<style>

.block-container { padding-top: 1.6rem; max-width: 1180px; }
h1, h2, h3 { color: var(--texto); letter-spacing: -0.01em; }
.mir-hero { background:linear-gradient(135deg,#FFE3EE 0%,#F1E7FB 100%); border:1px solid #F6D3E1; border-radius:24px; padding:1.3rem 1.6rem; margin-bottom:1rem; }
.mir-hero { display:flex; align-items:center; gap:1rem; }
.mir-hero .mir-logo { width:68px; height:68px; flex:0 0 auto; }
.mir-hero h1 { margin:0 0 .2rem 0; font-size:1.7rem; }
.mir-hero p { margin:0; color:#6B5A61; }
.mir-card { background:#fff; border:1px solid #F3DCE6; border-radius:14px; padding:1rem 1.1rem;
            box-shadow:0 1px 3px rgba(196,92,122,.08); margin-bottom:.7rem; }
.mir-badge { display:inline-block; padding:.12rem .6rem; border-radius:999px; font-size:.78rem; font-weight:600; }
.mir-pendiente { background:#FFF3CD; color:#7A5B00; } .mir-confirmada { background:#D9F2E3; color:#14633B; }
.mir-cancelada { background:#F6D9DD; color:#8A1F2F; } .mir-atendida { background:#DDE8F7; color:#1F4A8A; }
.mir-aviso { background:#EEF6F6; border-left:4px solid var(--verde); padding:.6rem .9rem; border-radius:8px;
             font-size:.88rem; color:#2F5557; margin:.4rem 0 1rem 0; }
div[data-testid="stMetric"] { background:#fff; border:1px solid #F1D9E0; border-radius:14px; padding:.8rem 1rem; }
.stButton > button, .stFormSubmitButton > button { border-radius:10px; font-weight:600; }
@media (max-width: 640px) {
  .block-container { padding-left:.8rem; padding-right:.8rem; }
  .mir-hero { padding:1rem; } .mir-hero h1 { font-size:1.35rem; }
}
</style>
"""


def aplicar_tema() -> None:
    st.markdown(f"<style>{portada.CSS}</style>", unsafe_allow_html=True)
    st.markdown(CSS, unsafe_allow_html=True)


@lru_cache(maxsize=1)
def _logo_base64() -> str:
    try:
        return base64.b64encode(RUTA_LOGO.read_bytes()).decode("ascii")
    except OSError:
        return ""


def logo_base64() -> str:
    return _logo_base64()


def logo_sidebar() -> None:
    """Muestra el logo arriba del menú lateral (si el archivo existe)."""
    if RUTA_LOGO.exists():
        st.sidebar.image(str(RUTA_LOGO), width=84)


def encabezado(titulo: str, subtitulo: str = "") -> None:
    sub = f"<p>{subtitulo}</p>" if subtitulo else ""
    logo = _logo_base64()
    img = f'<img class="mir-logo" alt="Logo" src="data:image/png;base64,{logo}"/>' if logo else ""
    st.markdown(f'<div class="mir-hero">{img}<div><h1>{titulo}</h1>{sub}</div></div>', unsafe_allow_html=True)


def aviso(texto: str) -> None:
    st.markdown(f'<div class="mir-aviso">{texto}</div>', unsafe_allow_html=True)


def aviso_datos_sinteticos() -> None:
    aviso("🧪 <b>Prototipo académico.</b> Todos los datos de demostración son <b>sintéticos</b>; no corresponden a personas reales.")


def aviso_asistente_automatico() -> None:
    aviso("🤖 Estás conversando con un <b>asistente automático</b>. No diagnostica, no receta ni recomienda tratamientos; "
          "las consultas sensibles las revisa la obstetra. Ante una urgencia, acude a un servicio de emergencia.")


def insignia_estado(estado: str) -> str:
    return f'<span class="mir-badge mir-{estado}">{estado}</span>'
