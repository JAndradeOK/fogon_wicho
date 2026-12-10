from decimal import Decimal, InvalidOperation
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, send_file
from modelos import modelo05_pagos as PG
from modelos.modelo04_pedidos import get_pedidos, get_pedido
from reportes.pdf_reportes import pdf_comprobante
from controladores.seguridad import requiere, ADMIN, MESERA

bp_pagos = Blueprint("pagos", __name__)


def _dinero(txt):
    try:
        return Decimal((txt or "").replace("$", "").replace(".", "").replace(",", "").strip() or "0")
    except InvalidOperation:
        return Decimal(-1)


@bp_pagos.route("/")
@requiere(ADMIN, MESERA)
def lista():
    buscar = request.args.get("buscar", "").strip().lstrip("#")
    pedidos = get_pedidos(solo_pendiente_pago=True)
    if buscar.isdigit():
        n = int(buscar)
        pedidos = [p for p in pedidos if p["id_pedido"] == n or p["mesa"] == n]
    return render_template("m07_pagos/lista.html", pedidos=pedidos, buscar=buscar,
                           por_verificar=PG.get_transferencias_por_verificar())


@bp_pagos.route("/pedido/<int:id_pedido>", methods=["GET", "POST"])
@requiere(ADMIN, MESERA)
def registrar(id_pedido):
    p = get_pedido(id_pedido)
    saldo = (p["total"] or 0) - (p["pagado"] or 0)
    pendientes = [x for x in PG.get_pagos_pedido(id_pedido) if not x["verificado"]]
    if request.method == "POST":
        metodo = int(request.form["id_metodo"])
        if metodo == 1:  # efectivo
            recibido = _dinero(request.form.get("recibido"))
            if recibido < saldo:
                flash("El valor recibido es menor que el total a pagar.", "warning")
                return redirect(request.url)
            id_pago = PG.registrar_pago(id_pedido, 1, session["xid"], saldo, recibido, None, True)
        else:  # transferencia (REQ-D03): solo la administradora confirma que el dinero ingresó
            ref = request.form.get("referencia", "").strip()
            if not ref:
                flash("Digite la referencia o número del comprobante.", "warning")
                return redirect(request.url)
            verificado = session["xnivel"] == ADMIN and request.form.get("verificado") == "1"
            id_pago = PG.registrar_pago(id_pedido, 2, session["xid"], saldo, None,
                                        f"{request.form.get('entidad', 'Nequi')} {ref}", verificado)
            if not verificado:
                flash("Transferencia registrada como PENDIENTE de verificación. La administradora debe confirmarla.", "info")
                return redirect(url_for("pagos.lista"))
        flash("Pago registrado. Pedido PAGADO.", "success")
        return redirect(url_for("pagos.recibo", id_pago=id_pago))
    return render_template("m07_pagos/registrar.html", p=p, saldo=saldo, pendientes=pendientes)


@bp_pagos.route("/recibo/<int:id_pago>")
@requiere(ADMIN, MESERA)
def recibo(id_pago):
    pago = PG.get_pago(id_pago)
    return render_template("m07_pagos/recibo.html", pago=pago, p=get_pedido(pago["id_pedido"]))


@bp_pagos.route("/comprobante/<int:id_pago>.pdf")
@requiere(ADMIN, MESERA)
def comprobante(id_pago):
    pago = PG.get_pago(id_pago)
    buf = pdf_comprobante(pago, get_pedido(pago["id_pedido"]))
    return send_file(buf, mimetype="application/pdf", download_name=f"comprobante_{id_pago:06d}.pdf")


@bp_pagos.route("/verificar/<int:id_pago>", methods=["POST"])
@requiere(ADMIN)
def verificar(id_pago):
    PG.verificar_transferencia(id_pago)
    flash("Transferencia verificada. El pedido quedó PAGADO.", "success")
    return redirect(url_for("pagos.lista"))
