"""Datos de la marca y de la portada. Todo lo de aquí es texto editable.

Fuente: perfil público de Instagram de @obstetra_sandy (servicios, enfoque y tono). Se dejaron fuera los datos que el perfil no
confirma (precios, dirección exacta, años de experiencia, colegiatura). Los horarios y las duraciones son valores de ejemplo
editables desde el panel de la obstetra.
"""
from config import settings

NOMBRE_MARCA = "Obstetra Sandy"
RAZON_SOCIAL = "Mirana Consultores S.A.C."
UBICACION = "Lima, Perú"
TITULAR = "Tu obstetra de confianza en todas las etapas de tu vida como mujer"
SUBTITULO = ("Te acompaño en tu embarazo y en cada etapa: métodos anticonceptivos, prevención, salud sexual e ITS. "
             "Un consultorio seguro, cercano y sin juicios.")
ESPECIALIDADES = ["Preparación para el parto", "Estimulación prenatal", "Prevención de cáncer", "Métodos anticonceptivos", "Orientación en salud sexual"]
SOBRE_MI = ("Soy obstetra y mi trabajo es acompañarte en tu embarazo y en todas tus etapas como mujer. Hablo claro y sin tecnicismos "
            "innecesarios, con calidez y sin tabúes, porque creo en la prevención, en la información y en que te sientas segura al preguntar.")
COMO_TRABAJO = [
    ("🤍", "Consultorio seguro", "Atención cercana, empática y sin juicios. Aquí puedes preguntar lo que quieras."),
    ("📚", "Información clara", "Te explico sin tecnicismos innecesarios para que entiendas y decidas con confianza."),
    ("🌷", "Prevención y acompañamiento", "Controles a tiempo y seguimiento real en cada etapa de tu vida."),
    ("🤖", "Siempre a tu alcance", "Mi asistente virtual te atiende las 24 horas para citas y dudas frecuentes."),
]

# WhatsApp: número en formato internacional sin '+' ni espacios. Se puede cambiar con la variable/secreto MIRANA_WHATSAPP.
WHATSAPP_POR_DEFECTO = "51955247457"


def whatsapp_numero() -> str:
    valor = settings.obtener_secreto("MIRANA_WHATSAPP", WHATSAPP_POR_DEFECTO) or ""
    return "".join(c for c in valor if c.isdigit())


def whatsapp_visible() -> str:
    n = whatsapp_numero()
    return f"+{n[:2]} {n[2:5]} {n[5:8]} {n[8:]}" if len(n) == 11 else (f"+{n}" if n else "")


def whatsapp_link(mensaje: str = "Hola, quiero agendar una cita") -> str:
    from urllib.parse import quote

    n = whatsapp_numero()
    return f"https://wa.me/{n}?text={quote(mensaje)}" if n else ""
