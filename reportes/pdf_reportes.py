"""Reportes en PDF con fpdf (fpdf2): comprobante de pago (Diseño #9),
reporte de cierre de caja (Diseño #10) y productos vendidos (Diseño #11)."""
from io import BytesIO
from datetime import datetime
from fpdf import FPDF

ROJO = (139, 30, 30)
NEGOCIO = ["RESTAURANTE EL FOGÓN WICHO", "Avenida 27 # 28-21, Barrio Belén", "Cúcuta - Norte de Santander",
           "Tel. 311 854 0709 - 305 455 1519"]


def t(x):
    """Texto compatible con las fuentes base del PDF (latin-1)."""
    return str(x).replace("–", "-").replace("—", "-").replace("•", "-").replace("“", '"').replace("”", '"') \
                 .encode("latin-1", "replace").decode("latin-1")


def pesos(v):
    v = float(v or 0)
    return ("-$" if v < 0 else "$") + f"{abs(v):,.0f}".replace(",", ".")


class Reporte(FPDF):
    titulo = ""

    def header(self):
        self.set_fill_color(*ROJO)
        self.rect(0, 0, self.w, 22, "F")
        self.set_text_color(255, 255, 255)
        self.set_font("Helvetica", "B", 15)
        self.set_xy(10, 5)
        self.cell(0, 7, t("El Fogón Wicho"), new_x="LMARGIN", new_y="NEXT")
        self.set_font("Helvetica", "", 10)
        self.cell(0, 6, t(self.titulo))
        self.set_text_color(0, 0, 0)
        self.set_y(28)

    def footer(self):
        self.set_y(-14)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(110, 110, 110)
        self.cell(0, 5, t(f"Sistema de Gestión de Pedidos - generado el {datetime.now():%d/%m/%Y %I:%M %p}"), align="L")
        self.cell(0, 5, t(f"Página {self.page_no()} de {{nb}}"), align="R")


def _salida(pdf):
    buf = BytesIO(bytes(pdf.output()))
    buf.seek(0)
    return buf


def _tabla(pdf, enc, filas, anchos, alinear=None, total=None):
    alinear = alinear or ["L"] * len(enc)
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_fill_color(*ROJO); pdf.set_text_color(255, 255, 255)
    for e, w, a in zip(enc, anchos, alinear):
        pdf.cell(w, 7, t(e), border=1, align=a, fill=True)
    pdf.ln()
    pdf.set_text_color(0, 0, 0); pdf.set_font("Helvetica", "", 9)
    for i, f in enumerate(filas):
        pdf.set_fill_color(247, 242, 236) if i % 2 else pdf.set_fill_color(255, 255, 255)
        for v, w, a in zip(f, anchos, alinear):
            pdf.cell(w, 6.5, t(v), border=1, align=a, fill=True)
        pdf.ln()
    if total:
        pdf.set_font("Helvetica", "B", 9)
        for v, w, a in zip(total, anchos, alinear):
            pdf.cell(w, 7, t(v), border=1, align=a)
        pdf.ln()


def pdf_comprobante(pago, p):
    pdf = FPDF(format=(80, 200))
    pdf.set_margins(5, 5, 5)
    pdf.add_page()
    pdf.set_font("Courier", "B", 10)
    for i, linea in enumerate(NEGOCIO):
        pdf.set_font("Courier", "B" if i == 0 else "", 9 if i else 10)
        pdf.cell(0, 4.5, t(linea), align="C", new_x="LMARGIN", new_y="NEXT")
    sep = lambda: pdf.cell(0, 4, "-" * 34, align="C", new_x="LMARGIN", new_y="NEXT")
    sep()
    pdf.set_font("Courier", "B", 10)
    pdf.cell(0, 5, "COMPROBANTE DE PAGO", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Courier", "", 9)
    pdf.cell(0, 4.5, f"No. {pago['id_pago']:06d}", align="C", new_x="LMARGIN", new_y="NEXT")
    sep()
    ubic = f"Mesa: {p['mesa']}" if p["mesa"] else "Para llevar"
    for l in (f"Fecha: {pago['fecha_hora']:%d/%m/%Y %I:%M %p}", f"Pedido: #{p['id_pedido']:04d}  {ubic}", f"Atendió: {pago['atendio']}"):
        pdf.cell(0, 4.5, t(l), new_x="LMARGIN", new_y="NEXT")
    sep()
    for d in p["detalle"]:
        pdf.cell(52, 4.5, t(f"{d['cantidad']} {d['nombre']}"[:26]))
        pdf.cell(0, 4.5, f"{float(d['subtotal']):,.0f}".replace(",", "."), align="R", new_x="LMARGIN", new_y="NEXT")
    sep()
    pdf.set_font("Courier", "B", 10)
    pdf.cell(40, 5, "TOTAL"); pdf.cell(0, 5, pesos(p["total"]), align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Courier", "", 9)
    pdf.cell(0, 4.5, t(f"Método: {pago['metodo']}"), new_x="LMARGIN", new_y="NEXT")
    if pago["valor_recibido"]:
        pdf.cell(40, 4.5, "Recibido"); pdf.cell(0, 4.5, pesos(pago["valor_recibido"]), align="R", new_x="LMARGIN", new_y="NEXT")
        pdf.cell(40, 4.5, "Cambio"); pdf.cell(0, 4.5, pesos(pago["cambio"]), align="R", new_x="LMARGIN", new_y="NEXT")
    if pago["referencia"]:
        pdf.cell(0, 4.5, t(f"Ref.: {pago['referencia']}"), new_x="LMARGIN", new_y="NEXT")
    sep()
    for l in ("¡Gracias por su visita!", "Domicilios gratis: 311 854 0709"):
        pdf.cell(0, 4.5, t(l), align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Courier", "", 7)
    pdf.cell(0, 4, t("Documento informativo, no es factura electrónica"), align="C")
    return _salida(pdf)


def pdf_cierre(fecha, c, r):
    pdf = Reporte(); pdf.titulo = f"Reporte de cierre de caja - {fecha:%d/%m/%Y}"
    pdf.add_page()
    pdf.set_font("Helvetica", "", 10)
    if c:
        pdf.cell(0, 6, t(f"Cierre No. {c['id_cierre']:04d} - realizado por {c['realizado_por']} el {c['fecha_registro']:%d/%m/%Y %I:%M %p}"), new_x="LMARGIN", new_y="NEXT")
    else:
        pdf.set_text_color(183, 28, 28)
        pdf.cell(0, 6, t("Aún no se ha registrado el cierre de este día (valores preliminares)."), new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(0, 0, 0)
    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 11); pdf.cell(0, 7, "Ventas por jornada", new_x="LMARGIN", new_y="NEXT")
    _tabla(pdf, ["Jornada", "Pedidos", "Valor"], [[j["nombre"], j["pedidos"], pesos(j["total"])] for j in r["por_jornada"]],
           [90, 40, 60], ["L", "R", "R"], ["Total", r["pedidos"], pesos(r["total"])])
    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 11); pdf.cell(0, 7, "Ventas por método de pago", new_x="LMARGIN", new_y="NEXT")
    _tabla(pdf, ["Método", "Pagos", "Valor"], [[m["nombre"], m["pagos"], pesos(m["total"])] for m in r["por_metodo"]],
           [90, 40, 60], ["L", "R", "R"], ["Total", sum(m["pagos"] for m in r["por_metodo"]), pesos(r["total"])])
    if c:
        pdf.ln(4)
        pdf.set_font("Helvetica", "B", 11); pdf.cell(0, 7, "Caja", new_x="LMARGIN", new_y="NEXT")
        esperado = c["base_inicial"] + c["total_efectivo"]
        _tabla(pdf, ["Concepto", "Valor"], [["Base inicial", pesos(c["base_inicial"])], ["+ Ventas en efectivo", pesos(c["total_efectivo"])],
               ["= Efectivo esperado", pesos(esperado)], ["Efectivo contado", pesos(c["efectivo_contado"])]],
               [130, 60], ["L", "R"], ["Diferencia", pesos(c["diferencia"])])
        if c["observaciones"]:
            pdf.ln(3); pdf.set_font("Helvetica", "I", 9)
            pdf.multi_cell(0, 5, t(f"Observaciones: {c['observaciones']}"))
    pdf.ln(3); pdf.set_font("Helvetica", "", 9)
    pdf.cell(0, 5, t(f"Ticket promedio: {pesos(float(r['total']) / r['pagados']) if r['pagados'] else '$0'}   -   Pedidos cancelados: {r['cancelados']}"))
    return _salida(pdf)


def pdf_productos(desde, hasta, jornada, filas):
    pdf = Reporte(); pdf.titulo = f"Productos vendidos del {desde:%d/%m/%Y} al {hasta:%d/%m/%Y}" + (f" - Jornada {jornada}" if jornada else "")
    pdf.add_page()
    total = sum(float(f["total"]) for f in filas)
    _tabla(pdf, ["Producto", "Categoría", "Jornada", "Cant.", "Total", "%"],
           [[f["producto"], f["categoria"], f["jornada"], int(f["cantidad"]), pesos(f["total"]), f"{f['porcentaje']}".replace(".", ",") + " %"] for f in filas],
           [58, 40, 24, 16, 30, 18], ["L", "L", "L", "R", "R", "R"],
           ["Total", "", "", int(sum(f["cantidad"] for f in filas)), pesos(total), "100 %"] if filas else None)
    if not filas:
        pdf.cell(0, 8, "No hay ventas pagadas en el periodo seleccionado.")
    pdf.ln(3); pdf.set_font("Helvetica", "I", 8)
    pdf.cell(0, 5, t("Fuente: vista vw_productos_vendidos (solo pedidos pagados y no cancelados)."))
    return _salida(pdf)
