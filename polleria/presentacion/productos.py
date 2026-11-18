import tkinter as tk
from tkinter import messagebox, ttk

from .mensajes import mostrar_error, vaciar

CATEGORIAS = ["POLLO", "ACOMPANAMIENTO", "BEBIDA"]      # SUPUESTO


class PantallaProductos(ttk.Frame):
    def __init__(self, master, casos, usuario):
        super().__init__(master, padding=10)
        self._casos, self._usuario = casos, usuario
        self._id_seleccionado = None

        # --- tabla ---
        columnas = (("codigo", "Código", 90), ("nombre", "Nombre", 260),
                    ("categoria", "Categoría", 130), ("precio", "Precio (S/)", 90),
                    ("activo", "Activo", 70))
        self.tabla = ttk.Treeview(self, columns=[c[0] for c in columnas], show="headings",
                                  height=12, selectmode="browse")
        for clave, titulo, ancho in columnas:
            self.tabla.heading(clave, text=titulo)
            self.tabla.column(clave, width=ancho, anchor="w")
        self.tabla.pack(fill="both", expand=True)
        self.tabla.bind("<<TreeviewSelect>>", self._al_seleccionar)

        # --- formulario ---
        form = ttk.LabelFrame(self, text=" Datos del producto ", padding=10)
        form.pack(fill="x", pady=(10, 0))
        self.var_codigo, self.var_nombre = tk.StringVar(), tk.StringVar()
        self.var_categoria, self.var_precio = tk.StringVar(value=CATEGORIAS[0]), tk.StringVar()

        ttk.Label(form, text="Código:").grid(row=0, column=0, sticky="e", padx=4, pady=4)
        self.entrada_codigo = ttk.Entry(form, textvariable=self.var_codigo, width=14)
        self.entrada_codigo.grid(row=0, column=1, sticky="w")
        ttk.Label(form, text="Nombre:").grid(row=0, column=2, sticky="e", padx=4)
        ttk.Entry(form, textvariable=self.var_nombre, width=34).grid(row=0, column=3, sticky="w")
        ttk.Label(form, text="Categoría:").grid(row=1, column=0, sticky="e", padx=4, pady=4)
        ttk.Combobox(form, textvariable=self.var_categoria, values=CATEGORIAS,
                     state="readonly", width=18).grid(row=1, column=1, sticky="w")
        ttk.Label(form, text="Precio (S/):").grid(row=1, column=2, sticky="e", padx=4)
        ttk.Entry(form, textvariable=self.var_precio, width=12).grid(row=1, column=3, sticky="w")

        botones = ttk.Frame(form)
        botones.grid(row=2, column=0, columnspan=4, pady=(10, 0), sticky="w")
        ttk.Button(botones, text="Registrar nuevo", command=self.registrar).pack(side="left", padx=4)
        ttk.Button(botones, text="Guardar cambios", command=self.guardar_cambios).pack(side="left", padx=4)
        ttk.Button(botones, text="Desactivar", command=self.desactivar).pack(side="left", padx=4)
        ttk.Button(botones, text="Limpiar", command=self.limpiar).pack(side="left", padx=4)

    # ---------- ciclo de vida ----------
    def al_mostrar(self):
        self.cargar()

    def cargar(self):
        try:
            productos = self._casos.productos.listar(self._usuario, solo_activos=False)
        except Exception as error:
            mostrar_error(error, self)
            return
        vaciar(self.tabla)
        for p in productos:
            self.tabla.insert("", "end", iid=str(p.id_producto), values=(
                p.codigo, p.nombre, p.categoria, f"{p.precio:.2f}", "Sí" if p.activo else "No"))

    # ---------- eventos ----------
    def _al_seleccionar(self, _evento):
        seleccion = self.tabla.selection()
        if not seleccion:
            return
        codigo, nombre, categoria, precio, _activo = self.tabla.item(seleccion[0], "values")
        self._id_seleccionado = int(seleccion[0])
        self.var_codigo.set(codigo)
        self.var_nombre.set(nombre)
        self.var_categoria.set(categoria)
        self.var_precio.set(precio)
        self.entrada_codigo.state(["disabled"])        # SUPUESTO: el código no se edita

    def limpiar(self):
        self._id_seleccionado = None
        for var in (self.var_codigo, self.var_nombre, self.var_precio):
            var.set("")
        self.var_categoria.set(CATEGORIAS[0])
        self.entrada_codigo.state(["!disabled"])
        self.tabla.selection_remove(self.tabla.selection())

    def registrar(self):
        try:
            self._casos.productos.registrar(
                self._usuario, self.var_codigo.get(), self.var_nombre.get(),
                self.var_categoria.get(), self.var_precio.get())
        except Exception as error:
            mostrar_error(error, self)
            return
        self.limpiar()
        self.cargar()

    def guardar_cambios(self):
        if self._id_seleccionado is None:
            messagebox.showinfo("Seleccione un producto", "Elija una fila de la tabla para editarla.",
                                parent=self)
            return
        try:
            self._casos.productos.editar(
                self._usuario, self._id_seleccionado, self.var_nombre.get(),
                self.var_categoria.get(), self.var_precio.get())
        except Exception as error:
            mostrar_error(error, self)
            return
        self.limpiar()
        self.cargar()

    def desactivar(self):
        if self._id_seleccionado is None:
            messagebox.showinfo("Seleccione un producto", "Elija una fila de la tabla.", parent=self)
            return
        if not messagebox.askyesno("Desactivar producto",
                                   "El producto dejará de aparecer en pedidos nuevos.\n"
                                   "Los pedidos anteriores conservan sus datos.\n\n¿Desactivar?",
                                   parent=self):
            return
        try:
            self._casos.productos.desactivar(self._usuario, self._id_seleccionado)
        except Exception as error:
            mostrar_error(error, self)
            return
        self.limpiar()
        self.cargar()
