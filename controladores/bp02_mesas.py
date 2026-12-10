from flask import Blueprint, render_template, request, redirect, url_for, flash
from modelos import modelo02_mesas as M
from modelos.modelo04_pedidos import get_pedidos
from controladores.seguridad import requiere, ADMIN, MESERA

bp_mesas = Blueprint("mesas", __name__)


@bp_mesas.route("/")
@requiere(ADMIN, MESERA)
def mapa():
    mesas = M.get_mesas()
    libres = sum(1 for m in mesas if m["estado"] == "DISPONIBLE")
    return render_template("m03_mesas/mapa.html", mesas=mesas, libres=libres, ocupadas=len(mesas) - libres)


@bp_mesas.route("/asignar", methods=["POST"])
@requiere(ADMIN, MESERA)
def asignar():
    id_mesa = int(request.form["id_mesa"])
    if not M.ocupar_mesa(id_mesa):  # REQ-D01
        flash("Esa mesa acaba de ser ocupada. Elija otra mesa.", "warning")
        return redirect(url_for("mesas.mapa"))
    return redirect(url_for("pedidos.nuevo", mesa=id_mesa, personas=request.form.get("personas", 1),
                            nombre=request.form.get("nombre", ""), obs=request.form.get("obs", "")))


@bp_mesas.route("/<int:id_mesa>")
@requiere(ADMIN, MESERA)
def detalle(id_mesa):
    mesa = M.get_mesa(id_mesa)
    pedidos = [p for p in get_pedidos(id_mesa=id_mesa)
               if p["estado"] != "CANCELADO" and (p["estado"] != "ENTREGADO" or p["estado_pago"] == "PENDIENTE")]
    libres = [m for m in M.get_mesas() if m["estado"] == "DISPONIBLE"]
    return render_template("m03_mesas/detalle.html", mesa=mesa, pedidos=pedidos, libres=libres)


@bp_mesas.route("/<int:id_mesa>/liberar", methods=["POST"])
@requiere(ADMIN, MESERA)
def liberar(id_mesa):
    if M.liberar_mesa(id_mesa):
        flash("La mesa quedó disponible.", "success")
    else:
        flash("La mesa tiene pedidos sin entregar o sin pagar; no se puede liberar.", "warning")
    return redirect(url_for("mesas.mapa"))


@bp_mesas.route("/cambiar", methods=["POST"])
@requiere(ADMIN, MESERA)
def cambiar():
    try:
        M.cambiar_mesa_pedido(int(request.form["id_pedido"]), int(request.form["id_mesa"]))
        flash("Pedido cambiado de mesa.", "success")
    except ValueError as e:
        flash(str(e), "warning")
    return redirect(url_for("mesas.mapa"))


@bp_mesas.route("/agregar", methods=["POST"])
@requiere(ADMIN)
def agregar():
    try:
        M.agregar_mesa(int(request.form["numero"]), int(request.form.get("capacidad", 4)))
        flash("Mesa agregada.", "success")
    except Exception:
        flash("No se pudo agregar la mesa (¿el número ya existe?).", "danger")
    return redirect(url_for("mesas.mapa"))
