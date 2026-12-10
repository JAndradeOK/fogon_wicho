"""Sistema de Gestión de Pedidos – Restaurante El Fogón Wicho
Proyecto de Campo BD2 – Grupo CR – Universidad de Pamplona
Ejecutar:  python app.py   y abrir http://127.0.0.1:5000
"""
from datetime import datetime
from flask import Flask, redirect, url_for, session
import config
from controladores.bp01_login import bp_login
from controladores.bp02_mesas import bp_mesas
from controladores.bp03_productos import bp_productos
from controladores.bp04_pedidos import bp_pedidos
from controladores.bp05_cocina import bp_cocina
from controladores.bp06_pagos import bp_pagos
from controladores.bp07_cierre import bp_cierre
from controladores.bp08_empleados import bp_empleados
from controladores.seguridad import inicio_por_rol

mi_app = Flask(__name__)
mi_app.secret_key = config.SECRET_KEY

mi_app.register_blueprint(bp_login, url_prefix="/login")
mi_app.register_blueprint(bp_mesas, url_prefix="/mesas")
mi_app.register_blueprint(bp_productos, url_prefix="/productos")
mi_app.register_blueprint(bp_pedidos, url_prefix="/pedidos")
mi_app.register_blueprint(bp_cocina, url_prefix="/cocina")
mi_app.register_blueprint(bp_pagos, url_prefix="/pagos")
mi_app.register_blueprint(bp_cierre, url_prefix="/cierre")
mi_app.register_blueprint(bp_empleados, url_prefix="/empleados")


@mi_app.template_filter("pesos")
def pesos(valor):
    try:
        v = float(valor or 0)
        return ("−$" if v < 0 else "$") + f"{abs(v):,.0f}".replace(",", ".")
    except (TypeError, ValueError):
        return valor


@mi_app.template_filter("hora")
def hora(valor):
    return valor.strftime("%I:%M %p").lower().replace("am", "a. m.").replace("pm", "p. m.") if valor else ""


@mi_app.template_filter("num")
def num(valor):
    return "#" + str(valor).zfill(4)


@mi_app.context_processor
def globales():
    return {"ahora": datetime.now(), "usuario": session.get("xnombre"), "rol": session.get("xrol"),
            "nivel": session.get("xnivel"), "jornada_sesion": session.get("xjornada_nombre")}


@mi_app.route("/")
@mi_app.route("/inicio")
def inicio():
    if not session.get("xlogin"):
        return redirect(url_for("login.entrar"))
    return redirect(inicio_por_rol())


if __name__ == "__main__":
        mi_app.run(host="127.0.0.1", port=8000, debug=True)
