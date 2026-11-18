import tkinter as tk
from tkinter import ttk

from polleria.casos_uso.permisos import Permiso, tiene_permiso
from .cobro import PantallaCobro
from .cocina import PantallaCocina
from .consultas import PantallaConsultas
from .login import PantallaLogin
from .nuevo_pedido import PantallaNuevoPedido
from .productos import PantallaProductos
from .pruebas import PantallaPruebas

# (permiso necesario, título de la pestaña, clase de pantalla)
PESTANAS = [
    (Permiso.GESTIONAR_PRODUCTOS, "Productos", PantallaProductos),
    (Permiso.CREAR_PEDIDO, "Nuevo pedido", PantallaNuevoPedido),
    (Permiso.VER_COCINA, "Cocina", PantallaCocina),
    (Permiso.COBRAR, "Cobro", PantallaCobro),
    (Permiso.CONSULTAR, "Consultas", PantallaConsultas),
    (Permiso.EJECUTAR_PRUEBAS, "Pruebas", PantallaPruebas),
]


class PantallaPrincipal(ttk.Frame):
    """Cabecera con usuario + botón Cerrar sesión (HU-05) y pestañas según el rol."""

    def __init__(self, master, casos, usuario, al_cerrar_sesion):
        super().__init__(master)
        cabecera = ttk.Frame(self, padding=(10, 6))
        cabecera.pack(fill="x")
        ttk.Label(cabecera, text=f"{usuario.nombre}  ·  rol: {usuario.rol.value}",
                  font=("Segoe UI", 10, "bold")).pack(side="left")
        ttk.Button(cabecera, text="Cerrar sesión", command=al_cerrar_sesion).pack(side="right")

        self._notebook = ttk.Notebook(self)
        self._notebook.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        for permiso, titulo, clase in PESTANAS:
            if tiene_permiso(usuario, permiso):       # solo comodidad visual: los casos de uso validan
                self._notebook.add(clase(self._notebook, casos, usuario), text=titulo)
        self._notebook.bind("<<NotebookTabChanged>>", self._al_cambiar_pestana)
        self.after(50, self._al_cambiar_pestana)

    def _al_cambiar_pestana(self, _evento=None):
        actual = self._notebook.select()
        if actual:
            pantalla = self._notebook.nametowidget(actual)
            if hasattr(pantalla, "al_mostrar"):
                pantalla.al_mostrar()


class App(tk.Tk):
    def __init__(self, casos):
        super().__init__()
        self.title("Pollería · Pedidos y ventas")
        self.geometry("1020x640")
        self.minsize(900, 560)
        self.casos = casos
        self._contenido = None
        self.bind("<F12>", lambda _e: self.capturar("pantalla"))   # Paso 7
        self.mostrar_login()

    def _reemplazar(self, frame):
        if self._contenido is not None:
            self._contenido.destroy()
        self._contenido = frame
        frame.pack(fill="both", expand=True)

    def mostrar_login(self):
        self._reemplazar(PantallaLogin(self, self.casos, self._al_iniciar_sesion))

    def _al_iniciar_sesion(self, usuario):
        self._reemplazar(PantallaPrincipal(self, self.casos, usuario, self.mostrar_login))

    def capturar(self, nombre: str) -> None:
        """Paso 7: guarda una imagen de la ventana en capturas/<nombre>.png."""
        from .capturas import capturar_ventana
        capturar_ventana(self, nombre)
