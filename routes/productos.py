from decimal import Decimal, InvalidOperation

from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required

from extensions import db
from models import Producto
from decorators import admin_required
from utils import guardar_imagen_producto, eliminar_imagen_producto

bp = Blueprint("productos", __name__, url_prefix="/productos")


def _parsear_decimal(valor, nombre_campo, errores):
    try:
        return Decimal(valor)
    except (InvalidOperation, TypeError):
        errores.append(f"{nombre_campo} no es un número válido.")
        return Decimal("0")


@bp.route("/")
@login_required
def listar():
    q = request.args.get("q", "").strip()
    query = Producto.query.filter_by(activo=True)
    if q:
        query = query.filter(Producto.nombre.ilike(f"%{q}%"))
    productos = query.order_by(Producto.nombre).all()
    return render_template("productos/list.html", productos=productos, q=q)


@bp.route("/nuevo", methods=["GET", "POST"])
@login_required
@admin_required
def nuevo():
    if request.method == "POST":
        errores = []
        nombre = request.form.get("nombre", "").strip()
        if not nombre:
            errores.append("El nombre es obligatorio.")

        precio = _parsear_decimal(request.form.get("precio", "0"), "El precio", errores)
        try:
            stock = int(request.form.get("stock", "0"))
        except ValueError:
            stock = 0
            errores.append("El stock debe ser un número entero.")

        imagen = None
        try:
            imagen = guardar_imagen_producto(request.files.get("imagen"))
        except ValueError as e:
            errores.append(str(e))

        if errores:
            for e in errores:
                flash(e, "danger")
            return render_template("productos/form.html", producto=None, form=request.form)

        producto = Producto(
            nombre=nombre,
            descripcion=request.form.get("descripcion", "").strip() or None,
            categoria=request.form.get("categoria", "").strip() or None,
            precio=precio,
            stock=stock,
            imagen=imagen,
        )
        db.session.add(producto)
        db.session.commit()
        flash(f"Producto '{producto.nombre}' agregado al catálogo.", "success")
        return redirect(url_for("productos.listar"))

    return render_template("productos/form.html", producto=None, form=None)


@bp.route("/<int:producto_id>/editar", methods=["GET", "POST"])
@login_required
@admin_required
def editar(producto_id):
    producto = Producto.query.get_or_404(producto_id)

    if request.method == "POST":
        errores = []
        nombre = request.form.get("nombre", "").strip()
        if not nombre:
            errores.append("El nombre es obligatorio.")

        precio = _parsear_decimal(request.form.get("precio", "0"), "El precio", errores)
        try:
            stock = int(request.form.get("stock", "0"))
        except ValueError:
            stock = 0
            errores.append("El stock debe ser un número entero.")

        nueva_imagen = None
        try:
            nueva_imagen = guardar_imagen_producto(request.files.get("imagen"))
        except ValueError as e:
            errores.append(str(e))

        if errores:
            for e in errores:
                flash(e, "danger")
            return render_template("productos/form.html", producto=producto, form=request.form)

        producto.nombre = nombre
        producto.descripcion = request.form.get("descripcion", "").strip() or None
        producto.categoria = request.form.get("categoria", "").strip() or None
        producto.precio = precio
        producto.stock = stock

        if nueva_imagen:
            eliminar_imagen_producto(producto.imagen)
            producto.imagen = nueva_imagen

        db.session.commit()
        flash("Producto actualizado.", "success")
        return redirect(url_for("productos.listar"))

    return render_template("productos/form.html", producto=producto, form=None)


@bp.route("/<int:producto_id>/eliminar", methods=["POST"])
@login_required
@admin_required
def eliminar(producto_id):
    producto = Producto.query.get_or_404(producto_id)
    # Baja lógica: se conserva el historial de apartados que lo referencian.
    producto.activo = False
    db.session.commit()
    flash("Producto retirado del catálogo.", "info")
    return redirect(url_for("productos.listar"))
