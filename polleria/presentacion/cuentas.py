import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from polleria.dominio.entidades import Rol
from . import tema
from .mensajes import mostrar_error, vaciar

NOMBRE_ROL = {Rol.ADMINISTRADOR: "Administrador", Rol.ATENCION: "Atención",
              Rol.COCINA: "Cocina", Rol.CAJA: "Caja"}
ROL_POR_NOMBRE = {nombre: rol for rol, nombre in NOMBRE_ROL.items()}


class PantallaCuentas(ttk.Frame):
    """HU-02 / RF-02: el Administrador crea cuentas de empleados y les asigna un rol."""

    def __init__(self, master, casos, usuario):
        super().__init__(master, padding=10)
        self._casos, self._usuario = casos, usuario
        self._cuentas = {}

        columnas = (("login", "Usuario", 150), ("nombre", "Nombre completo", 300),
                    ("rol", "Rol", 140), ("estado", "Estado", 110))
        self.tabla = ttk.Treeview(self, columns=[c[0] for c in columnas], show="headings",
                                  height=6, selectmode="browse")
        for clave, titulo, ancho in columnas:
            self.tabla.heading(clave, text=titulo)
            self.tabla.column(clave, width=ancho, anchor="w")
        self.tabla.tag_configure("inactiva", foreground="#9AA0A6")
        self.tabla.pack(fill="both", expand=True)

        nueva = ttk.LabelFrame(self, text=" Nueva cuenta de empleado ", padding=10)
        nueva.pack(fill="x", pady=(10, 0))
        self.var_nombre, self.var_login = tk.StringVar(), tk.StringVar()
        self.var_password = tk.StringVar()
        self.var_rol = tk.StringVar(value=NOMBRE_ROL[Rol.ATENCION])

        ttk.Label(nueva, text="Nombre completo:").grid(row=0, column=0, sticky="e", padx=4, pady=4)
        ttk.Entry(nueva, textvariable=self.var_nombre, width=34).grid(row=0, column=1, sticky="w")
        ttk.Label(nueva, text="Usuario:").grid(row=0, column=2, sticky="e", padx=4)
        ttk.Entry(nueva, textvariable=self.var_login, width=20).grid(row=0, column=3, sticky="w")
        ttk.Label(nueva, text="Contraseña:").grid(row=1, column=0, sticky="e", padx=4, pady=4)
        ttk.Entry(nueva, textvariable=self.var_password, width=34, show="•").grid(row=1, column=1, sticky="w")
        ttk.Label(nueva, text="Rol:").grid(row=1, column=2, sticky="e", padx=4)
        ttk.Combobox(nueva, textvariable=self.var_rol, state="readonly", width=18,
                     values=list(NOMBRE_ROL.values())).grid(row=1, column=3, sticky="w")
        botones = ttk.Frame(nueva)
        botones.grid(row=2, column=0, columnspan=4, sticky="w", pady=(8, 0))
        ttk.Button(botones, text="Crear cuenta", style="Acento.TButton", command=self.crear).pack(
            side="left", padx=(4, 8))
        ttk.Button(botones, text="Limpiar", command=self.limpiar).pack(side="left")

        acciones = ttk.LabelFrame(self, text=" Cuenta seleccionada ", padding=10)
        acciones.pack(fill="x", pady=(10, 0))
        ttk.Button(acciones, text="Activar / Desactivar", command=self.alternar_estado).pack(
            side="left", padx=4)
        ttk.Button(acciones, text="Cambiar rol (usa el rol de arriba)", command=self.cambiar_rol).pack(
            side="left", padx=4)
        ttk.Button(acciones, text="Restablecer contraseña…", command=self.restablecer).pack(
            side="left", padx=4)

    # ---------- ciclo de vida ----------
    def al_mostrar(self):
        self.cargar()

    def cargar(self):
        try:
            cuentas = self._casos.cuentas.listar(self._usuario)
        except Exception as error:
            mostrar_error(error, self)
            return
        vaciar(self.tabla)
        self._cuentas = {c.id_usuario: c for c in cuentas}
        for c in cuentas:
            self.tabla.insert("", "end", iid=str(c.id_usuario), tags=("" if c.activo else "inactiva",),
                              values=(c.login, c.nombre, NOMBRE_ROL[c.rol],
                                      "Activa" if c.activo else "Inactiva"))

    # ---------- acciones ----------
    def limpiar(self):
        for var in (self.var_nombre, self.var_login, self.var_password):
            var.set("")
        self.var_rol.set(NOMBRE_ROL[Rol.ATENCION])

    def crear(self):
        try:
            cuenta = self._casos.cuentas.crear(
                self._usuario, self.var_nombre.get(), self.var_login.get(), self.var_password.get(),
                ROL_POR_NOMBRE[self.var_rol.get()])
        except Exception as error:
            mostrar_error(error, self)
            return
        messagebox.showinfo("Cuenta creada",
                            f"Cuenta «{cuenta.login}» creada con el rol {NOMBRE_ROL[cuenta.rol]}.\n"
                            "Entregue el usuario y la contraseña al empleado.", parent=self)
        self.limpiar()
        self.cargar()

    def _elegida(self):
        seleccion = self.tabla.selection()
        if not seleccion:
            messagebox.showinfo("Seleccione una cuenta", "Elija una cuenta de la tabla.", parent=self)
            return None
        return int(seleccion[0])

    def _ejecutar(self, accion):
        try:
            accion()
        except Exception as error:
            mostrar_error(error, self)
            return
        self.cargar()

    def alternar_estado(self):
        id_usuario = self._elegida()
        if id_usuario is not None:
            actual = self._cuentas[id_usuario]
            self._ejecutar(lambda: self._casos.cuentas.cambiar_estado(
                self._usuario, id_usuario, not actual.activo))

    def cambiar_rol(self):
        id_usuario = self._elegida()
        if id_usuario is not None:
            self._ejecutar(lambda: self._casos.cuentas.cambiar_rol(
                self._usuario, id_usuario, ROL_POR_NOMBRE[self.var_rol.get()]))

    def restablecer(self):
        id_usuario = self._elegida()
        if id_usuario is None:
            return
        nueva = simpledialog.askstring(
            "Restablecer contraseña", f"Nueva contraseña para «{self._cuentas[id_usuario].login}»:",
            show="•", parent=self)
        if nueva is None:
            return
        self._ejecutar(lambda: self._casos.cuentas.restablecer_password(self._usuario, id_usuario, nueva))
