"""Seguridad: hash de contraseñas, validación de entradas y enmascarado de datos personales."""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
import re
import unicodedata

# scrypt (RFC 7914) es un hash de contraseñas resistente a ataques con hardware especializado
# y viene incluido en la biblioteca estándar de Python (sin dependencias de pago ni externas).
_N, _R, _P, _DKLEN = 2 ** 14, 8, 1, 32


class ErrorValidacion(ValueError):
    """Error de validación con un mensaje apto para mostrar a la persona usuaria."""


def hash_clave(clave: str) -> str:
    sal = os.urandom(16)
    h = hashlib.scrypt(clave.encode("utf-8"), salt=sal, n=_N, r=_R, p=_P, dklen=_DKLEN)
    return "scrypt${}${}${}${}${}".format(
        _N, _R, _P, base64.b64encode(sal).decode(), base64.b64encode(h).decode())


def verificar_clave(clave: str, guardado: str) -> bool:
    try:
        esquema, n, r, p, sal_b64, h_b64 = guardado.split("$")
        if esquema != "scrypt":
            return False
        sal, esperado = base64.b64decode(sal_b64), base64.b64decode(h_b64)
        h = hashlib.scrypt(clave.encode("utf-8"), salt=sal, n=int(n), r=int(r), p=int(p), dklen=len(esperado))
        return hmac.compare_digest(h, esperado)
    except (ValueError, TypeError):
        return False


HASH_FICTICIO = hash_clave("clave-ficticia-para-igualar-tiempos")  # evita diferencias de tiempo


_RE_CORREO = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}$")
_RE_NOMBRE = re.compile(r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ][A-Za-zÁÉÍÓÚÜÑáéíóúüñ' .\-]{1,79}$")
_RE_TEL = re.compile(r"^(\+51)?9\d{8}$")
_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def limpiar_texto(texto: str, max_len: int = 500) -> str:
    """Quita caracteres de control, normaliza espacios y limita la longitud."""
    if texto is None:
        return ""
    texto = unicodedata.normalize("NFC", str(texto))
    texto = _CTRL.sub("", texto)
    texto = re.sub(r"[ \t]+", " ", texto).strip()
    return texto[:max_len]


def validar_correo(correo: str) -> str:
    correo = limpiar_texto(correo, 120).lower()
    if not _RE_CORREO.match(correo):
        raise ErrorValidacion("Ingresa un correo electrónico válido (ejemplo: nombre@correo.com).")
    return correo


def validar_nombre(nombre: str) -> str:
    nombre = limpiar_texto(nombre, 80)
    if not _RE_NOMBRE.match(nombre):
        raise ErrorValidacion("El nombre debe tener entre 2 y 80 letras (se permiten espacios, punto, guion y apóstrofe).")
    return nombre


def validar_telefono(telefono: str, obligatorio: bool = True) -> str | None:
    telefono = re.sub(r"[ \-()]", "", limpiar_texto(telefono, 20))
    if not telefono:
        if obligatorio:
            raise ErrorValidacion("Ingresa tu número de celular (9 dígitos, empieza con 9).")
        return None
    if not _RE_TEL.match(telefono):
        raise ErrorValidacion("El celular debe tener 9 dígitos y empezar con 9 (ejemplo: 987654321).")
    return telefono[-9:]


def validar_clave(clave: str, rol: str = "paciente") -> str:
    minimo = 12 if rol == "administrador" else 8
    if clave is None or len(clave) < minimo:
        raise ErrorValidacion(f"La contraseña debe tener al menos {minimo} caracteres.")
    if len(clave) > 128:
        raise ErrorValidacion("La contraseña no puede superar los 128 caracteres.")
    if not (re.search(r"[A-Za-z]", clave) and re.search(r"\d", clave)):
        raise ErrorValidacion("La contraseña debe combinar letras y números.")
    return clave


def validar_fecha_iso(valor: str, obligatorio: bool = False) -> str | None:
    from datetime import date

    valor = limpiar_texto(valor or "", 10)
    if not valor:
        if obligatorio:
            raise ErrorValidacion("Ingresa una fecha válida.")
        return None
    try:
        return date.fromisoformat(valor).isoformat()
    except ValueError as exc:
        raise ErrorValidacion("La fecha debe tener el formato AAAA-MM-DD.") from exc


def validar_hora(valor: str) -> str:
    valor = limpiar_texto(valor, 5)
    if not re.match(r"^([01]\d|2[0-3]):[0-5]\d$", valor):
        raise ErrorValidacion("La hora debe tener el formato HH:MM (24 horas), por ejemplo 09:30.")
    return valor


def proteger_celda_csv(valor):
    """Evita 'inyección de fórmulas' al abrir un CSV en Excel (celdas que empiezan con = + - @)."""
    if isinstance(valor, str) and valor[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + valor
    return valor


_RE_EMAIL_TXT = re.compile(r"[\w.+\-]+@[\w\-]+(\.[\w\-]+)+")
_RE_URL = re.compile(r"https?://\S+|www\.\S+")
_RE_NUMEROS = re.compile(r"(?<!\d)(\+?51[\s\-]?)?\d(?:[\s\-]?\d){7,10}(?!\d)")


def enmascarar_datos_personales(texto: str) -> str:
    """Reemplaza correos, enlaces, teléfonos y números de documento por marcadores."""
    texto = _RE_URL.sub("[ENLACE]", texto)
    texto = _RE_EMAIL_TXT.sub("[CORREO]", texto)
    texto = _RE_NUMEROS.sub("[NÚMERO]", texto)
    return texto
