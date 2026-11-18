"""Punto de entrada. Uso:  python main.py            (PostgreSQL)
                           python main.py --memoria  (datos de prueba, sin base de datos)"""
import logging
import os
import sys
import tkinter as tk
from tkinter import messagebox


def _activar_dpi_windows() -> None:
    """Evita ventanas borrosas y capturas desplazadas en pantallas con escala > 100 %."""
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


def _aviso(titulo: str, mensaje: str) -> None:
    raiz = tk.Tk()
    raiz.withdraw()
    messagebox.showerror(titulo, mensaje)
    raiz.destroy()


def main() -> None:
    os.chdir(os.path.dirname(os.path.abspath(__file__)))   # log y capturas junto a main.py
    logging.basicConfig(filename="polleria.log", level=logging.ERROR,
                        format="%(asctime)s %(levelname)s %(message)s")
    _activar_dpi_windows()
    modo = "memoria" if "--memoria" in sys.argv else "pg"
    try:
        from polleria.inicio import crear_casos_de_uso
        casos = crear_casos_de_uso(modo)
    except ImportError as error:
        logging.exception("Falta una librería")
        _aviso("Faltan librerías",
               f"{error}\n\nInstale las dependencias con:\n    pip install -r requirements.txt\n"
               "y use el intérprete del entorno virtual (.venv).")
        return
    except Exception:
        logging.exception("No se pudo iniciar la aplicación")
        _aviso("No se pudo iniciar",
               "No se pudo conectar con la base de datos PostgreSQL.\n\n"
               "Revise que el servicio esté activo y que las variables PGHOST, PGPORT, "
               "PGDATABASE, PGUSER y PGPASSWORD sean correctas.\n"
               "Para probar sin base de datos use:  python main.py --memoria\n"
               "Detalle técnico en polleria.log.")
        return
    from polleria.presentacion.app import App
    App(casos).mainloop()


if __name__ == "__main__":
    main()
