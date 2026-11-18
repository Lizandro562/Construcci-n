from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional


class Rol(str, Enum):
    ADMINISTRADOR = "ADMINISTRADOR"
    ATENCION = "ATENCION"
    COCINA = "COCINA"
    CAJA = "CAJA"


class Modalidad(str, Enum):
    LOCAL = "LOCAL"
    PARA_LLEVAR = "PARA_LLEVAR"
    DELIVERY = "DELIVERY"


class Estado(str, Enum):                       # RN-06
    PENDIENTE = "PENDIENTE"
    EN_PREPARACION = "EN_PREPARACION"
    LISTO = "LISTO"
    CANCELADO = "CANCELADO"


class MedioPago(str, Enum):                    # SUPUESTO: el informe no lista los medios
    EFECTIVO = "EFECTIVO"
    TARJETA = "TARJETA"
    YAPE = "YAPE"
    PLIN = "PLIN"


@dataclass
class Usuario:
    id_usuario: Optional[int]
    nombre: str
    login: str
    hash_password: str
    rol: Rol
    activo: bool = True


@dataclass
class Producto:
    id_producto: Optional[int]
    codigo: str
    nombre: str
    categoria: str
    precio: Decimal
    activo: bool = True


@dataclass
class Cliente:
    id_cliente: Optional[int]
    nombre: str
    telefono: str


@dataclass
class DetallePedido:
    id_producto: int
    cantidad: int
    precio_aplicado: Decimal                   # RN-04: precio del momento
    nombre_producto: str = ""                  # solo para mostrar
    id_detalle: Optional[int] = None

    @property
    def subtotal(self) -> Decimal:
        return self.precio_aplicado * self.cantidad


@dataclass
class Pedido:
    id_pedido: Optional[int]
    fecha_hora: datetime
    modalidad: Modalidad
    estado: Estado
    id_usuario: int
    id_cliente: Optional[int] = None
    direccion: Optional[str] = None
    detalles: list = field(default_factory=list)

    @property
    def total(self) -> Decimal:                # RN-05
        return sum((d.subtotal for d in self.detalles), Decimal("0.00"))


@dataclass
class Venta:
    id_venta: Optional[int]
    id_pedido: int
    fecha_hora: datetime
    medio_pago: MedioPago
    id_usuario: int


@dataclass
class ResumenVenta:
    """Fila de la consulta por fechas (RF-10 / HU-11): una venta con su total."""
    id_venta: int
    id_pedido: int
    fecha_hora: datetime
    medio_pago: MedioPago
    modalidad: Modalidad
    total: Decimal
    cajero: str


@dataclass
class HistorialEstado:
    id_historial: Optional[int]
    id_pedido: int
    estado_anterior: Optional[Estado]
    estado_nuevo: Estado
    motivo: Optional[str]
    fecha_hora: datetime
    id_usuario: int
