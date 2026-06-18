from datetime import datetime, date
from decimal import Decimal, InvalidOperation

from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user

from extensions import db
from models import Apartado, ApartadoDetalle, Producto, Cliente, Pago

bp = Blueprint("apartados", __name__, url_prefix="/apartados")


def _to_decimal(valor, default="0"):
    try:
        return Decimal(valor)
    except (InvalidOperation, TypeError):
        return Decimal(default)


@bp.route("/")
@login_required
def listar():
    estado = request.args.get("estado", "activo")
    query = Apartado.query
    if estado != "todos":
        query = query.filter_by(estado=estado)
    apartados = query.order_by(Apartado.fecha_apartado.desc()).all()
    return render_template("apartados/list.html", apartados=apartados, estado=estado)


@bp.route("/nuevo", methods=["GET", "POST"])
@login_required
def nuevo():
    productos = Producto.query.filter_by(activo=True).order_by(Producto.nombre).all()
    clientes = Cliente.query.order_by(Cliente.nombre).all()

    if request.method == "POST":
        errores = []

        cliente_id = request.form.get("cliente_id", type=int)
        cliente = Cliente.query.get(cliente_id) if cliente_id else None
        if not cliente:
            errores.append("Selecciona un cliente válido.")

        items = []
        total = Decimal("0")
        for producto in productos:
            cantidad = request.form.get(f"cantidad_{producto.id}", type=int) or 0
            if cantidad <= 0:
                continue
            if cantidad > producto.stock:
                errores.append(f"No hay suficiente stock de '{producto.nombre}' (disponible: {producto.stock}).")
                continue
            items.append((producto, cantidad))
            total += producto.precio * cantidad

        if not items:
            errores.append("Agrega al menos un producto con cantidad mayor a 0.")

        anticipo = _to_decimal(request.form.get("anticipo", "0"))
        if anticipo <= 0:
            errores.append("El anticipo debe ser mayor a 0.")
        elif anticipo > total:
            errores.append("El anticipo no puede ser mayor al total del apartado.")

        fecha_limite_str = request.form.get("fecha_limite", "").strip()
        fecha_limite = None
        if fecha_limite_str:
            try:
                fecha_limite = datetime.strptime(fecha_limite_str, "%Y-%m-%d").date()
            except ValueError:
                errores.append("Fecha límite inválida.")

        if errores:
            for e in errores:
                flash(e, "danger")
            return render_template(
                "apartados/form.html", productos=productos, clientes=clientes, form=request.form
            )

        apartado = Apartado(
            cliente_id=cliente.id,
            usuario_id=current_user.id,
            total=total,
            anticipo=anticipo,
            fecha_limite=fecha_limite,
            notas=request.form.get("notas", "").strip() or None,
            estado="completado" if anticipo >= total else "activo",
        )
        db.session.add(apartado)

        for producto, cantidad in items:
            db.session.add(
                ApartadoDetalle(
                    apartado=apartado,
                    producto_id=producto.id,
                    cantidad=cantidad,
                    precio_unitario=producto.precio,
                )
            )
            producto.stock -= cantidad

        db.session.commit()
        flash(f"Apartado #{apartado.id} creado para {cliente.nombre}.", "success")
        return redirect(url_for("apartados.detalle", apartado_id=apartado.id))

    preselect_cliente_id = request.args.get("cliente_id", type=int)
    return render_template(
        "apartados/form.html",
        productos=productos,
        clientes=clientes,
        form=None,
        preselect_cliente_id=preselect_cliente_id,
    )


@bp.route("/<int:apartado_id>")
@login_required
def detalle(apartado_id):
    apartado = Apartado.query.get_or_404(apartado_id)
    return render_template("apartados/detalle.html", apartado=apartado, today=date.today())


@bp.route("/<int:apartado_id>/pago", methods=["POST"])
@login_required
def agregar_pago(apartado_id):
    apartado = Apartado.query.get_or_404(apartado_id)

    if apartado.estado != "activo":
        flash("Este apartado ya no está activo.", "danger")
        return redirect(url_for("apartados.detalle", apartado_id=apartado.id))

    monto = _to_decimal(request.form.get("monto", "0"))
    if monto <= 0:
        flash("El monto del abono debe ser mayor a 0.", "danger")
        return redirect(url_for("apartados.detalle", apartado_id=apartado.id))

    if monto > apartado.saldo:
        flash(f"El abono no puede ser mayor al saldo pendiente (${apartado.saldo}).", "danger")
        return redirect(url_for("apartados.detalle", apartado_id=apartado.id))

    pago = Pago(
        apartado_id=apartado.id,
        usuario_id=current_user.id,
        monto=monto,
        metodo_pago=request.form.get("metodo_pago", "efectivo"),
        notas=request.form.get("notas", "").strip() or None,
    )
    db.session.add(pago)

    if apartado.saldo - monto <= 0:
        apartado.estado = "completado"

    db.session.commit()
    flash("Abono registrado.", "success")
    return redirect(url_for("apartados.detalle", apartado_id=apartado.id))


@bp.route("/<int:apartado_id>/cancelar", methods=["POST"])
@login_required
def cancelar(apartado_id):
    apartado = Apartado.query.get_or_404(apartado_id)

    if apartado.estado != "activo":
        flash("Solo se pueden cancelar apartados activos.", "danger")
        return redirect(url_for("apartados.detalle", apartado_id=apartado.id))

    # Restituir stock de cada producto incluido.
    for detalle in apartado.detalles:
        if detalle.producto:
            detalle.producto.stock += detalle.cantidad

    apartado.estado = "cancelado"
    db.session.commit()
    flash(f"Apartado #{apartado.id} cancelado. El stock fue restituido.", "info")
    return redirect(url_for("apartados.detalle", apartado_id=apartado.id))
