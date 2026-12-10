from werkzeug.security import generate_password_hash
from modelos.modelo00_bd import consultar, ejecutar


def get_empleados():
    return consultar("""SELECT e.*, r.nombre AS rol FROM empleado e JOIN rol r ON r.id_rol = e.id_rol
                         ORDER BY e.activo DESC, r.id_rol, e.nombres""")


def get_roles():
    return consultar("SELECT * FROM rol ORDER BY id_rol")


def agregar_empleado(id_rol, nombres, apellidos, telefono, usuario, clave):
    return ejecutar("""INSERT INTO empleado (id_rol, nombres, apellidos, telefono, usuario, contrasena_hash)
                       VALUES (%s,%s,%s,%s,%s,%s)""",
                    (id_rol, nombres, apellidos or None, telefono or None, usuario, generate_password_hash(clave)))


def cambiar_activo(id_empleado):
    return ejecutar("UPDATE empleado SET activo = NOT activo WHERE id_empleado = %s", (id_empleado,))


def cambiar_clave(id_empleado, clave):
    return ejecutar("UPDATE empleado SET contrasena_hash = %s WHERE id_empleado = %s",
                    (generate_password_hash(clave), id_empleado))


def existe_usuario(usuario):
    return consultar("SELECT 1 FROM empleado WHERE usuario = %s", (usuario,), uno=True) is not None
