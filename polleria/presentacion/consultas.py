import tkinter as tk
from datetime import date
from decimal import Decimal
from tkinter import ttk

from .mensajes import leer_fecha, mostrar_error, vaciar


def _crear_tabla(padre, columnas):
    tabla = ttk.Treeview(padre, columns=[c[0] for c in columnas], show="headings",
                         height=7, selectmode="browse")
    for clave, titulo, ancho in columnas:
        tabla.heading(clave, text=titulo)
        tabla.column(clave, width=ancho, anchor="w")
    return tabla


class PantallaConsultas(ttk.Frame):
    def __init__(self, master, casos, usuario):
        super().__init__(master, padding=10)
        self._casos, self._usuario = casos, usuario

        filtro = ttk.Frame(self)
        filtro.pack(fill="x")
        hoy = date.today().isoformat()
        self.var_desde, self.var_hasta = tk.StringVar(value=hoy), tk.StringVar(value=hoy)
        ttk.Label(filtro, text="Desde (AAAA-MM-DD):").pack(side="left")
        ttk.Entry(filtro, textvariable=self.var_desde, width=12).pack(side="left", padx=6)
        ttk.Label(filtro, text="Hasta:").pack(side="left")
        ttk.Entry(filtro, textvariable=self.var_hasta, width=12).pack(side="left", padx=6)
        ttk.Button(filtro, text="Consultar", command=self.consultar).pack(side="left", padx=6)
        self.lbl_resumen = ttk.Label(filtro, text="", font=("Segoe UI", 11, "bold"))
        self.lbl_resumen.pack(side="right")

        ttk.Label(self, text="Ventas").pack(anchor="w", pady=(10, 0))
        self.tabla_ventas = _crear_tabla(self, (
            ("venta", "Venta N.º", 80), ("pedido", "Pedido N.º", 80), ("fecha", "Fecha y hora", 150),
            ("modalidad", "Modalidad", 110), ("medio", "Medio de pago", 110),
            ("total", "Total (S/)", 90), ("cajero", "Cajero", 160)))
        self.tabla_ventas.pack(fill="both", expand=True)

        ttk.Label(self, text="Pedidos").pack(anchor="w", pady=(10, 0))
        self.tabla_pedidos = _crear_tabla(self, (
            ("pedido", "Pedido N.º", 80), ("fecha", "Fecha y hora", 150), ("modalidad", "Modalidad", 110),
            ("estado", "Estado", 120), ("total", "Total (S/)", 90)))
        self.tabla_pedidos.pack(fill="both", expand=True)

    def al_mostrar(self):
        self.consultar()

    def consultar(self):
        try:
            desde, hasta = leer_fecha(self.var_desde.get()), leer_fecha(self.var_hasta.get())
            pedidos, ventas = self._casos.consultas.por_fechas(self._usuario, desde, hasta)
        except Exception as error:
            mostrar_error(error, self)
            return
        vaciar(self.tabla_ventas)
        vaciar(self.tabla_pedidos)
        total = Decimal("0.00")
        for v in ventas:
            total += v.total
            self.tabla_ventas.insert("", "end", values=(
                v.id_venta, v.id_pedido, v.fecha_hora.strftime("%Y-%m-%d %H:%M"),
                v.modalidad.value, v.medio_pago.value, f"{v.total:.2f}", v.cajero))
        for p in pedidos:
            self.tabla_pedidos.insert("", "end", values=(
                p.id_pedido, p.fecha_hora.strftime("%Y-%m-%d %H:%M"), p.modalidad.value,
                p.estado.value, f"{p.total:.2f}"))
        self.lbl_resumen.config(text=f"{len(ventas)} venta(s) · Total vendido: S/ {total:.2f}")
