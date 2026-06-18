import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    """Configuración de la aplicación.

    Todos los valores sensibles se leen desde variables de entorno.
    Nunca se escriben contraseñas ni claves directamente en el código.
    """

    # Clave secreta para firmar sesiones/cookies. Cambiar en producción
    # definiendo la variable de entorno SECRET_KEY.
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-clave-temporal-cambiar-en-produccion")

    # Base de datos: por defecto usa SQLite (archivo local, sin servidor).
    # Si en el futuro se quiere migrar a MySQL/PostgreSQL en la nube, basta
    # con definir la variable de entorno DATABASE_URL, por ejemplo:
    #   mysql+pymysql://usuario:password@host/nombre_bd
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{BASE_DIR / 'instance' / 'tienda.db'}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Carpeta donde se guardan las imágenes de productos subidas desde el panel.
    UPLOAD_FOLDER = str(BASE_DIR / "static" / "uploads" / "productos")
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB máximo por imagen

    # Nombre del negocio, usado en plantillas.
    NOMBRE_NEGOCIO = os.environ.get("NOMBRE_NEGOCIO", "Tienda de Regalos")
