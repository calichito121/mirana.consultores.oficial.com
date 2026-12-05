"""HTML de la portada pública (estilo cálido y femenino). Son funciones puras: devuelven texto HTML sin depender de Streamlit.

IMPORTANTE: Streamlit procesa el HTML con Markdown; por eso el HTML se genera sin sangrías ni líneas en blanco.
"""
from __future__ import annotations

import html

from config import marca
from ui import ilustraciones

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Nunito:wght@400;600;700;800&display=swap');
:root { --rosa:#E8588A; --rosa2:#F7799F; --rosa-claro:#FFEAF2; --lila:#8E6BC1; --lila-claro:#EFE6FA; --verde:#4FB83A; --texto:#3E2A38; --suave:#7A6272; }
html, body, [class*="css"], .stApp { font-family: 'Nunito', 'Segoe UI', system-ui, sans-serif; }
.stApp { background: linear-gradient(180deg,#FFF7FA 0%,#FFFFFF 38%,#FBF7FF 100%); }
.fl-barra { display:flex; align-items:center; justify-content:space-between; gap:12px; padding:.2rem 0 1rem 0; }
.fl-marca { display:flex; align-items:center; gap:.7rem; font-weight:800; font-size:1.2rem; color:var(--texto); }
.fl-marca img { width:46px; height:46px; }
.fl-marca small { display:block; font-weight:600; font-size:.74rem; color:var(--suave); }
.fl-btn { display:inline-flex; align-items:center; gap:.5rem; padding:.7rem 1.3rem; border-radius:999px; font-weight:800; text-decoration:none !important; transition:transform .15s, box-shadow .15s; }
.fl-btn:hover { transform:translateY(-2px); }
.fl-btn-wa { background:#25D366; color:#fff !important; box-shadow:0 6px 16px rgba(37,211,102,.35); }
.fl-btn-rosa { background:linear-gradient(135deg,var(--rosa2),var(--rosa)); color:#fff !important; box-shadow:0 6px 16px rgba(232,88,138,.35); }
.fl-hero { display:grid; grid-template-columns: 1.15fr .85fr; gap:1.5rem; align-items:center; background:linear-gradient(135deg,#FFE3EE 0%,#F1E7FB 100%);
           border-radius:32px; padding:2.4rem 2.4rem; overflow:hidden; position:relative; border:1px solid #F6D3E1; }
.fl-insignia { display:inline-flex; align-items:center; gap:.5rem; background:#fff; color:var(--lila); font-weight:800; font-size:.86rem; padding:.4rem .9rem; border-radius:999px; box-shadow:0 3px 10px rgba(142,107,193,.18); }
.fl-hero h1 { font-size:2.5rem; line-height:1.12; margin:.9rem 0 .8rem 0; color:var(--texto); font-weight:800; letter-spacing:-.02em; }
.fl-hero h1 em { font-style:normal; color:var(--rosa); }
.fl-hero p { color:#5E4755; font-size:1.08rem; line-height:1.6; margin:0 0 1.3rem 0; }
.fl-acciones { display:flex; flex-wrap:wrap; gap:.8rem; }
.fl-ilus { position:relative; max-width:380px; margin:0 auto; width:100%; }
.fl-ilus svg { width:100%; height:auto; display:block; }
.fl-burbuja { position:absolute; left:-4%; top:6%; max-width:62%; background:#fff; border-radius:18px 18px 18px 4px; padding:.7rem .9rem; font-size:.84rem; font-weight:700; color:var(--texto);
              box-shadow:0 8px 22px rgba(142,107,193,.25); }
.fl-burbuja b { color:var(--rosa); }
.fl-burbuja2 { position:absolute; right:-2%; bottom:10%; max-width:58%; background:linear-gradient(135deg,var(--rosa2),var(--rosa)); color:#fff; border-radius:18px 18px 4px 18px; padding:.6rem .85rem; font-size:.82rem; font-weight:700; box-shadow:0 8px 22px rgba(232,88,138,.35); }
.fl-puntos { display:grid; grid-template-columns:repeat(3,1fr); gap:.9rem; margin:1.1rem 0 .4rem 0; }
.fl-punto { background:#fff; border:1px solid #F3DCE6; border-radius:20px; padding:.9rem 1rem; display:flex; gap:.7rem; align-items:center; box-shadow:0 2px 10px rgba(232,88,138,.07); }
.fl-punto span { font-size:1.6rem; } .fl-punto b { display:block; color:var(--texto); } .fl-punto small { color:var(--suave); }
.fl-seccion { margin:2.6rem 0 0 0; }
.fl-seccion > h2 { font-size:1.75rem; font-weight:800; color:var(--texto); margin:0 0 .3rem 0; }
.fl-seccion > h2::after { content:""; display:block; width:54px; height:5px; border-radius:6px; background:linear-gradient(90deg,var(--rosa),var(--lila)); margin-top:.45rem; }
.fl-seccion > p.fl-lead { color:var(--suave); margin:.5rem 0 1.1rem 0; font-size:1.02rem; }
.fl-sobre { display:grid; grid-template-columns: .8fr 1.2fr; gap:1.4rem; align-items:center; background:#fff; border:1px solid #F3DCE6; border-radius:28px; padding:1.6rem; }
.fl-sobre .fl-chips { display:flex; flex-wrap:wrap; gap:.5rem; margin-top:.9rem; }
.fl-chip { background:var(--rosa-claro); color:#B23A68; font-weight:700; font-size:.88rem; padding:.35rem .8rem; border-radius:999px; }
.fl-foto { background:linear-gradient(135deg,#FFE3EE,#EFE6FA); border-radius:24px; padding:1.4rem; text-align:center; }
.fl-foto img.fl-logo-grande { width:96px; height:96px; }
.fl-foto h3 { margin:.7rem 0 0 0; color:var(--texto); font-weight:800; } .fl-foto small { color:var(--suave); font-weight:600; }
.fl-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(230px,1fr)); gap:1rem; }
.fl-card { background:#fff; border:1px solid #F3DCE6; border-radius:24px; padding:1.2rem; box-shadow:0 4px 16px rgba(232,88,138,.08); transition:transform .18s, box-shadow .18s; }
.fl-card:hover { transform:translateY(-4px); box-shadow:0 12px 26px rgba(232,88,138,.16); }
.fl-card h3 { font-size:1.05rem; margin:.8rem 0 .3rem 0; color:var(--texto); font-weight:800; } .fl-card p { margin:0; color:var(--suave); font-size:.94rem; line-height:1.5; }
.fl-ia { background:linear-gradient(135deg,#7E57C2 0%,#E8588A 100%); color:#fff; border-radius:30px; padding:2rem; display:grid; grid-template-columns:1.1fr .9fr; gap:1.5rem; align-items:center; }
.fl-ia h2 { color:#fff; font-size:1.8rem; margin:0 0 .5rem 0; font-weight:800; } .fl-ia p { color:#FFEAF6; line-height:1.6; margin:0 0 .8rem 0; }
.fl-pasos { display:grid; gap:.7rem; } .fl-paso { background:rgba(255,255,255,.16); border:1px solid rgba(255,255,255,.28); border-radius:18px; padding:.8rem 1rem; display:flex; gap:.8rem; align-items:center; }
.fl-paso i { font-style:normal; font-weight:800; background:#fff; color:var(--rosa); width:30px; height:30px; border-radius:50%; display:flex; align-items:center; justify-content:center; flex:0 0 auto; }
.fl-nota-ia { font-size:.84rem; color:#FFE0F0; background:rgba(0,0,0,.14); border-radius:14px; padding:.6rem .8rem; }
.fl-edu { background:#fff; border:1px solid #F3DCE6; border-radius:24px; overflow:hidden; box-shadow:0 4px 16px rgba(142,107,193,.09); }
.fl-edu .fl-portada { height:96px; display:flex; align-items:center; justify-content:center; font-size:2.6rem; background:linear-gradient(135deg,#FFD6E6,#E4D4F7); }
.fl-edu:nth-child(3n+2) .fl-portada { background:linear-gradient(135deg,#DDF3D6,#FFE3EE); } .fl-edu:nth-child(3n) .fl-portada { background:linear-gradient(135deg,#E4D4F7,#D5E8FB); }
.fl-edu .fl-cuerpo { padding:1rem 1.1rem 1.2rem 1.1rem; } .fl-edu h3 { margin:0 0 .35rem 0; font-size:1.02rem; color:var(--texto); font-weight:800; } .fl-edu p { margin:0; color:var(--suave); font-size:.92rem; line-height:1.5; }
.fl-anuncios { display:grid; grid-template-columns:repeat(auto-fit,minmax(280px,1fr)); gap:1rem; margin-bottom:1rem; }
.fl-anuncio { border-radius:22px; padding:1.1rem 1.3rem; color:#fff; display:flex; gap:1rem; align-items:center; background:linear-gradient(135deg,#F7799F,#E8588A); box-shadow:0 8px 20px rgba(232,88,138,.25); }
.fl-anuncio:nth-child(2n) { background:linear-gradient(135deg,#9B7AD0,#7E57C2); box-shadow:0 8px 20px rgba(126,87,194,.25); }
.fl-anuncio span { font-size:2.2rem; } .fl-anuncio b { display:block; font-size:1.05rem; } .fl-anuncio small { opacity:.95; font-size:.9rem; }
.fl-contacto { background:linear-gradient(135deg,#E9F9EE,#FFEAF2); border:1px solid #CDEBD6; border-radius:28px; padding:1.8rem; display:grid; grid-template-columns:1.2fr .8fr; gap:1.2rem; align-items:center; }
.fl-contacto h2 { margin:0 0 .4rem 0; color:var(--texto); font-size:1.6rem; font-weight:800; } .fl-contacto p { margin:0 0 1rem 0; color:#5E4755; }
.fl-tel { font-size:1.5rem; font-weight:800; color:#1E8A4C; letter-spacing:.02em; }
.fl-pie { margin:2.6rem 0 .5rem 0; padding:1.2rem 0 0 0; border-top:1px solid #F0D9E4; text-align:center; color:var(--suave); font-size:.86rem; }
@media (max-width: 780px) {
  .fl-hero, .fl-sobre, .fl-ia, .fl-contacto { grid-template-columns:1fr; padding:1.4rem; } .fl-hero h1 { font-size:1.85rem; }
  .fl-puntos { grid-template-columns:1fr; } .fl-burbuja { left:0; } .fl-burbuja2 { right:0; }
  .fl-barra .fl-btn span.fl-solo-pc { display:none; } .fl-seccion > h2 { font-size:1.45rem; }
}
"""


def _e(t) -> str:
    return html.escape(str(t), quote=True)


def _limpio(partes: list[str]) -> str:
    """Une los trozos sin sangrías ni líneas en blanco (si no, Markdown lo trata como código)."""
    return "".join(p.strip() for p in partes if p)


def _boton_wa(texto: str = "Escríbeme por WhatsApp", extra: str = "") -> str:
    link = marca.whatsapp_link()
    extra_html = f' <span class="fl-solo-pc">{_e(extra)}</span>' if extra else ""
    return (f'<a class="fl-btn fl-btn-wa" href="{_e(link)}" target="_blank" rel="noopener noreferrer">💬 <span>{_e(texto)}</span>{extra_html}</a>'
            if link else "")


def cabecera_y_hero(logo_b64: str) -> str:
    logo = f'<img alt="Logo" src="data:image/png;base64,{logo_b64}"/>' if logo_b64 else ""
    return _limpio([
        f'<div class="fl-barra"><div class="fl-marca">{logo}<div>{_e(marca.NOMBRE_MARCA)}<small>{_e(marca.UBICACION)} · Obstetricia</small></div></div>',
        _boton_wa("WhatsApp", marca.whatsapp_visible()), '</div>',
        '<div class="fl-hero"><div>',
        '<span class="fl-insignia">🤖 Asistente virtual con inteligencia artificial · 24 h</span>',
        f'<h1>Tu obstetra de confianza en <em>todas las etapas</em> de tu vida como mujer</h1>',
        f'<p>{_e(marca.SUBTITULO)}</p>',
        '<div class="fl-acciones"><span class="fl-btn fl-btn-rosa">👇 Prueba el asistente aquí abajo</span>', _boton_wa(), '</div></div>',
        f'<div class="fl-ilus">{ilustraciones.hero()}',
        '<div class="fl-burbuja">Hola 👋 Soy el <b>asistente virtual con IA</b>. ¿Quieres reservar una cita?</div>',
        '<div class="fl-burbuja2">Reserva, cambia o cancela conversando ✨</div></div></div>',
        '<div class="fl-puntos">',
        '<div class="fl-punto"><span>🤖</span><div><b>Asistente con IA</b><small>Responde y agenda por ti, 24 horas</small></div></div>',
        '<div class="fl-punto"><span>📅</span><div><b>Reserva en línea</b><small>Elige tu horario libre en segundos</small></div></div>',
        '<div class="fl-punto"><span>🤍</span><div><b>Consultorio seguro</b><small>Cercano, empático y sin juicios</small></div></div></div>',
    ])


def seccion_asistente_ia() -> str:
    return _limpio([
        '<div class="fl-seccion"><div class="fl-ia"><div>',
        '<h2>🤖 Asistente virtual con inteligencia artificial</h2>',
        '<p>Conversa como en WhatsApp: pídele una cita, cámbiala, cancélala o resuelve tus dudas frecuentes. Entiende cómo escribes, incluso con errores de ortografía, '
        'y siempre te pide confirmar antes de registrar algo.</p>',
        '<div class="fl-nota-ia">🛡️ Es un asistente automático: <b>no diagnostica, no receta ni indica tratamientos</b>. Si describes un signo de alarma te avisa que busques atención urgente, '
        'y las consultas sensibles las revisa la obstetra.</div></div>',
        '<div class="fl-pasos"><div class="fl-paso"><i>1</i><div>Escribe qué necesitas: <b>«quiero una cita mañana»</b></div></div>',
        '<div class="fl-paso"><i>2</i><div>Elige servicio, día y uno de los horarios libres</div></div>',
        '<div class="fl-paso"><i>3</i><div>Confirma con un <b>«sí»</b> y listo ✅</div></div></div></div></div>',
    ])


def bloque_contenido(educativos: list[dict], anuncios: list[dict], titulo: str = "Para ti") -> str:
    """Anuncios y tarjetas educativas (se usa también en el inicio de la paciente)."""
    ads = "".join(f'<div class="fl-anuncio"><span>{_e(a["etiqueta"])}</span><div><b>{_e(a["titulo"])}</b><small>{_e(a["resumen"])}</small></div></div>' for a in anuncios)
    edu = "".join(f'<div class="fl-edu"><div class="fl-portada">{_e(c["etiqueta"])}</div><div class="fl-cuerpo"><h3>{_e(c["titulo"])}</h3><p>{_e(c["resumen"])}</p></div></div>' for c in educativos)
    if not (ads or edu):
        return ""
    return _limpio([f'<div class="fl-seccion"><h2>{_e(titulo)}</h2>', f'<div class="fl-anuncios">{ads}</div>' if ads else "", f'<div class="fl-grid">{edu}</div>' if edu else "", '</div>'])


def resto(servicios: list[dict], educativos: list[dict], anuncios: list[dict], logo_b64: str) -> str:
    logo = f'<img class="fl-logo-grande" alt="Logo" src="data:image/png;base64,{logo_b64}"/>' if logo_b64 else ""
    chips = "".join(f'<span class="fl-chip">{_e(x)}</span>' for x in marca.ESPECIALIDADES)
    tarjetas = "".join(
        f'<div class="fl-card">{ilustraciones.icono_para_servicio(s["nombre"])}<h3>{_e(s["nombre"])}</h3><p>{_e(s["descripcion"])}</p></div>' for s in servicios)
    como = "".join(f'<div class="fl-card"><div style="font-size:2rem">{_e(i)}</div><h3>{_e(t)}</h3><p>{_e(d)}</p></div>' for i, t, d in marca.COMO_TRABAJO)
    ads = "".join(f'<div class="fl-anuncio"><span>{_e(a["etiqueta"])}</span><div><b>{_e(a["titulo"])}</b><small>{_e(a["resumen"])}</small></div></div>' for a in anuncios)
    edu = "".join(f'<div class="fl-edu"><div class="fl-portada">{_e(c["etiqueta"])}</div><div class="fl-cuerpo"><h3>{_e(c["titulo"])}</h3><p>{_e(c["resumen"])}</p></div></div>' for c in educativos)
    tel = marca.whatsapp_visible()
    contacto = _limpio([
        '<div class="fl-seccion"><div class="fl-contacto"><div><h2>Agenda tu cita</h2>',
        '<p>Reserva en línea con el asistente o la página, o escríbeme por WhatsApp y coordinamos juntas.</p>',
        _boton_wa("Agendar por WhatsApp"), '</div>',
        f'<div><div class="fl-tel">📱 {_e(tel)}</div><p style="margin-top:.5rem">📍 {_e(marca.UBICACION)}</p></div></div></div>',
    ]) if marca.whatsapp_link() else ""
    return _limpio([
        f'<div class="fl-seccion"><h2>Sobre mí</h2><div class="fl-sobre"><div class="fl-foto">{logo}<h3>{_e(marca.NOMBRE_MARCA)}</h3><small>Obstetra · {_e(marca.UBICACION)}</small></div>',
        f'<div><p style="color:#5E4755;line-height:1.7;margin:0">{_e(marca.SOBRE_MI)}</p><div class="fl-chips">{chips}</div></div></div></div>',
        f'<div class="fl-seccion"><h2>Servicios</h2><p class="fl-lead">Acompañamiento en cada etapa de tu vida como mujer.</p><div class="fl-grid">{tarjetas}</div></div>',
        seccion_asistente_ia(),
        f'<div class="fl-seccion"><h2>Cómo trabajo</h2><p class="fl-lead">Empatía, educación y atención real, sin tabúes.</p><div class="fl-grid">{como}</div></div>',
        f'<div class="fl-seccion"><h2>Contenido educativo</h2><p class="fl-lead">Temas que conversamos en consulta, explicados con claridad.</p><div class="fl-anuncios">{ads}</div><div class="fl-grid">{edu}</div></div>' if (edu or ads) else "",
        contacto,
        f'<div class="fl-pie">{_e(marca.NOMBRE_MARCA)} · {_e(marca.RAZON_SOCIAL)} · {_e(marca.UBICACION)}<br>Prototipo académico: los datos de demostración son sintéticos. Este sitio no reemplaza la atención médica; ante una urgencia acude a un servicio de emergencia.</div>',
    ])
