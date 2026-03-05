from flask import Flask, request, jsonify, render_template
from flask_jwt_extended import JWTManager
from flask_jwt_extended import create_access_token
from flask_jwt_extended import jwt_required
from flask_jwt_extended import get_jwt_identity
from werkzeug.security import generate_password_hash, check_password_hash
from config import Config
from models import db, Usuario, Transaccion, RolEnum
from services import procesar_transaccion
from sqlalchemy import func
import random
import uuid
import hashlib
from datetime import datetime, timezone

app = Flask(__name__)
app.config["JWT_SECRET_KEY"] = "super-secret-key"
jwt = JWTManager(app)
app.config.from_object(Config)

db.init_app(app)

with app.app_context():
    db.create_all()

def generar_numero_cuenta():
    while True:
        numero = str(random.randint(1000000000, 9999999999))
        existe = Usuario.query.filter_by(numero_cuenta=numero).first()
        if not existe:
            return numero


@app.route("/perfil", methods=["GET"])
@jwt_required()
def perfil():

    usuario_id = get_jwt_identity()
    usuario = db.session.get(Usuario, usuario_id)

    return jsonify({
        "nombre": usuario.nombre,
        "saldo": usuario.saldo,
        "numero_cuenta": usuario.numero_cuenta,
        "transacciones": [
            {
                "tipo": t.tipo,
                "monto": t.monto,
                "comision": t.comision,
                "fecha": t.fecha
            }
            for t in usuario.transacciones
        ]
    })

@app.route("/login_page")
def login_page():
    return render_template("login.html")

@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")

@app.route("/")
def home():
    return render_template("login.html")

@app.route("/registro_page")
def registro_page():
    return render_template("registro.html")

@app.route("/registro", methods=["POST"])
def registro():

    data = request.json

    if not data.get("nombre") or not data.get("password") or not data.get("email"):
        return {"error": "Datos incompletos"}, 400

    if len(data["password"]) < 6:
        return {"error": "La contraseña debe tener mínimo 6 caracteres"}, 400

    usuario_existente = Usuario.query.filter_by(email=data["email"]).first()
    if usuario_existente:
        return {"error": "El correo ya está registrado"}, 400

    password_hash = generate_password_hash(data["password"])

    nuevo_usuario = Usuario(
        nombre=data["nombre"],
        email=data["email"],
        saldo=0.0,
        password=password_hash,
        numero_cuenta=generar_numero_cuenta()
    )

    db.session.add(nuevo_usuario)
    db.session.commit()

    return {
        "mensaje": "Usuario registrado correctamente",
        "numero_cuenta": nuevo_usuario.numero_cuenta
    }, 201


@app.route("/login", methods=["POST"])
def login():
    data = request.json

    usuario = Usuario.query.filter_by(nombre=data["nombre"]).first()

    # 🔴 Usuario no existe
    if not usuario:
        return {"error": "Credenciales inválidas"}, 401

    # 🔒 Cuenta bloqueada
    if not usuario.activo:
        return {"error": "Cuenta bloqueada"}, 403

    # 🔑 Password incorrecto
    if not check_password_hash(usuario.password, data["password"]):
        usuario.intentos_fallidos += 1

        if usuario.intentos_fallidos >= 5:
            usuario.activo = False

        db.session.commit()
        return {"error": "Credenciales inválidas"}, 401

    # ✅ Login exitoso → reset intentos
    usuario.intentos_fallidos = 0
    db.session.commit()

    access_token = create_access_token(identity=str(usuario.id))

    return {"access_token": access_token}

@app.route("/crear_usuario", methods=["POST"])
def crear_usuario():
    nombre = request.form["nombre"]
    saldo = float(request.form["saldo"])

    usuario = Usuario(nombre=nombre, saldo=saldo)
    db.session.add(usuario)
    db.session.commit()

    return "Usuario creado correctamente"

@app.route("/transaccion", methods=["POST"])
@jwt_required()
def transaccion():
    try:
        usuario_id_token = get_jwt_identity()
        data = request.json
        monto = float(data["monto"])
        tipo = data["tipo"]

        t = procesar_transaccion(usuario_id_token, monto, tipo)

        return jsonify({"msg": "Transacción exitosa"}), 200

    except ValueError as e:
        return jsonify({"error": str(e)}), 400

@app.route("/usuarios")
def listar_usuarios():
    usuarios = Usuario.query.all()
    return jsonify([{
        "id": u.id,
        "nombre": u.nombre,
        "saldo": u.saldo
    } for u in usuarios])

@app.route("/admin/usuarios")
@jwt_required()
def admin_usuarios():
    user_id = int(get_jwt_identity())
    usuario = Usuario.query.get(user_id)

    if usuario.rol != RolEnum.ADMIN:
        return {"error": "No autorizado"}, 403

    usuarios = Usuario.query.all()

    return jsonify([{
        "id": u.id,
        "nombre": u.nombre,
        "saldo": u.saldo,
        "rol": u.rol.value
    } for u in usuarios])


@app.route("/transferir", methods=["POST"])
@jwt_required()
def transferir():

    try:
        usuario_id = get_jwt_identity()
        data = request.get_json()

        numero_cuenta_destino = data.get("numero_cuenta_destino")
        monto = float(data.get("monto", 0))

        # 🔎 Validaciones básicas
        if not numero_cuenta_destino or monto <= 0:
            return jsonify({"error": "Datos inválidos"}), 400

        origen = db.session.get(Usuario, usuario_id)
        destino = Usuario.query.filter_by(
            numero_cuenta=numero_cuenta_destino
        ).first()

        if not destino:
            return jsonify({"error": "Cuenta destino no existe"}), 404

        if origen.numero_cuenta == destino.numero_cuenta:
            return jsonify({"error": "No puedes transferirte a ti mismo"}), 400

        if origen.saldo < monto:
            return jsonify({"error": "Saldo insuficiente"}), 400

        # 🔐 Generar referencia única
        referencia = str(uuid.uuid4())

        fecha_actual = datetime.utcnow()

        # 🔒 Generar hashes
        hash_origen = hashlib.sha256(
            f"{origen.id}{monto}transferencia_salida{fecha_actual}{referencia}".encode()
        ).hexdigest()

        hash_destino = hashlib.sha256(
            f"{destino.id}{monto}transferencia_entrada{fecha_actual}{referencia}".encode()
        ).hexdigest()

        # 💰 Actualizar saldos
        origen.saldo -= monto
        destino.saldo += monto

        # 📝 Crear transacciones
        tx_origen = Transaccion(
            usuario_id=origen.id,
            monto=monto,
            tipo="transferencia_salida",
            estado="COMPLETADA",
            comision=0,
            fecha=fecha_actual,
            referencia=referencia,
            hash_integridad=hash_origen
        )

        tx_destino = Transaccion(
            usuario_id=destino.id,
            monto=monto,
            tipo="transferencia_entrada",
            estado="COMPLETADA",
            comision=0,
            fecha=fecha_actual,
            referencia=referencia,
            hash_integridad=hash_destino
        )

        db.session.add(tx_origen)
        db.session.add(tx_destino)

        db.session.commit()

        return jsonify({
            "mensaje": "Transferencia realizada con éxito",
            "referencia": referencia
        }), 200

    except Exception as e:
        db.session.rollback()
        print("ERROR TRANSFERIR:", e)
        raise e

@app.route("/estadisticas")
@jwt_required()
def estadisticas():
    total = db.session.query(func.sum(Transaccion.monto)).scalar() or 0
    total_tx = db.session.query(func.count(Transaccion.id)).scalar()

    return {
        "total_movido": total,
        "cantidad_transacciones": total_tx
    }

if __name__ == "__main__":
    app.run(debug=True, port=5001)
