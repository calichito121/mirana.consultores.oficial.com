"""Utilidades comunes de las pruebas: base en memoria, usuarios de ejemplo y reloj fijo."""
import unittest
from datetime import datetime

from database.db import conectar, inicializar
from modules import auth, pacientes, servicios

AHORA = datetime(2026, 12, 1, 8, 0, 0)  # martes 1-dic-2026, 08:00
CLAVE_ADMIN = "Admin-Prueba-2026x"
CLAVE_PAC = "ClavePrueba123"


class BaseDB(unittest.TestCase):
    def setUp(self):
        self.conn = conectar(":memory:")
        inicializar(self.conn)
        admin_id = auth.crear_administrador(self.conn, "obstetra@prueba.test", "Obstetra Prueba", CLAVE_ADMIN, AHORA)
        self.admin = auth.autenticar(self.conn, "obstetra@prueba.test", CLAVE_ADMIN, AHORA)
        self.ana = self.nueva_paciente("Ana Prueba", "ana@prueba.test", "987654321")
        self.bea = self.nueva_paciente("Beatriz Prueba", "bea@prueba.test", "912345678")
        self.serv = servicios.listar(self.conn)[0]["id"]

    def tearDown(self):
        self.conn.close()

    def nueva_paciente(self, nombre, correo, tel):
        auth.registrar_paciente(self.conn, nombre, correo, tel, CLAVE_PAC, True, AHORA)
        return auth.autenticar(self.conn, correo, CLAVE_PAC, AHORA)

    def proximo_dia_habil(self, dias=1):
        from datetime import timedelta
        d = AHORA.date() + timedelta(days=dias)
        while d.weekday() > 4:
            d += timedelta(days=1)
        return d
