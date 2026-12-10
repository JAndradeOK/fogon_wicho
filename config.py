# Configuración de la conexión a PostgreSQL – cámbiela según su equipo
# (también se puede definir con variables de entorno FOGON_BD_*)
import os

BD_HOST = os.environ.get("FOGON_BD_HOST", "localhost")
BD_PUERTO = int(os.environ.get("FOGON_BD_PUERTO", 5432))
BD_NOMBRE = os.environ.get("FOGON_BD_NOMBRE", "fogon_wicho")
BD_USUARIO = os.environ.get("FOGON_BD_USUARIO", "postgres")
BD_CLAVE = os.environ.get("FOGON_BD_CLAVE", "admin")

# Clave para firmar las sesiones de Flask
SECRET_KEY = os.environ.get("FOGON_SECRET_KEY", "fogon-wicho-bd2-cr-2026")
