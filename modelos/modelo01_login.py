from werkzeug.security import check_password_hash
from modelos.modelo00_bd import consultar


def validar_usuario(usuario, clave):
    emp = consultar("""SELECT e.id_empleado, e.nombres, e.usuario, e.contrasena_hash, e.activo,
                              r.id_rol, r.nombre AS rol
                         FROM empleado e JOIN rol r ON r.id_rol = e.id_rol
                        WHERE e.usuario = %s""", (usuario,), uno=True)
    if emp and emp["activo"] and check_password_hash(emp["contrasena_hash"], clave):
        return emp
    return None


def get_jornadas():
    return consultar("SELECT * FROM jornada ORDER BY id_jornada")


def jornada_actual():
    """Jornada según la hora del servidor; si está fuera de horario, la más cercana."""
    j = consultar("""SELECT id_jornada FROM jornada
                      WHERE LOCALTIME BETWEEN hora_inicio - INTERVAL '1 hour' AND hora_fin + INTERVAL '1 hour'
                      ORDER BY id_jornada LIMIT 1""", uno=True)
    if j:
        return j["id_jornada"]
    return 1 if consultar("SELECT LOCALTIME < TIME '16:30' AS t", uno=True)["t"] else 2
