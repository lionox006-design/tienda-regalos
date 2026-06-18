from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required

from extensions import db
from models import Cliente

bp = Blueprint("clientes", __name__, url_prefix="/clientes")


@bp.route("/")
@login_required
def listar():
    q = request.args.get("q", "").strip()
    query = Cliente.query
    if q:
        query = query.filter(
            db.or_(Cliente.nombre.ilike(f"%{q}%"), Cliente.telefono.ilike(f"%{q}%"))
        )
    clientes = query.order_by(Cliente.nombre).all()
    return render_template("clientes/list.html", clientes=clientes, q=q)


@bp.route("/nuevo", methods=["GET", "POST"])
@login_required
def nuevo():
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        telefono = request.form.get("telefono", "").strip()

        if not nombre or not telefono:
            flash("Nombre y teléfono son obligatorios.", "danger")
            return render_template("clientes/form.html", cliente=None, form=request.form)

        cliente = Cliente(
            nombre=nombre,
            telefono=telefono,
            email=request.form.get("email", "").strip() or None,
            direccion=request.form.get("direccion", "").strip() or None,
            notas=request.form.get("notas", "").strip() or None,
        )
        db.session.add(cliente)
        db.session.commit()
        flash(f"Cliente '{cliente.nombre}' registrado.", "success")
        return redirect(url_for("clientes.listar"))

    return render_template("clientes/form.html", cliente=None, form=None)


@bp.route("/<int:cliente_id>")
@login_required
def detalle(cliente_id):
    cliente = Cliente.query.get_or_404(cliente_id)
    apartados = cliente.apartados.order_by(db.desc("fecha_apartado")).all()
    return render_template("clientes/detalle.html", cliente=cliente, apartados=apartados)


@bp.route("/<int:cliente_id>/editar", methods=["GET", "POST"])
@login_required
def editar(cliente_id):
    cliente = Cliente.query.get_or_404(cliente_id)

    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        telefono = request.form.get("telefono", "").strip()

        if not nombre or not telefono:
            flash("Nombre y teléfono son obligatorios.", "danger")
            return render_template("clientes/form.html", cliente=cliente, form=request.form)

        cliente.nombre = nombre
        cliente.telefono = telefono
        cliente.email = request.form.get("email", "").strip() or None
        cliente.direccion = request.form.get("direccion", "").strip() or None
        cliente.notas = request.form.get("notas", "").strip() or None

        db.session.commit()
        flash("Cliente actualizado.", "success")
        return redirect(url_for("clientes.detalle", cliente_id=cliente.id))

    return render_template("clientes/form.html", cliente=cliente, form=None)


@bp.route("/<int:cliente_id>/eliminar", methods=["POST"])
@login_required
def eliminar(cliente_id):
    cliente = Cliente.query.get_or_404(cliente_id)

    if cliente.apartados.count() > 0:
        flash("No se puede eliminar: el cliente tiene apartados registrados.", "danger")
        return redirect(url_for("clientes.detalle", cliente_id=cliente.id))

    db.session.delete(cliente)
    db.session.commit()
    flash("Cliente eliminado.", "info")
    return redirect(url_for("clientes.listar"))
