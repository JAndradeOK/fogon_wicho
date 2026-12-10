from flask import Blueprint, render_template, redirect, url_for, flash, session, request
from modelos import modelo04_pedidos as PD
from controladores.seguridad import requiere, ADMIN, COCINERA, PARRILLERO

bp_cocina = Blueprint("cocina", __name__)


@bp_cocina.route("/")
@requiere(ADMIN, COCINERA, PARRILLERO)
def panel():
    pedidos = PD.get_panel_cocina()
    for p in pedidos:
        p["detalle"] = PD.get_pedido(p["id_pedido"])["detalle"]
    cols = {e: [p for p in pedidos if p["estado"] == e] for e in ("REGISTRADO", "EN_PREPARACION", "LISTO")}
    solo_parrilla = request.args.get("parrilla") == "1" or session.get("xnivel") == PARRILLERO
    return render_template("m06_cocina/panel.html", cols=cols, solo_parrilla=solo_parrilla)


@bp_cocina.route("/<int:id_pedido>/<estado>", methods=["POST"])
@requiere(ADMIN, COCINERA, PARRILLERO)
def estado(id_pedido, estado):
    try:
        PD.cambiar_estado(id_pedido, estado, session["xid"])
    except ValueError as e:
        flash(str(e), "warning")
    return redirect(url_for("cocina.panel"))


@bp_cocina.route("/agotado/<int:id_detalle>", methods=["POST"])
@requiere(ADMIN, COCINERA, PARRILLERO)
def agotado(id_detalle):
    PD.reportar_agotado(id_detalle)
    flash("Producto marcado como agotado. La mesera verá el aviso en el pedido.", "info")
    return redirect(url_for("cocina.panel"))
