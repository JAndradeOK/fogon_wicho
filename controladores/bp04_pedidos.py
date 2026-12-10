from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
from modelos import modelo04_pedidos as PD
from modelos.modelo02_mesas import get_mesa, liberar_mesa
from modelos.modelo03_productos import get_menu_jornada
from controladores.seguridad import requiere, ADMIN, MESERA

bp_pedidos = Blueprint("pedidos", __name__)

ESTADOS_ETIQUETA = {
    "REGISTRADO": "Registrado",
    "EN_PREPARACION": "En preparación",
    "LISTO": "Listo",
    "ENTREGADO": "Entregado",
    "CANCELADO": "Cancelado",
}


@bp_pedidos.route("/nuevo", methods=["GET", "POST"])
@requiere(ADMIN, MESERA)
def nuevo():
    a = request.values
    tipo = "LLEVAR" if a.get("llevar") or not a.get("mesa") else "MESA"
    mesa = get_mesa(int(a["mesa"])) if tipo == "MESA" else None
    if request.method == "POST":
        items = []
        for k, v in request.form.items():
            if k.startswith("cant_") and v and int(v) > 0:
                pid = int(k[5:])
                items.append((pid, int(v), request.form.get(f"mod_{pid}", "").strip()))
        try:
            id_pedido = PD.crear_pedido(mesa["id_mesa"] if mesa else None, tipo, session["xid"], session["xjornada"],
                                        a.get("personas", type=int), a.get("nombre", "").strip(), a.get("obs", "").strip(), items)
        except ValueError as e:
            flash(str(e), "warning")
            return redirect(request.url)
        return redirect(url_for("pedidos.confirmacion", id_pedido=id_pedido))
    menu = get_menu_jornada(session["xjornada"])
    categorias = list(dict.fromkeys(p["categoria"] for p in menu))
    return render_template("m05_pedidos/nuevo.html", mesa=mesa, tipo=tipo, menu=menu, categorias=categorias, a=a)


@bp_pedidos.route("/<int:id_pedido>/confirmacion")
@requiere(ADMIN, MESERA)
def confirmacion(id_pedido):
    return render_template("m05_pedidos/confirmacion.html", p=PD.get_pedido(id_pedido))


@bp_pedidos.route("/cancelar-asignacion/<int:id_mesa>", methods=["POST"])
@requiere(ADMIN, MESERA)
def cancelar_asignacion(id_mesa):
    liberar_mesa(id_mesa)
    return redirect(url_for("mesas.mapa"))


@bp_pedidos.route("/")
@requiere(ADMIN, MESERA)
def lista():
    estado = request.args.get("estado")
    fecha = request.args.get("fecha") or None
    buscar = request.args.get("buscar", "").strip()
    estados = [estado] if estado else ["REGISTRADO", "EN_PREPARACION", "LISTO", "ENTREGADO"]
    pedidos = PD.get_pedidos(estados=estados, fecha=fecha)
    if not fecha and not estado:
        pedidos = [p for p in pedidos if p["estado"] != "ENTREGADO" or p["estado_pago"] == "PENDIENTE"]
    if buscar:
        try:
            num = int(buscar.lstrip("#"))
            pedidos = [p for p in pedidos if p["id_pedido"] == num]
        except ValueError:
            pedidos = [p for p in pedidos if buscar.lower() in (p.get("nombre_cliente") or "").lower()
                       or buscar.lower() in (str(p.get("mesa") or "")).lower()]
    return render_template("m05_pedidos/lista.html", pedidos=pedidos, estado=estado, fecha=fecha, buscar=buscar)


@bp_pedidos.route("/<int:id_pedido>")
@requiere(ADMIN, MESERA)
def detalle(id_pedido):
    p = PD.get_pedido(id_pedido)
    historial = PD.get_historial_pedido(id_pedido)
    return render_template("m05_pedidos/detalle.html", p=p, historial=historial)


@bp_pedidos.route("/<int:id_pedido>/cancelar", methods=["POST"])
@requiere(ADMIN)
def cancelar(id_pedido):
    try:
        PD.cambiar_estado(id_pedido, "CANCELADO", session["xid"])
        flash("Pedido cancelado.", "success")
    except ValueError as e:
        flash(str(e), "warning")
    return redirect(url_for("pedidos.detalle", id_pedido=id_pedido))


@bp_pedidos.route("/detalle/<int:id_detalle>/quitar", methods=["POST"])
@requiere(ADMIN, MESERA)
def quitar(id_detalle):
    if not PD.quitar_detalle(id_detalle):
        flash("No se puede quitar: el pedido ya está listo/entregado o es su único producto.", "warning")
    return redirect(request.referrer or url_for("pedidos.lista"))


@bp_pedidos.route("/listos")
@requiere(ADMIN, MESERA)
def listos():
    activos = PD.get_pedidos(estados=["LISTO", "EN_PREPARACION", "REGISTRADO"])
    return render_template("m05_pedidos/listos.html", pedidos=activos)


@bp_pedidos.route("/<int:id_pedido>/entregar", methods=["POST"])
@requiere(ADMIN, MESERA)
def entregar(id_pedido):
    try:
        PD.cambiar_estado(id_pedido, "ENTREGADO", session["xid"])
        flash(f"Pedido #{id_pedido:04d} entregado.", "success")
    except ValueError as e:
        flash(str(e), "warning")
    return redirect(request.referrer or url_for("pedidos.listos"))


@bp_pedidos.route("/api/listos")
@requiere(ADMIN, MESERA)
def api_listos():
    return jsonify(listos=PD.contar_listos())


@bp_pedidos.route("/<int:id_pedido>/editar", methods=["GET", "POST"])
@requiere(ADMIN, MESERA)
def editar(id_pedido):
    p = PD.get_pedido(id_pedido)
    if not p:
        flash("Pedido no encontrado.", "danger")
        return redirect(url_for("pedidos.lista"))
    if p["estado"] not in ("REGISTRADO", "EN_PREPARACION"):
        flash("Solo se pueden editar pedidos en estado Registrado o En preparación.", "warning")
        return redirect(url_for("pedidos.detalle", id_pedido=id_pedido))
    if request.method == "POST":
        try:
            PD.editar_pedido(
                id_pedido,
                request.form.get("personas", type=int),
                request.form.get("nombre", "").strip(),
                request.form.get("obs", "").strip()
            )
            flash("Pedido actualizado correctamente.", "success")
        except ValueError as e:
            flash(str(e), "warning")
        return redirect(url_for("pedidos.detalle", id_pedido=id_pedido))
    return render_template("m05_pedidos/editar.html", p=p)


@bp_pedidos.route("/<int:id_pedido>/agregar", methods=["GET", "POST"])
@requiere(ADMIN, MESERA)
def agregar_items(id_pedido):
    p = PD.get_pedido(id_pedido)
    if not p:
        flash("Pedido no encontrado.", "danger")
        return redirect(url_for("pedidos.lista"))
    if p["estado"] not in ("REGISTRADO", "EN_PREPARACION"):
        flash("Solo se pueden agregar productos a pedidos en Registrado o En preparación.", "warning")
        return redirect(url_for("pedidos.detalle", id_pedido=id_pedido))
    if request.method == "POST":
        items = []
        for k, v in request.form.items():
            if k.startswith("cant_") and v and int(v) > 0:
                pid = int(k[5:])
                items.append((pid, int(v), request.form.get(f"mod_{pid}", "").strip()))
        try:
            PD.agregar_items_pedido(id_pedido, session["xjornada"], items)
            flash("Productos agregados al pedido.", "success")
        except ValueError as e:
            flash(str(e), "warning")
        return redirect(url_for("pedidos.detalle", id_pedido=id_pedido))
    menu = get_menu_jornada(session["xjornada"])
    categorias = list(dict.fromkeys(pr["categoria"] for pr in menu))
    return render_template("m05_pedidos/agregar.html", p=p, menu=menu, categorias=categorias)


@bp_pedidos.route("/detalle/<int:id_detalle>/cantidad", methods=["POST"])
@requiere(ADMIN, MESERA)
def actualizar_cantidad(id_detalle):
    try:
        nueva = int(request.form.get("cantidad", 1))
        PD.actualizar_cantidad_detalle(id_detalle, nueva)
    except (ValueError, TypeError) as e:
        flash(str(e), "warning")
    return redirect(request.referrer or url_for("pedidos.lista"))


@bp_pedidos.route("/<int:id_pedido>/historial")
@requiere(ADMIN, MESERA)
def historial(id_pedido):
    p = PD.get_pedido(id_pedido)
    if not p:
        flash("Pedido no encontrado.", "danger")
        return redirect(url_for("pedidos.lista"))
    hist = PD.get_historial_pedido(id_pedido)
    return render_template("m05_pedidos/historial.html", p=p, historial=hist)
