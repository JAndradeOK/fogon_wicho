"""Control de sesión y de acceso por rol (REQ-F03).
Niveles: 1 Administradora, 2 Mesera, 3 Cocinera, 4 Parrillero."""
from functools import wraps
from flask import session, redirect, url_for, flash

ADMIN, MESERA, COCINERA, PARRILLERO = 1, 2, 3, 4


def requiere(*niveles):
    def deco(f):
        @wraps(f)
        def envoltura(*args, **kwargs):
            if not session.get("xlogin"):
                return redirect(url_for("login.entrar"))
            if niveles and session.get("xnivel") not in niveles:
                flash("Su rol no tiene acceso a esa opción.", "warning")
                return redirect(inicio_por_rol())
            return f(*args, **kwargs)
        return envoltura
    return deco


def inicio_por_rol():
    n = session.get("xnivel")
    if n in (COCINERA, PARRILLERO):
        return url_for("cocina.panel")
    return url_for("mesas.mapa")
