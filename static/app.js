const API = "http://127.0.0.1:5001";

document.addEventListener("DOMContentLoaded", () => {
    const token = localStorage.getItem("token");

    if (window.location.pathname === "/dashboard") {
        if (!token) {
            window.location.href = "/";
        } else {
            cargarPerfil();
        }
    }
});


// 🔐 LOGIN
async function login() {

    const nombre = document.getElementById("nombre").value.trim();
    const password = document.getElementById("password").value.trim();

    if (!nombre || !password) {
        document.getElementById("mensaje").innerText = "Completa todos los campos";
        return;
    }

    try {

        const res = await fetch(API + "/login", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ nombre, password })
        });

        const data = await res.json();

        if (res.ok) {
            localStorage.setItem("token", data.access_token);
            window.location.href = "/dashboard";
        } else {
            document.getElementById("mensaje").innerText = data.error || "Error al iniciar sesión";
        }

    } catch (error) {
        document.getElementById("mensaje").innerText = "Error de conexión";
    }
}


// 💳 CARGAR PERFIL
async function cargarPerfil() {

    const token = localStorage.getItem("token");

    try {

        const res = await fetch(API + "/perfil", {
            headers: {
                "Authorization": "Bearer " + token
            }
        });

        if (!res.ok) {
            localStorage.removeItem("token");
            window.location.href = "/";
            return;
        }

        const data = await res.json();

        document.getElementById("nombreUsuario").innerText = "Hola, " + data.nombre;
        document.getElementById("saldo").innerText = "$" + Number(data.saldo).toLocaleString();
        document.getElementById("numeroCuenta").innerText =
    "Cuenta: " + data.numero_cuenta;

        const lista = document.getElementById("listaTransacciones");
        lista.innerHTML = "";

        data.transacciones.forEach(t => {

            const color = t.tipo.includes("salida") || t.tipo === "retiro"
                ? "red"
                : "green";

            lista.innerHTML += `
                <li style="color:${color}">
                    ${t.tipo.toUpperCase()} - $${Number(t.monto).toLocaleString()}
                    <br>
                    Comisión: $${Number(t.comision).toLocaleString()}
                    <br>
                    ${t.fecha}
                </li>
            `;
        });

    } catch (error) {
        alert("Error cargando perfil");
    }
}


// 💸 DEPÓSITO / RETIRO
async function hacerTransaccion() {

    const token = localStorage.getItem("token");
    const monto = document.getElementById("monto").value;
    const tipo = document.getElementById("tipo").value;

    if (!monto || Number(monto) <= 0) {
        alert("Monto inválido");
        return;
    }

    try {

        const res = await fetch(API + "/transaccion", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": "Bearer " + token
            },
            body: JSON.stringify({ monto: Number(monto), tipo })
        });

        const data = await res.json();

        if (res.ok) {
            cargarPerfil();
        } else {
            alert(data.error || "Error en la transacción");
        }

    } catch (error) {
        alert("Error de conexión");
    }
}


// 💸 TRANSFERENCIA
async function transferir() {

    const token = localStorage.getItem("token");

    const receptor = document.getElementById("receptor").value.trim();
    const monto = document.getElementById("montoTransferencia").value;

    if (!receptor || !monto) {
        alert("Completa todos los campos");
        return;
    }

    if (Number(monto) <= 0) {
        alert("Monto inválido");
        return;
    }

    try {

        const res = await fetch(API + "/transferir", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": "Bearer " + token
            },
            body: JSON.stringify({
                numero_cuenta_destino: receptor,
                monto: Number(monto)
            })
        });

        const data = await res.json();

        if (res.ok) {
            alert("Transferencia exitosa");
            cargarPerfil();
        } else {
            alert(data.error || "Error en la transferencia");
        }

    } catch (error) {
        alert("Error de conexión con el servidor");
    }
}


// 📊 ESTADÍSTICAS
async function cargarEstadisticas(){

    const token = localStorage.getItem("token");

    try {

        const res = await fetch(API + "/estadisticas", {
            headers: {
                "Authorization": "Bearer " + token
            }
        });

        const data = await res.json();

        document.getElementById("totalMovido").innerText =
            "$" + Number(data.total_movido).toLocaleString();

        document.getElementById("totalTx").innerText =
            data.cantidad_transacciones;

    } catch (error) {
        alert("Error cargando estadísticas");
    }
}


// 🚪 LOGOUT
function logout() {
    localStorage.removeItem("token");
    window.location.href = "/";
}


// 📝 REGISTRO
async function registrar() {

    const nombre = document.getElementById("reg_nombre").value.trim();
    const email = document.getElementById("reg_email").value.trim();
    const password = document.getElementById("reg_password").value.trim();

    if (!nombre || !email || !password) {
        document.getElementById("mensajeRegistro").innerText = "Completa todos los campos";
        return;
    }

    try {

        const res = await fetch(API + "/registro", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({nombre, email, password})
        });

        const data = await res.json();

        if(res.ok){
            alert("Cuenta creada correctamente. Tu número de cuenta es: " + data.numero_cuenta);
            window.location.href = "/";
        } else {
            document.getElementById("mensajeRegistro").innerText =
                data.error || "Error en registro";
        }

    } catch (error) {
        document.getElementById("mensajeRegistro").innerText =
            "Error de conexión";
    }
}