"""Paso 6: convierte errores del sistema en avisos claros (RNF-03)."""
import logging
import tkinter as tk
from datetime import date, datetime
from tkinter import messagebox

from polleria.dominio.errores import ErrorDeNegocio, PermisoDenegadoError

# Qué hacer para corregir cada error. Clave = código del informe.
AYUDA = {
    "HU-01": "Revise que su usuario y contraseña estén bien escritos.",
    "HU-03": "Corrija el dato indicado y vuelva a guardar.",
    "HU-06": "Escriba nombre y teléfono del cliente.",
    "RN-02": "Revise que haya al menos un producto y cantidades enteras mayores que cero.",
    "RN-03": "Elija otro producto o pida al administrador que lo active.",
    "RN-06": "Siga el orden: Pendiente → En preparación → Listo.",
    "RN-07": "Un pedido cancelado no se cobra. Registre un pedido nuevo si es necesario.",
    "RN-08": "Consulte la venta ya registrada en la pestaña Consultas.",
    "RN-09": "Los pedidos cobrados no se pueden cambiar en esta versión.",
    "RN-10": "Para delivery elija o registre un cliente con teléfono y escriba la dirección.",
    "RF-08": "Escriba el motivo y confirme otra vez.",
    "RF-09": "Pida a cocina que marque el pedido como Listo antes de cobrarlo.",
    "RF-10": "Use el formato AAAA-MM-DD y verifique que «desde» no sea posterior a «hasta».",
    "FECHA": "Use el formato AAAA-MM-DD, por ejemplo 2026-11-17.",
    "PERMISO": "Pida a un administrador que revise su rol.",
}


def mostrar_error(error: Exception, padre: tk.Misc = None) -> None:
    """Muestra el error al usuario. Errores esperados (reglas) = aviso; otros = error genérico."""
    if isinstance(error, PermisoDenegadoError):
        messagebox.showwarning("Operación no permitida", f"{error.mensaje}\n\n{AYUDA['PERMISO']}",
                               parent=padre)
    elif isinstance(error, ErrorDeNegocio):
        texto = error.mensaje
        ayuda = AYUDA.get(error.codigo)
        if ayuda:
            texto += f"\n\n{ayuda}"
        messagebox.showwarning(f"No se pudo completar ({error.codigo})", texto, parent=padre)
    else:
        logging.exception("Error inesperado", exc_info=error)
        messagebox.showerror(
            "Error inesperado",
            "Ocurrió un problema interno. Intente de nuevo; si continúa, avise al administrador.\n"
            "El detalle técnico quedó en polleria.log.", parent=padre)


def leer_fecha(texto: str) -> date:
    """Convierte 'AAAA-MM-DD' en fecha o lanza un ErrorDeNegocio entendible."""
    try:
        return datetime.strptime((texto or "").strip(), "%Y-%m-%d").date()
    except ValueError:
        raise ErrorDeNegocio("FECHA", f"«{texto}» no es una fecha válida.")


def vaciar(tabla) -> None:
    """Borra todas las filas de un Treeview."""
    tabla.delete(*tabla.get_children())
