import tkinter as tk
from decimal import Decimal
from tkinter import messagebox, ttk

from polleria.dominio.entidades import Modalidad
from polleria.dominio.reglas import validar_cantidad
from .mensajes import mostrar_error, vaciar


class PantallaNuevoPedido(ttk.Frame):
    def __init__(self, master, casos, usuario):
        super().__init__(master, padding=10)
        self._casos, self._usuario = casos, usuario
        self._productos = []          # productos activos mostrados en el combo
        self._items = []              # líneas del pedido en construcción
        self._cliente = None          # cliente elegido o registrado

        # --- bloque 1: modalidad, cliente, dirección ---
        datos = ttk.LabelFrame(self, text=" Datos del pedido ", padding=10)
        datos.pack(fill="x")
        ttk.Label(datos, text="Modalidad:").grid(row=0, column=0, sticky="e", padx=4, pady=4)
        self.var_modalidad = tk.StringVar(value=Modalidad.LOCAL.value)
        ttk.Combobox(datos, textvariable=self.var_modalidad, state="readonly", width=16,
                     values=[m.value for m in Modalidad]).grid(row=0, column=1, sticky="w")
        ttk.Label(datos, text="Dirección (delivery):").grid(row=0, column=2, sticky="e", padx=4)
        self.var_direccion = tk.StringVar()
        ttk.Entry(datos, textvariable=self.var_direccion, width=40).grid(row=0, column=3, sticky="w")

        ttk.Label(datos, text="Teléfono cliente:").grid(row=1, column=0, sticky="e", padx=4, pady=4)
        self.var_telefono = tk.StringVar()
        ttk.Entry(datos, textvariable=self.var_telefono, width=18).grid(row=1, column=1, sticky="w")
        ttk.Label(datos, text="Nombre cliente:").grid(row=1, column=2, sticky="e", padx=4)
        self.var_nombre = tk.StringVar()
        ttk.Entry(datos, textvariable=self.var_nombre, width=40).grid(row=1, column=3, sticky="w")
        fila_botones = ttk.Frame(datos)
        fila_botones.grid(row=2, column=0, columnspan=4, sticky="w", pady=(6, 0))
        ttk.Button(fila_botones, text="Buscar por teléfono", command=self.buscar_cliente).pack(side="left", padx=4)
        ttk.Button(fila_botones, text="Registrar cliente", command=self.registrar_cliente).pack(side="left", padx=4)
        self.lbl_cliente = ttk.Label(fila_botones, text="Cliente: (ninguno)")
        self.lbl_cliente.pack(side="left", padx=12)

        # --- bloque 2: agregar productos ---
        prod = ttk.LabelFrame(self, text=" Productos ", padding=10)
        prod.pack(fill="both", expand=True, pady=(10, 0))
        barra = ttk.Frame(prod)
        barra.pack(fill="x")
        ttk.Label(barra, text="Producto:").pack(side="left")
        self.combo_producto = ttk.Combobox(barra, state="readonly", width=50)
        self.combo_producto.pack(side="left", padx=6)
        ttk.Label(barra, text="Cantidad:").pack(side="left")
        self.var_cantidad = tk.StringVar(value="1")
        ttk.Spinbox(barra, from_=1, to=99, textvariable=self.var_cantidad, width=5).pack(side="left", padx=6)
        ttk.Button(barra, text="Agregar", command=self.agregar_item).pack(side="left", padx=4)
        ttk.Button(barra, text="Quitar seleccionado", command=self.quitar_item).pack(side="left", padx=4)

        columnas = (("producto", "Producto", 340), ("cantidad", "Cant.", 60),
                    ("precio", "Precio (S/)", 100), ("subtotal", "Subtotal (S/)", 110))
        self.tabla = ttk.Treeview(prod, columns=[c[0] for c in columnas], show="headings",
                                  height=8, selectmode="browse")
        for clave, titulo, ancho in columnas:
            self.tabla.heading(clave, text=titulo)
            self.tabla.column(clave, width=ancho, anchor="w")
        self.tabla.pack(fill="both", expand=True, pady=8)

        pie = ttk.Frame(prod)
        pie.pack(fill="x")
        self.lbl_total = ttk.Label(pie, text="Total: S/ 0.00", font=("Segoe UI", 13, "bold"))
        self.lbl_total.pack(side="left")
        ttk.Button(pie, text="Registrar pedido", command=self.registrar_pedido).pack(side="right")

    # ---------- ciclo de vida ----------
    def al_mostrar(self):
        try:
            self._productos = self._casos.productos.listar(self._usuario, solo_activos=True)  # RN-03
        except Exception as error:
            mostrar_error(error, self)
            return
        self.combo_producto["values"] = [
            f"{p.codigo} · {p.nombre} · S/ {p.precio:.2f}" for p in self._productos]
        if self._productos and self.combo_producto.current() < 0:
            self.combo_producto.current(0)

    # ---------- clientes ----------
    def _fijar_cliente(self, cliente):
        self._cliente = cliente
        self.lbl_cliente.config(
            text=f"Cliente: {cliente.nombre} ({cliente.telefono})" if cliente else "Cliente: (ninguno)")

    def buscar_cliente(self):
        try:
            encontrados = self._casos.clientes.buscar_por_telefono(self._usuario, self.var_telefono.get())
        except Exception as error:
            mostrar_error(error, self)
            return
        if encontrados:
            self._fijar_cliente(encontrados[0])
            self.var_nombre.set(encontrados[0].nombre)
        else:
            self._fijar_cliente(None)
            messagebox.showinfo("Sin resultados",
                                "No hay un cliente con ese teléfono.\nEscriba el nombre y pulse «Registrar cliente».",
                                parent=self)

    def registrar_cliente(self):
        try:
            cliente = self._casos.clientes.registrar(
                self._usuario, self.var_nombre.get(), self.var_telefono.get())
        except Exception as error:
            mostrar_error(error, self)
            return
        self._fijar_cliente(cliente)

    # ---------- detalle ----------
    def agregar_item(self):
        indice = self.combo_producto.current()
        if indice < 0:
            messagebox.showinfo("Elija un producto", "Seleccione un producto de la lista.", parent=self)
            return
        try:
            cantidad = validar_cantidad(self.var_cantidad.get())      # RN-02 (aviso temprano)
        except Exception as error:
            mostrar_error(error, self)
            return
        p = self._productos[indice]
        self._items.append({"id": p.id_producto, "nombre": p.nombre,
                            "cantidad": cantidad, "precio": p.precio})
        self._redibujar()

    def quitar_item(self):
        seleccion = self.tabla.selection()
        if seleccion:
            del self._items[int(seleccion[0])]
            self._redibujar()

    def _redibujar(self):
        vaciar(self.tabla)
        total = Decimal("0.00")
        for i, item in enumerate(self._items):
            subtotal = item["precio"] * item["cantidad"]
            total += subtotal                                          # RN-05 (vista previa)
            self.tabla.insert("", "end", iid=str(i), values=(
                item["nombre"], item["cantidad"], f"{item['precio']:.2f}", f"{subtotal:.2f}"))
        self.lbl_total.config(text=f"Total: S/ {total:.2f}")

    # ---------- registrar ----------
    def registrar_pedido(self):
        try:
            pedido = self._casos.registrar_pedido.ejecutar(
                self._usuario, Modalidad(self.var_modalidad.get()),
                [(i["id"], i["cantidad"]) for i in self._items],
                id_cliente=self._cliente.id_cliente if self._cliente else None,
                direccion=self.var_direccion.get())
        except Exception as error:
            mostrar_error(error, self)
            return
        messagebox.showinfo("Pedido registrado",
                            f"Pedido N.º {pedido.id_pedido} registrado.\nTotal: S/ {pedido.total:.2f}",
                            parent=self)
        self._items.clear()
        self._fijar_cliente(None)
        for var in (self.var_direccion, self.var_telefono, self.var_nombre):
            var.set("")
        self.var_modalidad.set(Modalidad.LOCAL.value)
        self._redibujar()
