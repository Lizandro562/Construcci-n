from abc import ABC, abstractmethod
from datetime import date
from typing import Optional

from .entidades import (Cliente, Estado, HistorialEstado, Pedido, Producto,
                        ResumenVenta, Usuario, Venta)


class HasheadorPassword(ABC):
    @abstractmethod
    def hashear(self, password: str) -> str: ...

    @abstractmethod
    def verificar(self, password: str, hash_guardado: str) -> bool: ...


class UsuarioRepositorio(ABC):
    @abstractmethod
    def buscar_por_login(self, login: str) -> Optional[Usuario]: ...

    @abstractmethod
    def obtener(self, id_usuario: int) -> Optional[Usuario]: ...

    @abstractmethod
    def listar(self) -> list: ...

    @abstractmethod
    def guardar(self, usuario: Usuario) -> Usuario:
        """Inserta (id None) o actualiza la cuenta y devuelve el usuario con su id."""


class ProductoRepositorio(ABC):
    @abstractmethod
    def guardar(self, producto: Producto) -> Producto: ...

    @abstractmethod
    def obtener(self, id_producto: int) -> Optional[Producto]: ...

    @abstractmethod
    def buscar_por_codigo(self, codigo: str) -> Optional[Producto]: ...

    @abstractmethod
    def listar(self, solo_activos: bool = True) -> list: ...


class ClienteRepositorio(ABC):
    @abstractmethod
    def guardar(self, cliente: Cliente) -> Cliente: ...

    @abstractmethod
    def obtener(self, id_cliente: int) -> Optional[Cliente]: ...

    @abstractmethod
    def buscar_por_telefono(self, telefono: str) -> list: ...


class PedidoRepositorio(ABC):
    @abstractmethod
    def guardar_nuevo(self, pedido: Pedido) -> Pedido:
        """Guarda pedido + detalles en UNA transacción (RNF-02) y asigna id (RN-01)."""

    @abstractmethod
    def obtener(self, id_pedido: int) -> Optional[Pedido]: ...

    @abstractmethod
    def listar_por_estados(self, estados: list) -> list: ...

    @abstractmethod
    def listar_por_fechas(self, desde: date, hasta: date) -> list:
        """Pedidos con fecha entre `desde` y `hasta`, ambos incluidos."""

    @abstractmethod
    def cambiar_estado(self, id_pedido: int, nuevo: Estado, historial: HistorialEstado) -> None:
        """Cambia el estado y guarda el historial en una sola transacción (RF-12)."""

    @abstractmethod
    def listar_historial(self, id_pedido: int) -> list: ...


class VentaRepositorio(ABC):
    @abstractmethod
    def guardar(self, venta: Venta) -> Venta: ...

    @abstractmethod
    def existe_para_pedido(self, id_pedido: int) -> bool: ...

    @abstractmethod
    def listar_por_fechas(self, desde: date, hasta: date) -> list:
        """Lista de ResumenVenta con fecha entre `desde` y `hasta`, ambos incluidos."""
