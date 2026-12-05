"""Crea la cuenta de la administradora de forma interactiva y segura (la clave no se muestra ni se guarda en el código).

Uso:  python -m database.crear_admin
"""
import getpass

from database import db
from modules import auth
from modules.seguridad import ErrorValidacion


def main() -> None:
    conn = db.conectar()
    db.inicializar(conn)
    if auth.hay_administrador(conn):
        print("Ya existe una cuenta de administradora. No se creó otra.")
        return
    correo = input("Correo de la administradora: ").strip()
    nombre = input("Nombre completo: ").strip()
    clave = getpass.getpass("Contraseña (mínimo 12 caracteres, letras y números): ")
    if clave != getpass.getpass("Repite la contraseña: "):
        print("Las contraseñas no coinciden.")
        return
    try:
        auth.crear_administrador(conn, correo, nombre, clave)
    except ErrorValidacion as exc:
        print(f"No se pudo crear: {exc}")
    else:
        print("Administradora creada correctamente.")


if __name__ == "__main__":
    main()
