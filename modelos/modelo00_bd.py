"""Conexión a la base de datos PostgreSQL (esquema fogon) con psycopg 3."""
from contextlib import contextmanager
from psycopg import connect
from psycopg.rows import dict_row
import config


def cadenaConexion():
    return connect(host=config.BD_HOST, port=config.BD_PUERTO, dbname=config.BD_NOMBRE,
                   user=config.BD_USUARIO, password=config.BD_CLAVE,
                   options="-c search_path=fogon -c timezone=America/Bogota",
                   row_factory=dict_row)


def consultar(sql, params=None, uno=False):
    """Ejecuta un SELECT y devuelve una lista de diccionarios (o uno solo)."""
    with cadenaConexion() as conn, conn.cursor() as cur:
        cur.execute(sql, params or ())
        return cur.fetchone() if uno else cur.fetchall()


def ejecutar(sql, params=None, retornar=False):
    """Ejecuta INSERT/UPDATE/DELETE. Si retornar=True devuelve la fila del RETURNING."""
    with cadenaConexion() as conn, conn.cursor() as cur:
        cur.execute(sql, params or ())
        fila = cur.fetchone() if retornar else cur.rowcount
        conn.commit()
        return fila


@contextmanager
def transaccion():
    """Bloque de varias instrucciones que se confirman juntas o no se confirman."""
    conn = cadenaConexion()
    try:
        with conn.cursor() as cur:
            yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
