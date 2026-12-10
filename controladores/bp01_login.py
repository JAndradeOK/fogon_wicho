from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from modelos.modelo01_login import validar_usuario, get_jornadas, jornada_actual
from controladores.seguridad import inicio_por_rol

bp_login = Blueprint("login", __name__)


@bp_login.route("/entrar", methods=["GET", "POST"])
def entrar():
    jornadas = get_jornadas()
    if request.method == "POST":
        emp = validar_usuario(request.form["usuario"].strip().lower(), request.form["clave"])
        if not emp:
            flash("Usuario o contraseña incorrectos. Verifique e intente de nuevo.", "danger")
            return render_template("m02_login/login.html", jornadas=jornadas, sel=int(request.form.get("jornada", 1)))
        session.clear()
        session.update(xlogin=True, xid=emp["id_empleado"], xnombre=emp["nombres"], xrol=emp["rol"], xnivel=emp["id_rol"])
        j = int(request.form["jornada"])
        session["xjornada"] = j
        session["xjornada_nombre"] = next(x["nombre"] for x in jornadas if x["id_jornada"] == j)
        return redirect(inicio_por_rol())
    return render_template("m02_login/login.html", jornadas=jornadas, sel=jornada_actual())


@bp_login.route("/jornada/<int:id_jornada>")
def cambiar_jornada(id_jornada):
    j = next((x for x in get_jornadas() if x["id_jornada"] == id_jornada), None)
    if j and session.get("xlogin"):
        session["xjornada"], session["xjornada_nombre"] = j["id_jornada"], j["nombre"]
    return redirect(request.referrer or url_for("inicio"))


@bp_login.route("/salir")
def salir():
    session.clear()
    return redirect(url_for("login.entrar"))
