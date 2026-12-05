"""Autenticación, registro de pacientes y creación segura del administrador."""
from __future__ import annotations

import hashlib
import sqlite3
from datetime import timedelta

from config import settings
from database.db import transaccion
from modules import actividad
from modules.seguridad import (ErrorValidacion, HASH_FICTICIO, hash_clave, validar_clave, validar_correo,
                               validar_nombre, validar_telefono, verificar_clave)


class ErrorAutenticacion(Exception):
    """Credenciales inválidas, cuenta inactiva o bloqueada (mensaje apto para la persona usuaria)."""


def hay_administrador(conn) -> bool:
    return conn.execute("SELECT 1 FROM usuarios WHERE rol='administrador' LIMIT 1").fetchone() is not None


def crear_administrador(conn, correo: str, nombre: str, clave: str, ahora=None) -> int:
    correo, nombre, clave = validar_correo(correo), validar_nombre(nombre), validar_clave(clave, "administrador")
    ahora = ahora or settings.ahora_lima()
    try:
        cur = conn.execute(
            "INSERT INTO usuarios(correo, clave_hash, rol, nombre, creado_en) VALUES (?,?,?,?,?)",
            (correo, hash_clave(clave), "administrador", nombre, ahora.isoformat(sep=" ")))
    except sqlite3.IntegrityError as exc:
        raise ErrorValidacion("Ya existe un usuario con ese correo.") from exc
    actividad.registrar(conn, cur.lastrowid, "admin_creado", "Administrador creado", ahora)
    return cur.lastrowid


def crear_administrador_desde_entorno(conn) -> bool:
    """Crea el administrador inicial usando secretos de entorno (nunca valores en el código).

    Variables: MIRANA_ADMIN_CORREO, MIRANA_ADMIN_NOMBRE (opcional), MIRANA_ADMIN_CLAVE.
    Solo actúa si todavía no existe ningún administrador.
    """
    if hay_administrador(conn):
        return False
    correo = settings.obtener_secreto("MIRANA_ADMIN_CORREO")
    clave = settings.obtener_secreto("MIRANA_ADMIN_CLAVE")
    if not correo or not clave:
        return False
    nombre = settings.obtener_secreto("MIRANA_ADMIN_NOMBRE", "Obstetra Administradora")
    crear_administrador(conn, correo, nombre, clave)
    return True


def diagnostico_admin() -> dict:
    """Indica si los secretos de la administradora están configurados (sin mostrar nunca sus valores)."""
    return {"correo": bool(settings.obtener_secreto("MIRANA_ADMIN_CORREO")),
            "clave": bool(settings.obtener_secreto("MIRANA_ADMIN_CLAVE"))}


def registrar_paciente(conn, nombre: str, correo: str, telefono: str, clave: str,
                       consentimiento: bool, ahora=None) -> dict:
    """Registro de paciente. Exige consentimiento y guarda su aceptación con fecha y versión."""
    if not consentimiento:
        raise ErrorValidacion("Debes aceptar el consentimiento para el tratamiento de tus datos personales.")
    nombre, correo = validar_nombre(nombre), validar_correo(correo)
    telefono = validar_telefono(telefono, obligatorio=True)
    clave = validar_clave(clave, "paciente")
    ahora = ahora or settings.ahora_lima()
    ts = ahora.isoformat(sep=" ")
    texto_hash = hashlib.sha256(settings.TEXTO_CONSENTIMIENTO.encode("utf-8")).hexdigest()
    try:
        with transaccion(conn):
            cur = conn.execute(
                "INSERT INTO usuarios(correo, clave_hash, rol, nombre, creado_en) VALUES (?,?,?,?,?)",
                (correo, hash_clave(clave), "paciente", nombre, ts))
            usuario_id = cur.lastrowid
            cur = conn.execute(
                "INSERT INTO pacientes(usuario_id, nombre, telefono, creado_en) VALUES (?,?,?,?)",
                (usuario_id, nombre, telefono, ts))
            paciente_id = cur.lastrowid
            conn.execute(
                "INSERT INTO consentimientos(paciente_id, version, texto_hash, aceptado_en) VALUES (?,?,?,?)",
                (paciente_id, settings.VERSION_CONSENTIMIENTO, texto_hash, ts))
            actividad.registrar(conn, usuario_id, "registro_paciente", f"paciente_id={paciente_id}", ahora)
    except sqlite3.IntegrityError as exc:
        raise ErrorValidacion("No se pudo completar el registro. Si ya tienes cuenta, inicia sesión.") from exc
    return {"usuario_id": usuario_id, "paciente_id": paciente_id}


def _actor_desde_fila(conn, fila) -> dict:
    paciente_id = None
    if fila["rol"] == "paciente":
        p = conn.execute("SELECT id FROM pacientes WHERE usuario_id=?", (fila["id"],)).fetchone()
        paciente_id = p["id"] if p else None
    return {"id": fila["id"], "nombre": fila["nombre"], "correo": fila["correo"],
            "rol": fila["rol"], "paciente_id": paciente_id}


def autenticar(conn, correo: str, clave: str, ahora=None) -> dict:
    """Valida credenciales con bloqueo temporal tras varios intentos fallidos."""
    ahora = ahora or settings.ahora_lima()
    mensaje_generico = "Correo o contraseña incorrectos."
    correo = (correo or "").strip().lower()[:120]
    fila = conn.execute("SELECT * FROM usuarios WHERE correo = ?", (correo,)).fetchone()
    if fila is None:
        verificar_clave(clave or "", HASH_FICTICIO)  # iguala el tiempo de respuesta
        raise ErrorAutenticacion(mensaje_generico)
    if fila["bloqueado_hasta"] and fila["bloqueado_hasta"] > ahora.isoformat(sep=" "):
        raise ErrorAutenticacion("Cuenta bloqueada temporalmente por varios intentos fallidos. Inténtalo más tarde.")
    if not verificar_clave(clave or "", fila["clave_hash"]):
        intentos = fila["intentos_fallidos"] + 1
        bloqueo = None
        if intentos >= settings.MAX_INTENTOS_FALLIDOS:
            bloqueo = (ahora + timedelta(minutes=settings.MINUTOS_BLOQUEO)).isoformat(sep=" ")
            intentos = 0
            actividad.registrar(conn, fila["id"], "cuenta_bloqueada", "Intentos fallidos", ahora)
        conn.execute("UPDATE usuarios SET intentos_fallidos=?, bloqueado_hasta=? WHERE id=?",
                     (intentos, bloqueo, fila["id"]))
        raise ErrorAutenticacion(mensaje_generico)
    if not fila["activo"]:
        raise ErrorAutenticacion("Tu cuenta está desactivada. Comunícate con el consultorio.")
    conn.execute("UPDATE usuarios SET intentos_fallidos=0, bloqueado_hasta=NULL, ultimo_acceso=? WHERE id=?",
                 (ahora.isoformat(sep=" "), fila["id"]))
    actividad.registrar(conn, fila["id"], "inicio_sesion", "", ahora)
    return _actor_desde_fila(conn, fila)


def cambiar_clave(conn, actor: dict, clave_actual: str, clave_nueva: str, ahora=None) -> None:
    from modules.permisos import exigir_sesion

    exigir_sesion(actor)
    fila = conn.execute("SELECT * FROM usuarios WHERE id=?", (actor["id"],)).fetchone()
    if not fila or not verificar_clave(clave_actual or "", fila["clave_hash"]):
        raise ErrorAutenticacion("La contraseña actual no es correcta.")
    clave_nueva = validar_clave(clave_nueva, actor["rol"])
    conn.execute("UPDATE usuarios SET clave_hash=? WHERE id=?", (hash_clave(clave_nueva), actor["id"]))
    actividad.registrar(conn, actor["id"], "cambio_clave", "", ahora)
