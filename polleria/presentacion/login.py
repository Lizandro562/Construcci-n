import tkinter as tk
from tkinter import ttk

from .mensajes import mostrar_error


class PantallaLogin(ttk.Frame):
    def __init__(self, master, casos, al_exito):
        super().__init__(master)
        self._casos = casos
        self._al_exito = al_exito

        caja = ttk.LabelFrame(self, text=" Iniciar sesión ", padding=24)
        caja.place(relx=0.5, rely=0.42, anchor="center")

        ttk.Label(caja, text="Usuario:").grid(row=0, column=0, sticky="e", padx=6, pady=6)
        self.var_login = tk.StringVar()
        self.entrada_login = ttk.Entry(caja, textvariable=self.var_login, width=28)
        self.entrada_login.grid(row=0, column=1, pady=6)

        ttk.Label(caja, text="Contraseña:").grid(row=1, column=0, sticky="e", padx=6, pady=6)
        self.var_password = tk.StringVar()
        self.entrada_password = ttk.Entry(caja, textvariable=self.var_password, show="*", width=28)
        self.entrada_password.grid(row=1, column=1, pady=6)

        ttk.Button(caja, text="Ingresar", command=self.ingresar).grid(
            row=2, column=0, columnspan=2, pady=(14, 0))

        self.entrada_login.bind("<Return>", lambda _e: self.entrada_password.focus())
        self.entrada_password.bind("<Return>", lambda _e: self.ingresar())
        self.entrada_login.focus()

    def ingresar(self):
        try:
            usuario = self._casos.iniciar_sesion.ejecutar(
                self.var_login.get(), self.var_password.get())
        except Exception as error:
            mostrar_error(error, self)
            self.var_password.set("")          # CP-01: no deja la contraseña escrita
            self.entrada_password.focus()
            return
        self._al_exito(usuario)
