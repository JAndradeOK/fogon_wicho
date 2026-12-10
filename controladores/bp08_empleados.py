from flask import Blueprint, render_template, request, redirect, url_for, flash
from modelos import modelo07_empleados as E
from controladores.seguridad import requiere, ADMIN

bp_empleados = Blueprint("empleados", __name__)


@bp_empleados.route("/")
@requiere(ADMIN)
def lista():
    return render_template("m09_empleados/lista.html", empleados=E.get_empleados(), roles=E.get_roles())


@bp_empleados.route("/agregar", methods=["POST"])
@requiere(ADMIN)
def agregar():
    f = request.form
    usuario = f["usuario"].strip().lower()
    if E.existe_usuario(usuario):
        flash("Ese usuario ya existe.", "warning")
    elif len(f["clave"]) < 6:
        flash("La contraseña debe tener al menos 6 caracteres.", "warning")
    else:
        E.agregar_empleado(int(f["id_rol"]), f["nombres"].strip(), f.get("apellidos"), f.get("telefono"), usuario, f["clave"])
        flash("Empleado registrado.", "success")
    return redirect(url_for("empleados.lista"))


@bp_empleados.route("/<int:id_empleado>/activo", methods=["POST"])
@requiere(ADMIN)
def activo(id_empleado):
    E.cambiar_activo(id_empleado)
    return redirect(url_for("empleados.lista"))


@bp_empleados.route("/<int:id_empleado>/clave", methods=["POST"])
@requiere(ADMIN)
def clave(id_empleado):
    if len(request.form["clave"]) < 6:
        flash("La contraseña debe tener al menos 6 caracteres.", "warning")
    else:
        E.cambiar_clave(id_empleado, request.form["clave"])
        flash("Contraseña actualizada.", "success")
    return redirect(url_for("empleados.lista"))
