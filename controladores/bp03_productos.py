from flask import Blueprint, render_template, request, redirect, url_for, flash
from modelos import modelo03_productos as P
from modelos.modelo01_login import get_jornadas
from controladores.seguridad import requiere, ADMIN

bp_productos = Blueprint("productos", __name__)


@bp_productos.route("/")
@requiere(ADMIN)
def lista():
    f = request.args
    productos = P.get_productos(f.get("categoria", type=int), f.get("jornada", type=int), f.get("buscar"))
    return render_template("m04_productos/lista.html", productos=productos, categorias=P.get_categorias(),
                           jornadas=get_jornadas(), f=f)


def _form(producto=None, errores=None, datos=None):
    return render_template("m04_productos/form.html", producto=producto, categorias=P.get_categorias(),
                           jornadas=get_jornadas(), errores=errores or [], d=datos or producto or {})


def _leer():
    f = request.form
    return {"nombre": f["nombre"].strip(), "id_categoria": int(f["id_categoria"]), "id_jornada": f.get("id_jornada") or None,
            "precio": f.get("precio", "0").replace(".", "").replace("$", "").strip() or "0",
            "descripcion": f.get("descripcion", "").strip(), "disponible": "disponible" in f, "es_parrilla": f.get("es_parrilla") == "1"}


def _validar(d, id_producto=None):
    err = []
    if not d["nombre"]:
        err.append("El nombre es obligatorio.")
    elif P.existe_nombre(d["nombre"], id_producto):
        err.append("Ya existe un producto con ese nombre.")
    try:
        if float(d["precio"]) <= 0:
            err.append("El precio debe ser mayor que cero.")
    except ValueError:
        err.append("El precio debe ser un número.")
    return err


@bp_productos.route("/nuevo", methods=["GET", "POST"])
@requiere(ADMIN)
def nuevo():
    if request.method == "POST":
        d = _leer(); err = _validar(d)
        if err:
            return _form(errores=err, datos=d)
        P.guardar_producto(d)
        flash(f"Producto «{d['nombre']}» guardado.", "success")
        return redirect(url_for("productos.lista"))
    return _form(datos={"disponible": True})


@bp_productos.route("/<int:id_producto>/editar", methods=["GET", "POST"])
@requiere(ADMIN)
def editar(id_producto):
    prod = P.get_producto(id_producto)
    if request.method == "POST":
        d = _leer(); err = _validar(d, id_producto)
        if err:
            return _form(prod, err, d)
        P.guardar_producto(d, id_producto)
        flash("Producto actualizado.", "success")
        return redirect(url_for("productos.lista"))
    return _form(prod)


@bp_productos.route("/<int:id_producto>/disponible", methods=["POST"])
@requiere(ADMIN)
def disponible(id_producto):
    P.cambiar_disponible(id_producto)
    return redirect(request.referrer or url_for("productos.lista"))
