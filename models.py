from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from sqlalchemy.dialects.postgresql import ENUM
import enum

db = SQLAlchemy()

class RolEnum(enum.Enum):
    ADMIN = "ADMIN"
    CLIENTE = "CLIENTE"

class Usuario(db.Model):
    __tablename__ = "usuarios"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False, unique=True)
    email = db.Column(db.String(150), nullable=False, unique=True)
    telefono = db.Column(db.String(20))
    saldo = db.Column(db.Float, default=0.0)
    password = db.Column(db.String(200), nullable=False)
    rol = db.Column(ENUM(RolEnum), default=RolEnum.CLIENTE)
    activo = db.Column(db.Boolean, default=True)
    intentos_fallidos = db.Column(db.Integer, default=0)
    fecha_creacion = db.Column(db.DateTime, default=datetime.utcnow)
    numero_cuenta = db.Column(db.String(12), unique=True, nullable=False)

    transacciones = db.relationship(
        "Transaccion",
        backref="usuario",
        lazy=True,
        cascade="all, delete-orphan"
    )


class Transaccion(db.Model):
    __tablename__ = "transacciones"

    id = db.Column(db.Integer, primary_key=True)

    usuario_id = db.Column(
        db.Integer,
        db.ForeignKey("usuarios.id"),
        nullable=False,
        index=True
    )

    monto = db.Column(db.Float, nullable=False)
    tipo = db.Column(db.String(50), nullable=False)
    estado = db.Column(db.String(50), default="COMPLETADA")
    comision = db.Column(db.Float, nullable=False)
    fecha = db.Column(db.DateTime, default=datetime.utcnow)
    referencia = db.Column(db.String(100))
    hash_integridad = db.Column(db.String(256), nullable=False)