import tkinter as tk
from tkinter import messagebox, ttk

from polleria.dominio.entidades import MedioPago
from .mensajes import mostrar_error, vaciar


class PantallaCobro(ttk.Frame):
    def __init__(self, master, casos, usuario):
        super().__init__(master, padding=10)
        self._casos, self._usuario = casos, usuario
        self._totales = {}

        ttk.Label(self, text="Pedidos listos para cobrar", font=("Segoe UI", 11, "bold")).pack(anchor="w")
        columnas = (("pedido", "N.º", 70), ("hora", "Hora", 80), ("modalidad", "Modalidad", 120),
                    ("productos", "Productos", 430), ("total", "Total (S/)", 100))
        self.tabla = ttk.Treeview(self, columns=[c[0] for c in columnas], show="headings",
                                  height=12, selectmode="browse")
        for clave, titulo, ancho in columnas:
            self.tabla.heading(clave, text=titulo)
            self.tabla.column(clave, width=ancho, anchor="w")
        self.tabla.pack(fill="both", expand=True, pady=6)
        self.tabla.bind("<<TreeviewSelect>>", self._al_seleccionar)

        pie = ttk.LabelFrame(self, text=" Cobro ", padding=10)
        pie.pack(fill="x")
        self.lbl_total = ttk.Label(pie, text="Total a cobrar: S/ 0.00", font=("Segoe UI", 14, "bold"))
        self.lbl_total.pack(side="left")
        ttk.Button(pie, text="Registrar cobro", command=self.cobrar).pack(side="right")
        self.var_medio = tk.StringVar(value=MedioPago.EFECTIVO.value)
        ttk.Combobox(pie, textvariable=self.var_medio, state="readonly", width=12,
                     values=[m.value for m in MedioPago]).pack(side="right", padx=8)
        ttk.Label(pie, text="Medio de pago:").pack(side="right")

    def al_mostrar(self):
        self.cargar()

    def cargar(self):
        try:
            pedidos = self._casos.consultas.por_cobrar(self._usuario)
        except Exception as error:
            mostrar_error(error, self)
            return
        vaciar(self.tabla)
        self._totales = {}
        for p in pedidos:
            self._totales[p.id_pedido] = p.total
            resumen = ", ".join(f"{d.cantidad} × {d.nombre_producto}" for d in p.detalles)
            self.tabla.insert("", "end", iid=str(p.id_pedido), values=(
                p.id_pedido, p.fecha_hora.strftime("%H:%M"), p.modalidad.value, resumen, f"{p.total:.2f}"))
        self.lbl_total.config(text="Total a cobrar: S/ 0.00")

    def _al_seleccionar(self, _evento):
        seleccion = self.tabla.selection()
        if seleccion:
            self.lbl_total.config(text=f"Total a cobrar: S/ {self._totales[int(seleccion[0])]:.2f}")

    def cobrar(self):
        seleccion = self.tabla.selection()
        if not seleccion:
            messagebox.showinfo("Seleccione un pedido", "Elija el pedido que va a cobrar.", parent=self)
            return
        id_pedido = int(seleccion[0])
        try:
            venta = self._casos.cobrar.ejecutar(
                self._usuario, id_pedido, MedioPago(self.var_medio.get()))
        except Exception as error:
            mostrar_error(error, self)
            self.cargar()                   # por si otro usuario ya lo cobró o canceló
            return
        messagebox.showinfo("Cobro registrado",
                            f"Venta N.º {venta.id_venta} registrada\n"
                            f"Pedido {id_pedido} · S/ {self._totales[id_pedido]:.2f} · {venta.medio_pago.value}",
                            parent=self)
        self.cargar()
