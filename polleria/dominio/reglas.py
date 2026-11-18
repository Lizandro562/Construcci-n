"""Reglas de negocio que no necesitan base de datos ni ventanas."""
from decimal import Decimal, InvalidOperation

from .entidades import Cliente, Estado, Modalidad
from .errores import ErrorDeNegocio

TRANSICIONES = {                               # RN-06
    Estado.PENDIENTE: {Estado.EN_PREPARACION, Estado.CANCELADO},
    Estado.EN_PREPARACION: {Estado.LISTO, Estado.CANCELADO},
    Estado.LISTO: {Estado.CANCELADO},
    Estado.CANCELADO: set(),
}


def validar_transicion(origen: Estado, destino: Estado) -> None:
    if destino not in TRANSICIONES[origen]:
        raise ErrorDeNegocio(
            "RN-06", f"No se puede pasar de {origen.value} a {destino.value}.")


def convertir_precio(valor) -> Decimal:        # HU-03: precio mayor que cero
    try:
        precio = Decimal(str(valor).strip().replace(",", "."))
    except InvalidOperation:
        raise ErrorDeNegocio("HU-03", "El precio debe ser un número.")
    if not precio.is_finite() or precio <= 0:
        raise ErrorDeNegocio("HU-03", "El precio debe ser mayor que cero.")
    return precio.quantize(Decimal("0.01"))


def validar_cantidad(valor) -> int:            # RN-02: entero positivo
    try:
        texto = str(valor).strip()
        cantidad = int(texto)
        if str(cantidad) != texto.lstrip("+"):
            raise ValueError
    except ValueError:
        raise ErrorDeNegocio("RN-02", "La cantidad debe ser un número entero.")
    if cantidad <= 0:
        raise ErrorDeNegocio("RN-02", "La cantidad debe ser mayor que cero.")
    return cantidad


def validar_texto_obligatorio(valor, nombre_campo: str, codigo: str) -> str:
    texto = (valor or "").strip()
    if not texto:
        raise ErrorDeNegocio(codigo, f"El campo «{nombre_campo}» es obligatorio.")
    return texto


def validar_delivery(modalidad: Modalidad, cliente, direccion) -> None:   # RN-10 / RF-11
    if modalidad != Modalidad.DELIVERY:
        return
    if cliente is None or not (cliente.telefono or "").strip():
        raise ErrorDeNegocio("RN-10", "Un pedido delivery requiere cliente con teléfono.")
    if not (direccion or "").strip():
        raise ErrorDeNegocio("RN-10", "Un pedido delivery requiere dirección.")
