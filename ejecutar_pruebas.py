"""Abre una ventana que ejecuta las pruebas automáticas (Tablas 17 y 18 del informe).

Uso:  python ejecutar_pruebas.py
- PU (tests/test_casos_uso.py): en memoria, sin ventanas ni base de datos.
- PS (tests/test_sistema.py): sobre la base de PRUEBA de PostgreSQL (PGDATABASE_PRUEBA en .env,
  por defecto «polleria_prueba»). Si no hay conexión, aparecen como «Omitida».
Tecla F12: guarda una captura de la ventana en la carpeta capturas/ (evidencia del informe).
"""
import os
import tkinter as tk


def _activar_dpi_windows() -> None:
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


def main() -> None:
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    _activar_dpi_windows()
    from polleria.inicio import crear_casos_de_uso
    from polleria.presentacion.capturas import capturar_ventana
    from polleria.presentacion.pruebas import PantallaPruebas
    from polleria.presentacion.tema import aplicar_tema

    casos = crear_casos_de_uso("memoria")
    administrador = casos.iniciar_sesion.ejecutar("admin", "Demo123!")   # usuario ficticio de demostración

    ventana = tk.Tk()
    aplicar_tema(ventana)
    ventana.title("Pollería · Ejecución de pruebas automáticas")
    ventana.geometry("1300x620")
    pantalla = PantallaPruebas(ventana, casos, administrador)
    pantalla.pack(fill="both", expand=True)
    ventana.bind("<F12>", lambda _e: capturar_ventana(ventana, "pruebas"))
    ventana.after(300, pantalla.ejecutar)      # ejecuta al abrir
    ventana.mainloop()


if __name__ == "__main__":
    main()
