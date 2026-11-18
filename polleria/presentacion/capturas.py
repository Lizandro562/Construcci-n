import os
from datetime import datetime
from tkinter import messagebox


def capturar_ventana(ventana, nombre: str, carpeta: str = "capturas") -> str:
    """Guarda una imagen PNG de la ventana. Devuelve la ruta del archivo."""
    from PIL import ImageGrab                       # Pillow; solo se carga al capturar
    ventana.update_idletasks()
    ventana.update()
    x, y = ventana.winfo_rootx(), ventana.winfo_rooty()
    caja = (x, y, x + ventana.winfo_width(), y + ventana.winfo_height())
    os.makedirs(carpeta, exist_ok=True)
    ruta = os.path.join(carpeta, f"{nombre}_{datetime.now():%Y%m%d_%H%M%S}.png")
    ImageGrab.grab(bbox=caja).save(ruta)
    messagebox.showinfo("Captura guardada", ruta, parent=ventana)
    return ruta
