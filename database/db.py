"""Acceso a SQLite: conexión, transacciones, inicialización y copias de respaldo."""
from __future__ import annotations

import shutil
import sqlite3
import tempfile
from contextlib import contextmanager
from pathlib import Path

from config import settings

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


class Fila(dict):
    """Fila de resultado: se comporta como un diccionario (se puede copiar, como exige Streamlit) y admite índice numérico (fila[0])."""
    __slots__ = ()

    def __getitem__(self, clave):
        if isinstance(clave, int):
            return list(self.values())[clave]
        return super().__getitem__(clave)


def _fabrica_filas(cursor, fila):
    return Fila(zip((d[0] for d in cursor.description), fila))


def conectar(ruta: str | Path | None = None) -> sqlite3.Connection:
    """Abre una conexión con claves foráneas activas y filas tipo diccionario.

    Se usa isolation_level=None (autocommit): las operaciones que modifican varias
    tablas usan explícitamente la función `transaccion`.
    """
    ruta = str(ruta or settings.DB_PATH)
    if ruta != ":memory:":
        Path(ruta).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(ruta, isolation_level=None, timeout=10)
    conn.row_factory = _fabrica_filas
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def transaccion(conn: sqlite3.Connection):
    """Transacción atómica (BEGIN IMMEDIATE evita reservas simultáneas del mismo horario)."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")


def inicializar(conn: sqlite3.Connection, con_catalogo: bool = True) -> None:
    """Crea las tablas (si no existen) y carga el catálogo inicial editable."""
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    conn.execute("PRAGMA foreign_keys = ON")
    if con_catalogo:
        from database.catalogo_inicial import cargar_catalogo_inicial

        cargar_catalogo_inicial(conn)
        from database.catalogo_inicial import actualizar_catalogo

        actualizar_catalogo(conn)


def respaldo_a_bytes(conn: sqlite3.Connection) -> bytes:
    """Genera una copia consistente de la base (API de respaldo de SQLite) como bytes."""
    with tempfile.TemporaryDirectory() as tmp:
        destino = Path(tmp) / "respaldo.db"
        dest_conn = sqlite3.connect(str(destino))
        try:
            conn.backup(dest_conn)
        finally:
            dest_conn.close()
        return destino.read_bytes()


def restaurar_desde_bytes(datos: bytes, ruta_destino: str | Path | None = None) -> None:
    """Restaura la base desde un respaldo, tras validar que es una base SQLite de Mirana."""
    ruta_destino = Path(ruta_destino or settings.DB_PATH)
    if not datos.startswith(b"SQLite format 3\x00"):
        raise ValueError("El archivo no es una base de datos SQLite válida.")
    with tempfile.TemporaryDirectory() as tmp:
        temporal = Path(tmp) / "entrada.db"
        temporal.write_bytes(datos)
        chk = sqlite3.connect(str(temporal))
        try:
            tablas = {r[0] for r in chk.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            requeridas = {"usuarios", "pacientes", "citas", "servicios", "disponibilidad"}
            if not requeridas <= tablas:
                raise ValueError("El respaldo no contiene las tablas esperadas del sistema.")
            if chk.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("El respaldo está dañado (falló la verificación de integridad).")
        finally:
            chk.close()
        ruta_destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(temporal, ruta_destino)
