from models import db, Usuario, Transaccion
from security import generar_hash, hashlib
from datetime import datetime, date
from sqlalchemy import text
from werkzeug.security import generate_password_hash
import uuid
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
import random

def generar_numero_cuenta():
    while True:
        numero = str(random.randint(1000000000, 9999999999))
        existe = Usuario.query.filter_by(numero_cuenta=numero).first()
        if not existe:
            return numero

def procesar_transaccion(usuario_id, monto, tipo):

    usuario = Usuario.query.get(usuario_id)

    if not usuario:
        raise ValueError("Usuario no encontrado")

    if monto <= 0:
        raise ValueError("Monto inválido")

    comision = 0

    if tipo == "retiro":
        if usuario.saldo < monto:
            raise ValueError("Saldo insuficiente")

        comision = monto * 0.02  # 2% comisión retiro
        usuario.saldo -= (monto + comision)

    elif tipo == "deposito":
        usuario.saldo += monto

    else:
        raise ValueError("Tipo inválido")

    nueva = Transaccion(
        usuario_id=usuario.id,
        monto=monto,
        tipo=tipo,
        estado="COMPLETADA",
        comision=comision,
        referencia=str(uuid.uuid4()),
        hash_integridad=hashlib.sha256(
            f"{usuario.id}{monto}{tipo}{datetime.utcnow()}".encode()
        ).hexdigest()
    )

    db.session.add(nueva)
    db.session.commit()

    return nueva
    
def validar_limite_diario(usuario_id, monto):
    hoy = date.today()

    total_hoy = db.session.query(db.func.sum(Transaccion.monto))\
        .filter(Transaccion.usuario_id == usuario_id)\
        .filter(db.func.date(Transaccion.fecha) == hoy)\
        .scalar() or 0

    if total_hoy + monto > 5000000:
        raise ValueError("Límite diario excedido")

def transferir(emisor_id, receptor_nombre, monto):

    if monto <= 0:
        raise ValueError("Monto inválido")

    try:
        db.session.execute(text("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE"))

        emisor = db.session.query(Usuario)\
            .filter_by(id=emisor_id)\
            .with_for_update()\
            .first()

        receptor = db.session.query(Usuario)\
            .filter_by(nombre=receptor_nombre)\
            .with_for_update()\
            .first()

        if not receptor:
            raise ValueError("Receptor no existe")

        if emisor.saldo < monto:
            raise ValueError("Saldo insuficiente")

        comision = monto * 0.01

        emisor.saldo -= (monto + comision)
        receptor.saldo += monto

        referencia = str(uuid.uuid4())

        fecha = datetime.utcnow()
        hash_tx = generar_hash(emisor_id, monto, fecha)

        tx = Transaccion(
            usuario_id=emisor_id,
            monto=monto,
            tipo="TRANSFERENCIA",
            comision=comision,
            fecha=fecha,
            referencia=referencia,
            hash_integridad=hash_tx
        )

        db.session.add(tx)
        db.session.commit()

        return referencia

    except Exception as e:
        db.session.rollback()
        raise e
    
def generar_comprobante(usuario, monto, referencia):
    path = f"comprobante_{referencia}.pdf"
    doc = SimpleDocTemplate(path)
    elements = []
    styles = getSampleStyleSheet()

    elements.append(Paragraph("COMPROBANTE DE TRANSACCIÓN", styles["Heading1"]))
    elements.append(Spacer(1, 0.3 * inch))
    elements.append(Paragraph(f"Usuario: {usuario.nombre}", styles["Normal"]))
    elements.append(Paragraph(f"Monto: ${monto}", styles["Normal"]))
    elements.append(Paragraph(f"Referencia: {referencia}", styles["Normal"]))

    doc.build(elements)
    return path

def crear_usuario(data):

    hash_password = generate_password_hash(data["password"])

    nuevo = Usuario(
        nombre=data["nombre"],
        email=data["email"],
        password=hash_password,
        saldo=0,
        numero_cuenta=generar_numero_cuenta()
    )

    db.session.add(nuevo)
    db.session.commit()

    return nuevo
