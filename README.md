# Sistema de Gestión de Pedidos – Restaurante El Fogón Wicho

Proyecto de Campo BD2 – Grupo CR – Universidad de Pamplona.
Aplicación web y móvil en **Python + Flask + PostgreSQL**, con **Bootstrap 5**, **SweetAlert2** y reportes PDF con **fpdf**.

## 1. Requisitos
- Python 3.10 o superior
- PostgreSQL 14 o superior (con pgAdmin 4)

## 2. Crear la base de datos
En pgAdmin: crear la base de datos `fogon_wicho`, abrir el *Query Tool*, cargar `bd/fogon_wicho.sql` y ejecutarlo.
O desde la consola:
```
createdb -U postgres fogon_wicho
psql -U postgres -d fogon_wicho -f bd/fogon_wicho.sql
```
El script crea el esquema `fogon` con las 12 tablas, las funciones `fn_total_pedido` y `fn_total_ventas_dia`,
las vistas `vw_pedidos_cocina` y `vw_productos_vendidos`, los disparadores y los datos de la carta.

## 3. Configurar la conexión
Abrir `config.py` y poner la contraseña de su usuario `postgres` en `BD_CLAVE` (y el puerto si no es 5432).

## 4. Instalar y ejecutar
```
python -m venv venv
venv\Scripts\activate          (Windows)   |   source venv/bin/activate   (Mac/Linux)
pip install -r requirements.txt
python app.py
```
Abrir http://127.0.0.1:5000 . Para usarlo desde el celular de la mesera, conectar el celular a la misma red Wi-Fi
y abrir `http://IP-DEL-COMPUTADOR:5000` (la aplicación escucha en todas las interfaces).

## 5. Usuarios de prueba (contraseña: `fogon2026`)
| Usuario   | Rol            | Qué ve |
|-----------|----------------|--------|
| rosenid   | Administradora | Todo: mesas, pedidos, cocina, pagos, verificar transferencias, cierre, reportes, productos, empleados |
| sofia     | Mesera         | Mesas, pedidos, pedidos listos, pagos (las transferencias quedan pendientes de verificación) |
| mildred / esmeralda | Cocinera | Panel de cocina |
| sebastian | Parrillero     | Panel de cocina filtrado a productos de parrilla |

## 6. Estructura (igual a la del diagrama modular del documento)
```
app.py                     registro de los Blueprints, filtros de formato
config.py                  datos de conexión
modelos/                   acceso a datos (un archivo por tema)
  modelo00_bd.py           conexión con psycopg
  modelo01_login.py ... modelo07_empleados.py
controladores/             un Blueprint por módulo
  seguridad.py             sesión y acceso por rol (REQ-F03)
  bp01_login.py            1. Seguridad y usuarios      (Diseño #1)
  bp02_mesas.py            2. Mesas                     (Diseño #2, #2.1)
  bp03_productos.py        3. Menú y productos          (Diseño #3, #3.1)
  bp04_pedidos.py          4. Pedidos y 6. Entregas     (Diseño #4, #4.1, #8)
  bp05_cocina.py           5. Cocina                    (Diseño #7)
  bp06_pagos.py            7. Pagos                     (Diseño #5, #5.1, #9)
  bp07_cierre.py           8. Cierre y reportes         (Diseño #6, #10, #11)
  bp08_empleados.py        1.2 Gestionar empleados
reportes/pdf_reportes.py   comprobante, cierre y productos vendidos en PDF
templates/m01_sitio/       zhead, zmenu, zpie y base
templates/m02_login ... m09_empleados
static/                    estilos, JavaScript y librerías (Bootstrap, iconos, SweetAlert2) sin internet
bd/                        script de la base de datos y script de pruebas
```

## 7. Reglas del negocio implementadas
- Una mesa solo se asigna si está disponible (REQ-D01) y se libera sola cuando todos sus pedidos están entregados y pagados.
- La toma de pedidos solo muestra los productos disponibles de la jornada (REQ-D02).
- Pedidos para llevar: se agrega automáticamente $1.000 de envase por cada plato.
- Los estados avanzan en orden: registrado → en preparación → listo → entregado (REQ-D04).
- Una transferencia solo cuenta como pago cuando la administradora confirma que el dinero ingresó (REQ-D03).
- El cierre avisa los pedidos pendientes de pago y calcula la diferencia de caja; un cierre por día (REQ-D05).
