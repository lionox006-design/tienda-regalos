from datetime import datetime

from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from extensions import db


class Usuario(UserMixin, db.Model):
    """Cuenta del panel de administración. Roles: admin o vendedor."""

    __tablename__ = "usuarios"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    username = db.Column(db.String(60), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    rol = db.Column(db.String(20), nullable=False, default="vendedor")  # admin | vendedor
    activo = db.Column(db.Boolean, default=True, nullable=False)
    fecha_creacion = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def es_admin(self):
        return self.rol == "admin"

    def __repr__(self):
        return f"<Usuario {self.username} ({self.rol})>"


class Cliente(db.Model):
    __tablename__ = "clientes"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(150), nullable=False)
    telefono = db.Column(db.String(30), nullable=False)
    email = db.Column(db.String(150))
    direccion = db.Column(db.String(255))
    notas = db.Column(db.Text)
    fecha_registro = db.Column(db.DateTime, default=datetime.utcnow)

    apartados = db.relationship("Apartado", back_populates="cliente", lazy="dynamic")

    def __repr__(self):
        return f"<Cliente {self.nombre}>"


class Producto(db.Model):
    __tablename__ = "productos"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(150), nullable=False)
    descripcion = db.Column(db.Text)
    categoria = db.Column(db.String(80))
    precio = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    stock = db.Column(db.Integer, nullable=False, default=0)
    imagen = db.Column(db.String(255))  # nombre de archivo dentro de static/uploads/productos
    activo = db.Column(db.Boolean, default=True, nullable=False)
    fecha_creacion = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Producto {self.nombre}>"


class Apartado(db.Model):
    """Un apartado = una o más piezas reservadas por un cliente con un anticipo."""

    __tablename__ = "apartados"

    id = db.Column(db.Integer, primary_key=True)
    cliente_id = db.Column(db.Integer, db.ForeignKey("clientes.id"), nullable=False)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False)

    fecha_apartado = db.Column(db.DateTime, default=datetime.utcnow)
    fecha_limite = db.Column(db.Date, nullable=True)

    total = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    anticipo = db.Column(db.Numeric(10, 2), nullable=False, default=0)

    # activo: con saldo pendiente | completado: saldo en 0, ya se liquidó | cancelado: se canceló y se restituyó stock
    estado = db.Column(db.String(20), nullable=False, default="activo")
    notas = db.Column(db.Text)

    cliente = db.relationship("Cliente", back_populates="apartados")
    vendedor = db.relationship("Usuario")
    detalles = db.relationship("ApartadoDetalle", back_populates="apartado", cascade="all, delete-orphan")
    pagos = db.relationship("Pago", back_populates="apartado", cascade="all, delete-orphan", order_by="Pago.fecha")

    @property
    def total_pagado(self):
        return self.anticipo + sum((p.monto for p in self.pagos), start=0)

    @property
    def saldo(self):
        return self.total - self.total_pagado

    def __repr__(self):
        return f"<Apartado #{self.id} cliente={self.cliente_id} estado={self.estado}>"


class ApartadoDetalle(db.Model):
    """Cada producto incluido dentro de un apartado."""

    __tablename__ = "apartado_detalles"

    id = db.Column(db.Integer, primary_key=True)
    apartado_id = db.Column(db.Integer, db.ForeignKey("apartados.id"), nullable=False)
    producto_id = db.Column(db.Integer, db.ForeignKey("productos.id"), nullable=False)
    cantidad = db.Column(db.Integer, nullable=False, default=1)
    precio_unitario = db.Column(db.Numeric(10, 2), nullable=False)

    apartado = db.relationship("Apartado", back_populates="detalles")
    producto = db.relationship("Producto")

    @property
    def subtotal(self):
        return self.cantidad * self.precio_unitario


class Pago(db.Model):
    """Abonos adicionales hechos después del anticipo inicial."""

    __tablename__ = "pagos"

    id = db.Column(db.Integer, primary_key=True)
    apartado_id = db.Column(db.Integer, db.ForeignKey("apartados.id"), nullable=False)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False)
    monto = db.Column(db.Numeric(10, 2), nullable=False)
    metodo_pago = db.Column(db.String(40), default="efectivo")
    fecha = db.Column(db.DateTime, default=datetime.utcnow)
    notas = db.Column(db.String(255))

    apartado = db.relationship("Apartado", back_populates="pagos")
    usuario = db.relationship("Usuario")
