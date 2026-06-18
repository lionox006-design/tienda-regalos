import os
import uuid

from flask import current_app
from werkzeug.utils import secure_filename


def extension_permitida(filename):
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in current_app.config["ALLOWED_EXTENSIONS"]


def guardar_imagen_producto(file_storage):
    """Guarda la imagen subida con un nombre único y la regresa.

    Regresa None si no se proporcionó archivo.
    Lanza ValueError si la extensión no está permitida.
    """
    if not file_storage or file_storage.filename == "":
        return None

    if not extension_permitida(file_storage.filename):
        raise ValueError("Formato de imagen no permitido. Usa png, jpg, jpeg, webp o gif.")

    filename = secure_filename(file_storage.filename)
    ext = filename.rsplit(".", 1)[1].lower()
    nombre_unico = f"{uuid.uuid4().hex}.{ext}"

    carpeta = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(carpeta, exist_ok=True)
    ruta_completa = os.path.join(carpeta, nombre_unico)
    file_storage.save(ruta_completa)

    return nombre_unico


def eliminar_imagen_producto(nombre_archivo):
    if not nombre_archivo:
        return
    ruta = os.path.join(current_app.config["UPLOAD_FOLDER"], nombre_archivo)
    if os.path.exists(ruta):
        try:
            os.remove(ruta)
        except OSError:
            pass
