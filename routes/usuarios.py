from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user

from extensions import db
from models import Usuario
from decorators import admin_required

bp = Blueprint("usuarios", __name__, url_prefix="/usuarios")


@bp.route("/")
@login_required
@admin_required
def listar():
    usuarios = Usuario.query.order_by(Usuario.nombre).all()
    return render_template("usuarios/list.html", usuarios=usuarios)


@bp.route("/nuevo", methods=["GET", "POST"])
@login_required
@admin_required
def nuevo():
    if request.method == "POST":
        errores = []
        nombre = request.form.get("nombre", "").strip()
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        rol = request.form.get("rol", "vendedor")

        if not nombre or not username or not password:
            errores.append("Nombre, usuario y contraseña son obligatorios.")
        if rol not in ("admin", "vendedor"):
            errores.append("Rol inválido.")
        if len(password) < 6:
            errores.append("La contraseña debe tener al menos 6 caracteres.")
        if Usuario.query.filter_by(username=username).first():
            errores.append("Ese nombre de usuario ya existe.")

        if errores:
            for e in errores:
                flash(e, "danger")
            return render_template("usuarios/form.html", usuario=None, form=request.form)

        usuario = Usuario(nombre=nombre, username=username, rol=rol)
        usuario.set_password(password)
        db.session.add(usuario)
        db.session.commit()
        flash(f"Usuario '{usuario.username}' creado.", "success")
        return redirect(url_for("usuarios.listar"))

    return render_template("usuarios/form.html", usuario=None, form=None)


@bp.route("/<int:usuario_id>/editar", methods=["GET", "POST"])
@login_required
@admin_required
def editar(usuario_id):
    usuario = Usuario.query.get_or_404(usuario_id)

    if request.method == "POST":
        errores = []
        nombre = request.form.get("nombre", "").strip()
        rol = request.form.get("rol", usuario.rol)
        nueva_password = request.form.get("password", "").strip()
        activo = request.form.get("activo") == "on"

        if not nombre:
            errores.append("El nombre es obligatorio.")
        if rol not in ("admin", "vendedor"):
            errores.append("Rol inválido.")
        if usuario.id == current_user.id and not activo:
            errores.append("No puedes desactivar tu propia cuenta.")
        if usuario.id == current_user.id and rol != "admin":
            errores.append("No puedes quitarte el rol de admin a ti mismo.")

        if errores:
            for e in errores:
                flash(e, "danger")
            return render_template("usuarios/form.html", usuario=usuario, form=request.form)

        usuario.nombre = nombre
        usuario.rol = rol
        usuario.activo = activo
        if nueva_password:
            if len(nueva_password) < 6:
                flash("La nueva contraseña debe tener al menos 6 caracteres.", "danger")
                return render_template("usuarios/form.html", usuario=usuario, form=request.form)
            usuario.set_password(nueva_password)

        db.session.commit()
        flash("Usuario actualizado.", "success")
        return redirect(url_for("usuarios.listar"))

    return render_template("usuarios/form.html", usuario=usuario, form=None)


@bp.route("/<int:usuario_id>/eliminar", methods=["POST"])
@login_required
@admin_required
def eliminar(usuario_id):
    usuario = Usuario.query.get_or_404(usuario_id)

    if usuario.id == current_user.id:
        flash("No puedes eliminar tu propia cuenta.", "danger")
        return redirect(url_for("usuarios.listar"))

    db.session.delete(usuario)
    db.session.commit()
    flash("Usuario eliminado.", "info")
    return redirect(url_for("usuarios.listar"))
