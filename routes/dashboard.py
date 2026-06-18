from datetime import date, timedelta

from flask import Blueprint, render_template
from flask_login import login_required

from extensions import db
from models import Cliente, Producto, Apartado

bp = Blueprint("dashboard", __name__)


@bp.route("/")
@login_required
def index():
    total_clientes = Cliente.query.count()
    total_productos = Producto.query.filter_by(activo=True).count()

    apartados_activos = Apartado.query.filter_by(estado="activo").all()
    saldo_pendiente_total = sum((a.saldo for a in apartados_activos), start=0)

    limite_proximo = date.today() + timedelta(days=5)
    apartados_por_vencer = [
        a for a in apartados_activos
        if a.fecha_limite and a.fecha_limite <= limite_proximo
    ]

    productos_bajo_stock = Producto.query.filter(Producto.activo == True, Producto.stock <= 3).all()  # noqa: E712

    return render_template(
        "dashboard.html",
        total_clientes=total_clientes,
        total_productos=total_productos,
        total_apartados_activos=len(apartados_activos),
        saldo_pendiente_total=saldo_pendiente_total,
        apartados_por_vencer=apartados_por_vencer,
        productos_bajo_stock=productos_bajo_stock,
    )
