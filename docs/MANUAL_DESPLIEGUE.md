# Despliegue gratuito (GitHub + Streamlit Community Cloud)

> Las condiciones de los planes gratuitos pueden cambiar. **Verifica en el sitio oficial de Streamlit Community Cloud** antes de depender de ellas. En el momento de desarrollar este proyecto no fue posible desplegarlo ni comprobar un enlace público; por eso este documento describe el procedimiento pero **no incluye ningún enlace**.

1. Crea una cuenta gratuita en GitHub y un repositorio **privado** nuevo; sube el contenido del proyecto. El archivo `.gitignore` ya excluye `secrets.toml`, `.env` y las bases `*.db`: **verifica que no suban**.
2. En Streamlit Community Cloud, conecta tu cuenta de GitHub, elige el repositorio, la rama principal y `app.py` como archivo de entrada.
3. En *Advanced settings → Secrets* pega (con tus valores):
   ```toml
   MIRANA_ADMIN_CORREO = "obstetra@tu-dominio.com"
   MIRANA_ADMIN_NOMBRE = "Nombre de la Obstetra"
   MIRANA_ADMIN_CLAVE  = "una-clave-larga-y-unica"
   ```
4. Despliega. Al primer inicio se crean las tablas, el catálogo y la administradora.

## Persistencia en la nube (limitación importante)
El disco de un servicio gratuito es **efímero**: al reiniciarse o reimplementarse la aplicación, `data/mirana.db` puede perderse. Soluciones gratuitas incluidas/propuestas:
* **Incluida:** *Reportes y respaldo → descargar copia (.db)* y *restaurar* tras un reinicio.
* **Propuesta (no implementada):** usar una base SQL gratuita externa; exigiría cambiar `database/db.py`. Debe evaluarse según los límites vigentes del proveedor.
* **Totalmente persistente:** ejecución local (`streamlit run app.py`) en el computador del consultorio.
