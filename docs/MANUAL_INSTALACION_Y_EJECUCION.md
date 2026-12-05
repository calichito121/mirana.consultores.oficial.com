# Manual de instalación y ejecución local (paso a paso, sin experiencia previa)

## 1. Requisitos
* Un computador con Windows, macOS o Linux y conexión a internet (solo para instalar).
* **Python 3.10 o superior** (descarga gratuita en python.org; en Windows marca «Add Python to PATH»).

## 2. Descargar el proyecto
Descomprime el ZIP del proyecto en una carpeta, por ejemplo `Mirana`. Abre una **terminal** dentro de esa carpeta
(Windows: clic derecho en la carpeta → «Abrir en Terminal»; macOS: Terminal → `cd ruta/Mirana`).

## 3. Crear el entorno e instalar dependencias
```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate        # macOS / Linux
pip install -r requirements.txt
```
(Si `python` no funciona, prueba `python3`.)

## 4. Crear la cuenta de la administradora (obligatorio, una sola vez)
```bash
python -m database.crear_admin
```
Escribe el correo, el nombre y una contraseña de **mínimo 12 caracteres con letras y números**. La contraseña no se muestra
ni se guarda en ningún archivo del proyecto (solo su hash en la base de datos).

*Alternativa para despliegues:* definir las variables de entorno `MIRANA_ADMIN_CORREO`, `MIRANA_ADMIN_NOMBRE` y
`MIRANA_ADMIN_CLAVE` (o en `.streamlit/secrets.toml`, copiando `secrets.toml.example`). El administrador se crea al iniciar,
solo si todavía no existe.

## 5. Datos de demostración (opcional)
```bash
python -m database.semillas_demo
```
Crea pacientes y citas **sintéticas** y una paciente de prueba cuyo correo y contraseña aleatoria se muestran **una sola vez** en pantalla.

## 6. Ejecutar
```bash
streamlit run app.py
```
Abre `http://localhost:8501`. Para detener: `Ctrl + C` en la terminal.

## 7. Ejecutar las pruebas automáticas
```bash
python -m unittest discover -s tests -t . -v
```
Deben pasar las 103 pruebas.

## 8. Problemas frecuentes
| Problema | Solución |
|---|---|
| «No module named streamlit» | Activa el entorno (`.venv`) y repite `pip install -r requirements.txt`. |
| Pantalla de login con aviso rojo «sin cuenta de administradora» | Ejecuta el paso 4. |
| Olvidaste la contraseña de la administradora | Borra `data/mirana.db` (se pierden los datos) y repite el paso 4, o restaura una copia de seguridad. |
| Advertencia al cargar el modelo | `python -m ml.entrenar` |
