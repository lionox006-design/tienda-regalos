import os

from flask import Flask, render_template

from config import Config
from extensions import db, login_manager


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Carpeta "instance" para el archivo SQLite (si no usas DATABASE_URL externo).
    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)

    from models import Usuario

    @login_manager.user_loader
    def load_user(user_id):
        return Usuario.query.get(int(user_id))

    from routes import auth, dashboard, clientes, productos, apartados, usuarios

    app.register_blueprint(auth.bp)
    app.register_blueprint(dashboard.bp)
    app.register_blueprint(clientes.bp)
    app.register_blueprint(productos.bp)
    app.register_blueprint(apartados.bp)
    app.register_blueprint(usuarios.bp)

    @app.context_processor
    def inject_globals():
        return {"nombre_negocio": app.config["NOMBRE_NEGOCIO"]}

    @app.errorhandler(403)
    def prohibido(e):
        return render_template("errores/403.html"), 403

    @app.errorhandler(404)
    def no_encontrado(e):
        return render_template("errores/404.html"), 404

    register_cli(app)

    return app


def register_cli(app):
    @app.cli.command("init-db")
    def init_db():
        """Crea las tablas y un usuario admin inicial si no existe ninguno."""
        from models import Usuario

        db.create_all()

        if Usuario.query.count() == 0:
            admin_user = os.environ.get("ADMIN_USERNAME", "admin")
            admin_pass = os.environ.get("ADMIN_PASSWORD", "admin123")

            admin = Usuario(nombre="Administrador", username=admin_user, rol="admin")
            admin.set_password(admin_pass)
            db.session.add(admin)
            db.session.commit()
            print(f"Base de datos creada. Usuario admin: '{admin_user}' / contraseña: '{admin_pass}'")
            print("IMPORTANTE: cambia esta contraseña desde el panel apenas inicies sesión.")
        else:
            print("Base de datos creada/verificada. Ya existen usuarios, no se creó admin nuevo.")


# Punto de entrada para Gunicorn: `gunicorn app:app`
app = create_app()

if __name__ == "__main__":
    # Solo para desarrollo local. En producción (Azure) corre con Gunicorn,
    # que ignora este bloque y usa el objeto `app` de arriba.
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
