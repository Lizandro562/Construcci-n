import tkinter as tk
from tkinter import ttk

from polleria.casos_uso.permisos import Permiso, tiene_permiso
from .cobro import PantallaCobro
from .cocina import PantallaCocina
from .consultas import PantallaConsultas
from .cuentas import PantallaCuentas
from .login import MODULOS, PantallaLogin
from .nuevo_pedido import PantallaNuevoPedido
from .productos import PantallaProductos
from .pruebas import PantallaPruebas
from . import tema

# (permiso necesario, título de la pestaña, clase de pantalla)
PESTANAS = [
    (Permiso.GESTIONAR_PRODUCTOS, "Productos", PantallaProductos),
    (Permiso.GESTIONAR_CUENTAS, "Cuentas", PantallaCuentas),
    (Permiso.CREAR_PEDIDO, "Nuevo pedido", PantallaNuevoPedido),
    (Permiso.VER_COCINA, "Cocina", PantallaCocina),
    (Permiso.COBRAR, "Cobro", PantallaCobro),
    (Permiso.CONSULTAR, "Consultas", PantallaConsultas),
    (Permiso.EJECUTAR_PRUEBAS, "Pruebas", PantallaPruebas),
]


class PantallaPrincipal(ttk.Frame):
    """Cabecera con usuario + botón Cerrar sesión (HU-05) y pestañas según el rol."""

    def __init__(self, master, casos, usuario, al_cerrar_sesion, modulo_inicial=None):
        super().__init__(master)
        cabecera = tk.Frame(self, background=tema.SUPERFICIE_OSCURA, padx=18, pady=10)
        cabecera.pack(fill="x")
        tk.Label(cabecera, text="🍗  BRASA & POLLO", font=(tema.FUENTE, 15, "bold"),
                 background=tema.SUPERFICIE_OSCURA, foreground="#FFFFFF").pack(side="left")
        ttk.Button(cabecera, text="Cerrar sesión", command=al_cerrar_sesion).pack(side="right")
        tk.Label(cabecera, text=usuario.rol.value, font=(tema.FUENTE, 9, "bold"),
                 background=tema.ACENTO, foreground="#FFFFFF", padx=10, pady=3).pack(
            side="right", padx=(0, 14))
        tk.Label(cabecera, text=usuario.nombre, font=(tema.FUENTE, 10),
                 background=tema.SUPERFICIE_OSCURA, foreground="#FFE8D9").pack(side="right", padx=(0, 10))

        self._notebook = ttk.Notebook(self)
        self._notebook.pack(fill="both", expand=True, padx=10, pady=(4, 10))
        for permiso, titulo, clase in PESTANAS:
            if tiene_permiso(usuario, permiso):       # solo comodidad visual: los casos de uso validan
                self._notebook.add(clase(self._notebook, casos, usuario), text=titulo)
        for pestana in self._notebook.tabs():       # abre primero el módulo elegido en el login
            if self._notebook.tab(pestana, "text") == modulo_inicial:
                self._notebook.select(pestana)
        self._notebook.bind("<<NotebookTabChanged>>", self._al_cambiar_pestana)
        self.after(50, self._al_cambiar_pestana)

    def _al_cambiar_pestana(self, _evento=None):
        try:
            actual = self._notebook.select()
            if actual:
                pantalla = self._notebook.nametowidget(actual)
                if hasattr(pantalla, "al_mostrar"):
                    pantalla.al_mostrar()
        except tk.TclError:      # la pantalla se cerró (cierre de sesión) antes de este aviso
            pass


class App(tk.Tk):
    def __init__(self, casos):
        super().__init__()
        self.title("Brasa & Pollo · Pedidos y ventas")
        self.geometry("1100x680")
        self.minsize(980, 680)
        tema.aplicar_tema(self)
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

    def _al_iniciar_sesion(self, usuario, modulo=None):
        destino = next((pestana for nombre, pestana in MODULOS if nombre == modulo), None)
        self._reemplazar(PantallaPrincipal(self, self.casos, usuario, self.mostrar_login, destino))

    def capturar(self, nombre: str) -> None:
        """Paso 7: guarda una imagen de la ventana en capturas/<nombre>.png."""
        from .capturas import capturar_ventana
        capturar_ventana(self, nombre)
