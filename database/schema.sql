-- Esquema de la base de datos de Mirana Consultores (SQLite).
-- Todas las fechas se guardan como texto ISO: 'YYYY-MM-DD' o 'YYYY-MM-DD HH:MM:SS'.

CREATE TABLE IF NOT EXISTS usuarios (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    correo            TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    clave_hash        TEXT    NOT NULL,
    rol               TEXT    NOT NULL CHECK (rol IN ('administrador', 'paciente')),
    nombre            TEXT    NOT NULL CHECK (length(nombre) BETWEEN 2 AND 80),
    activo            INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    intentos_fallidos INTEGER NOT NULL DEFAULT 0 CHECK (intentos_fallidos >= 0),
    bloqueado_hasta   TEXT,
    creado_en         TEXT    NOT NULL,
    ultimo_acceso     TEXT
);

CREATE TABLE IF NOT EXISTS pacientes (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id       INTEGER UNIQUE REFERENCES usuarios(id) ON DELETE SET NULL,
    nombre           TEXT    NOT NULL CHECK (length(nombre) BETWEEN 2 AND 80),
    telefono         TEXT,
    fecha_nacimiento TEXT,
    es_sintetico     INTEGER NOT NULL DEFAULT 0 CHECK (es_sintetico IN (0, 1)),
    activo           INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    creado_en        TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS consentimientos (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    paciente_id INTEGER NOT NULL REFERENCES pacientes(id) ON DELETE CASCADE,
    version     TEXT    NOT NULL,
    texto_hash  TEXT    NOT NULL,
    aceptado_en TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS servicios (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre         TEXT    NOT NULL UNIQUE COLLATE NOCASE CHECK (length(nombre) BETWEEN 3 AND 80),
    descripcion    TEXT    NOT NULL DEFAULT '',
    duracion_min   INTEGER NOT NULL CHECK (duracion_min BETWEEN 10 AND 180),
    preparacion    TEXT    NOT NULL DEFAULT '',
    palabras_clave TEXT    NOT NULL DEFAULT '',
    activo         INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1))
);

-- Disponibilidad semanal recurrente (0 = lunes ... 6 = domingo).
CREATE TABLE IF NOT EXISTS disponibilidad (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    dia_semana     INTEGER NOT NULL CHECK (dia_semana BETWEEN 0 AND 6),
    hora_inicio    TEXT    NOT NULL,
    hora_fin       TEXT    NOT NULL,
    minutos_bloque INTEGER NOT NULL CHECK (minutos_bloque BETWEEN 10 AND 120),
    activo         INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    CHECK (hora_inicio < hora_fin)
);

-- Bloqueos puntuales (feriados, capacitaciones, permisos, etc.).
CREATE TABLE IF NOT EXISTS bloqueos (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha       TEXT NOT NULL,
    hora_inicio TEXT NOT NULL,
    hora_fin    TEXT NOT NULL,
    motivo      TEXT NOT NULL DEFAULT '',
    creado_en   TEXT NOT NULL,
    CHECK (hora_inicio < hora_fin)
);

CREATE TABLE IF NOT EXISTS citas (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    paciente_id      INTEGER NOT NULL REFERENCES pacientes(id),
    servicio_id      INTEGER NOT NULL REFERENCES servicios(id),
    inicio           TEXT    NOT NULL,
    fin              TEXT    NOT NULL,
    estado           TEXT    NOT NULL DEFAULT 'pendiente'
                     CHECK (estado IN ('pendiente', 'confirmada', 'cancelada', 'atendida')),
    motivo           TEXT    NOT NULL DEFAULT '',
    canal            TEXT    NOT NULL DEFAULT 'web' CHECK (canal IN ('web', 'asistente', 'administracion')),
    nota_admin       TEXT    NOT NULL DEFAULT '',
    reprogramaciones INTEGER NOT NULL DEFAULT 0,
    creado_en        TEXT    NOT NULL,
    actualizado_en   TEXT    NOT NULL,
    CHECK (fin > inicio)
);
-- Un horario de inicio solo puede tener UNA cita activa (evita citas duplicadas).
CREATE UNIQUE INDEX IF NOT EXISTS ux_citas_inicio_activa
    ON citas(inicio) WHERE estado IN ('pendiente', 'confirmada');
CREATE INDEX IF NOT EXISTS ix_citas_paciente ON citas(paciente_id, inicio);
CREATE INDEX IF NOT EXISTS ix_citas_inicio ON citas(inicio);

CREATE TABLE IF NOT EXISTS preguntas_frecuentes (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    pregunta       TEXT    NOT NULL CHECK (length(pregunta) BETWEEN 5 AND 200),
    respuesta      TEXT    NOT NULL CHECK (length(respuesta) BETWEEN 5 AND 1000),
    palabras_clave TEXT    NOT NULL DEFAULT '',
    activa         INTEGER NOT NULL DEFAULT 1 CHECK (activa IN (0, 1))
);

-- Palabras clave por intención, editables desde el panel (sin tocar el código).
CREATE TABLE IF NOT EXISTS reglas_intencion (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    intencion      TEXT NOT NULL UNIQUE,
    palabras_clave TEXT NOT NULL DEFAULT '',
    activa         INTEGER NOT NULL DEFAULT 1 CHECK (activa IN (0, 1))
);

CREATE TABLE IF NOT EXISTS terminos_alarma (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    termino TEXT    NOT NULL UNIQUE,
    activo  INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1))
);

-- Registro de uso ANONIMIZADO: no guarda texto, nombre, teléfono ni paciente.
CREATE TABLE IF NOT EXISTS consultas_asistente (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha          TEXT    NOT NULL,
    sesion_anonima TEXT    NOT NULL,
    intencion_regla TEXT,
    intencion_ml    TEXT,
    confianza_ml    REAL,
    decision       TEXT    NOT NULL
                   CHECK (decision IN ('regla', 'ml', 'alarma', 'derivacion', 'no_entendido', 'flujo')),
    alarma         INTEGER NOT NULL DEFAULT 0 CHECK (alarma IN (0, 1)),
    derivada       INTEGER NOT NULL DEFAULT 0 CHECK (derivada IN (0, 1)),
    longitud       INTEGER NOT NULL DEFAULT 0
);

-- Alertas de signos de alarma y consultas derivadas a revisión humana.
CREATE TABLE IF NOT EXISTS alertas (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    tipo                TEXT    NOT NULL CHECK (tipo IN ('alarma', 'revision')),
    paciente_id         INTEGER REFERENCES pacientes(id),
    mensaje_anonimizado TEXT    NOT NULL,
    terminos            TEXT    NOT NULL DEFAULT '',
    estado              TEXT    NOT NULL DEFAULT 'pendiente' CHECK (estado IN ('pendiente', 'revisada')),
    creado_en           TEXT    NOT NULL,
    revisado_en         TEXT,
    nota_revision       TEXT    NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS registro_actividad (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER REFERENCES usuarios(id) ON DELETE SET NULL,
    accion     TEXT NOT NULL,
    detalle    TEXT NOT NULL DEFAULT '',
    creado_en  TEXT NOT NULL
);

-- Contenido educativo y anuncios de la portada (editable por la obstetra).
CREATE TABLE IF NOT EXISTS contenidos (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    tipo    TEXT    NOT NULL CHECK (tipo IN ('educativo', 'anuncio')),
    titulo  TEXT    NOT NULL CHECK (length(titulo) BETWEEN 3 AND 90),
    resumen TEXT    NOT NULL CHECK (length(resumen) BETWEEN 5 AND 300),
    etiqueta TEXT   NOT NULL DEFAULT '🌸',
    orden   INTEGER NOT NULL DEFAULT 0,
    activo  INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1))
);
