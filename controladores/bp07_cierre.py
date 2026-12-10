from datetime import date
from decimal import Decimal
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, send_file
from modelos import modelo06_cierre as CI
from modelos.modelo01_login import get_jornadas
from reportes.pdf_reportes import pdf_cierre, pdf_productos
from controladores.seguridad import requiere, ADMIN
from controladores.bp06_pagos import _dinero

bp_cierre = Blueprint("cierre", __name__)


def _fecha(txt):
    try:
        return date.fromisoformat(txt) if txt else date.today()
    except ValueError:
        return date.today()


@bp_cierre.route("/", methods=["GET", "POST"])
@requiere(ADMIN)
def cierre():
    fecha = _fecha(request.values.get("fecha"))
    existente = CI.get_cierre(fecha)
    if request.method == "POST" and not existente:
        base, contado = _dinero(request.form.get("base")), _dinero(request.form.get("contado"))
        if base < 0 or contado < 0:
            flash("Digite valores válidos para la base y el efectivo contado.", "warning")
        else:
            CI.guardar_cierre(fecha, session["xid"], base, contado, request.form.get("obs", "").strip())
            flash("Cierre de caja guardado.", "success")
            return redirect(url_for("cierre.reporte", fecha=fecha.isoformat()))
    r = CI.resumen_dia(fecha)
    return render_template("m08_cierre/cierre.html", fecha=fecha, r=r, pendientes=CI.pedidos_pendientes(fecha),
                           existente=existente, base=request.form.get("base", "16.000"), contado=request.form.get("contado", ""))


@bp_cierre.route("/reporte/<fecha>")
@requiere(ADMIN)
def reporte(fecha):
    f = _fecha(fecha)
    c, r = CI.get_cierre(f), CI.resumen_dia(f)
    if request.args.get("pdf"):
        return send_file(pdf_cierre(f, c, r), mimetype="application/pdf", download_name=f"cierre_{f}.pdf")
    return render_template("m08_cierre/reporte.html", fecha=f, c=c, r=r, cierres=CI.get_cierres())


@bp_cierre.route("/productos")
@requiere(ADMIN)
def productos():
    desde, hasta = _fecha(request.args.get("desde")), _fecha(request.args.get("hasta"))
    jornada = request.args.get("jornada") or None
    filas = CI.productos_vendidos(desde, hasta, jornada)
    if request.args.get("pdf"):
        return send_file(pdf_productos(desde, hasta, jornada, filas), mimetype="application/pdf",
                         download_name=f"productos_vendidos_{desde}_{hasta}.pdf")
    return render_template("m08_cierre/productos.html", filas=filas, desde=desde, hasta=hasta, jornada=jornada,
                           jornadas=get_jornadas(), total=sum(Decimal(f["total"]) for f in filas))
