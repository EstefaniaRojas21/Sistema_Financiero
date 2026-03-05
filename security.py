import hashlib

def generar_hash(usuario_id, monto, fecha):
    data = f"{usuario_id}{monto}{fecha}"
    return hashlib.sha256(data.encode()).hexdigest()
