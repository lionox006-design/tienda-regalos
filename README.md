# 🎁 Sistema de Apartados — Tienda de Regalos

Aplicación web en Flask para una tienda de regalos: registro de clientes, catálogo de
productos con imágenes, apartados con anticipo (layaway) y panel de administración
con roles (**admin** / **vendedor**).

## Funcionalidades

- **Clientes**: alta, edición, búsqueda e historial de apartados por cliente.
- **Catálogo**: productos con precio, stock e imagen (solo *admin* puede crear/editar/retirar).
- **Apartados**: se eligen productos + cantidades, el sistema calcula el total,
  se registra un anticipo y se descuenta el stock automáticamente. Permite registrar
  abonos posteriores y cancelar (restituye el stock).
- **Usuarios del panel**: el *admin* crea cuentas para vendedores y puede activarlas,
  desactivarlas o cambiarles el rol.
- Base de datos **SQLite** (archivo local, sin servidor que configurar).

## Estructura del proyecto

```
/proyecto
├── app.py                 # Punto de entrada (factory de Flask, también lo usa Gunicorn)
├── config.py               # Configuración leída desde variables de entorno
├── extensions.py            # Instancias compartidas (db, login_manager)
├── models.py                # Modelos de base de datos
├── decorators.py            # Decorador @admin_required
├── utils.py                  # Subida/validación de imágenes de productos
├── routes/                   # Un blueprint por módulo (auth, clientes, productos, apartados, usuarios, dashboard)
├── templates/                 # HTML (Jinja2)
├── static/css/style.css        # Estilos
├── static/uploads/productos/    # Imágenes subidas (no se versiona el contenido)
├── requirements.txt
├── .gitignore
└── .env.example
```

## 1. Instalación local

Requiere Python 3.10 o superior (probado con 3.12).

```bash
cd proyecto
python -m venv venv
source venv/bin/activate        # En Windows: venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env            # Edita .env con tus propios valores
```

## 2. Crear la base de datos y el usuario administrador

```bash
flask --app app init-db
```

Esto crea el archivo `instance/tienda.db` y, si no existe ningún usuario, crea un admin
con el usuario/contraseña definidos en `.env` (`ADMIN_USERNAME` / `ADMIN_PASSWORD`,
por defecto `admin` / `admin123`). **Cambia esa contraseña desde el panel en cuanto
inicies sesión** (Usuarios → editar tu cuenta).

## 3. Correr en desarrollo

```bash
flask --app app run --debug
```

Abre `http://localhost:5000`.

## 4. Correr como en producción (Gunicorn)

```bash
gunicorn app:app
```

Gunicorn maneja el puerto y los workers; el código nunca llama a `app.run()` en producción
(ese bloque solo se ejecuta si corres `python app.py` directamente, y respeta la variable
de entorno `PORT`).

## 5. Despliegue en Azure App Service

1. Sube el proyecto a un repositorio de GitHub (revisa que `.gitignore` excluya `.env`,
   `instance/` y las imágenes subidas).
2. En Azure App Service, configura:
   - **Startup command**: `gunicorn app:app`
   - **Variables de entorno** (Configuration → Application settings): `SECRET_KEY`,
     `ADMIN_USERNAME`, `ADMIN_PASSWORD`, `NOMBRE_NEGOCIO` (y `DATABASE_URL` solo si
     decides migrar a una base de datos en la nube, ver siguiente sección).
3. Tras el primer despliegue, corre `flask --app app init-db` una vez desde la consola
   SSH de Azure (Advanced Tools → SSH) para crear las tablas y el admin inicial.

### ⚠️ Nota importante sobre SQLite en Azure

SQLite guarda todo en un archivo (`instance/tienda.db`). En App Service ese archivo vive
en el sistema de archivos de la instancia; en el plan gratuito/básico puede perderse si
la app se reinicia o escala a otra instancia, porque no es almacenamiento persistente
garantizado. Para un proyecto escolar o una sola tienda con tráfico bajo normalmente
funciona bien, pero si más adelante necesitas alta disponibilidad real, lo más sencillo es
migrar a una base de datos administrada (Azure Database for MySQL/PostgreSQL): solo
hay que instalar el driver (`pymysql` o `psycopg2-binary`) y definir `DATABASE_URL`
como variable de entorno; el código no necesita cambios porque ya lee la conexión desde
ahí (ver `config.py`).

## Buenas prácticas ya aplicadas

- Ninguna contraseña ni ruta local está escrita en el código; todo sale de variables
  de entorno (`os.environ.get(...)` en `config.py`).
- `templates/` y `static/` separados, sin rutas tipo `C:\Usuarios\...`.
- `requirements.txt` incluye `gunicorn`.
- `.gitignore` excluye `__pycache__/`, `*.pyc`, `venv/`, `.env` y la base de datos local.
- El servidor de desarrollo de Flask (`debug=True`) solo se usa si corres el archivo
  directamente; Gunicorn es quien sirve la app en producción.
