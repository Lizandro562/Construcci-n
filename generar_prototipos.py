"""Genera las capturas de las pantallas terminadas (prototipos del informe).

Uso:  python generar_prototipos.py
No necesita PostgreSQL: usa datos ficticios en memoria y recorre el caso del Anexo B
(1 cuarto de pollo + 2 gaseosas = S/ 28,00) con cada rol.
Las imágenes quedan en capturas/prototipos/. Mientras corre, aparecen ventanas: no las mueva.
"""
import os
import time
import tkinter as tk
from tkinter import messagebox

RAIZ = os.path.dirname(os.path.abspath(__file__))
CARPETA = os.path.join(RAIZ, "capturas", "prototipos")


def _activar_dpi_windows() -> None:
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


def main() -> None:
    os.chdir(RAIZ)
    _activar_dpi_windows()
    from PIL import ImageGrab
    from polleria.dominio.entidades import Estado
    from polleria.inicio import crear_casos_de_uso
    from polleria.presentacion.app import App

    messagebox.showinfo = messagebox.showwarning = messagebox.showerror = lambda *a, **k: None
    os.makedirs(CARPETA, exist_ok=True)
    casos = crear_casos_de_uso("memoria")
    app = App(casos)
    app.geometry("1180x700+30+30")
    app.attributes("-topmost", True)
    app.protocol("WM_DELETE_WINDOW", lambda: None)   # ignora cierres accidentales mientras captura

    def esperar(segundos=0.4):
        fin = time.time() + segundos
        while time.time() < fin:
            app.update()
            time.sleep(0.02)

    def capturar(nombre):
        esperar(0.5)
        x, y = app.winfo_rootx(), app.winfo_rooty()
        caja = (x, y, x + app.winfo_width(), y + app.winfo_height())
        ruta = os.path.join(CARPETA, nombre + ".png")
        ImageGrab.grab(bbox=caja).save(ruta)
        print("guardada", os.path.relpath(ruta, RAIZ))

    def entrar(usuario):
        app.mostrar_login()
        esperar(0.2)
        login = app._contenido
        login.var_login.set(usuario)
        login.var_password.set("Demo123!")
        login.ingresar()
        esperar(0.9)
        return app._contenido

    def pestana(principal, indice):
        principal._notebook.select(indice)
        esperar(0.4)
        return principal._notebook.nametowidget(principal._notebook.select())

    esperar(0.5)
    capturar("01_login")

    # Atención: nuevo pedido (Anexo B)
    nuevo = pestana(entrar("atencion"), 0)
    codigos = [t.split(" · ")[0] for t in nuevo.combo_producto["values"]]
    nuevo.combo_producto.current(codigos.index("POL-001"))
    nuevo.var_cantidad.set("1")
    nuevo.agregar_item()
    nuevo.combo_producto.current(codigos.index("BEB-001"))
    nuevo.var_cantidad.set("2")
    nuevo.agregar_item()
    capturar("03_nuevo_pedido")
    nuevo.registrar_pedido()

    # Cocina: pedido pendiente, luego en preparación y listo
    cocina_principal = entrar("cocina")
    cocina = pestana(cocina_principal, 0)
    capturar("04_cocina")
    id_pedido = int(cocina.tabla.get_children()[0])
    cocina.tabla.selection_set(str(id_pedido))
    cocina.cambiar(Estado.EN_PREPARACION)
    cocina.tabla.selection_set(str(id_pedido))
    cocina.cambiar(Estado.LISTO)

    # Caja: cobro
    cobro = pestana(entrar("caja"), 0)
    cobro.tabla.selection_set(cobro.tabla.get_children()[0])
    capturar("05_cobro")
    cobro.cobrar()

    # Administrador: productos, consultas y pruebas
    admin = entrar("admin")
    pestana(admin, 0)
    capturar("02_productos")
    cuentas = pestana(admin, 1)
    cuentas.var_nombre.set("María López")
    cuentas.var_login.set("mlopez")
    cuentas.var_password.set("mlopez2026")
    cuentas.crear()
    cuentas.tabla.selection_set(cuentas.tabla.get_children()[-1])
    capturar("08_cuentas")
    pestana(admin, 2)
    capturar("06_consultas")
    pruebas = pestana(admin, 3)
    pruebas.ejecutar()
    capturar("07_pruebas")

    app.destroy()
    print("Listo: prototipos en", CARPETA)


if __name__ == "__main__":
    main()
