from datetime import date

from polleria.dominio.entidades import Estado, Usuario
from polleria.dominio.errores import ErrorDeNegocio
from polleria.dominio.repositorios import PedidoRepositorio, VentaRepositorio
from .permisos import Permiso, exigir


class ConsultarPedidos:
    """Listados para cocina (RF-07), caja (RF-09) y consulta por fechas (RF-10, HU-11)."""

    def __init__(self, pedidos: PedidoRepositorio, ventas: VentaRepositorio):
        self._pedidos = pedidos
        self._ventas = ventas

    def activos(self, usuario: Usuario) -> list:
        """Pedidos PENDIENTE, EN_PREPARACION o LISTO que aún no se cobraron."""
        exigir(usuario, Permiso.VER_COCINA)
        pedidos = self._pedidos.listar_por_estados(
            [Estado.PENDIENTE, Estado.EN_PREPARACION, Estado.LISTO])
        return [p for p in pedidos if not self._ventas.existe_para_pedido(p.id_pedido)]

    def por_cobrar(self, usuario: Usuario) -> list:
        exigir(usuario, Permiso.COBRAR)
        pedidos = self._pedidos.listar_por_estados([Estado.LISTO])
        return [p for p in pedidos if not self._ventas.existe_para_pedido(p.id_pedido)]

    def por_fechas(self, usuario: Usuario, desde: date, hasta: date) -> tuple:
        """Devuelve (pedidos, resumenes_de_venta) del intervalo, extremos incluidos."""
        exigir(usuario, Permiso.CONSULTAR)
        if desde > hasta:
            raise ErrorDeNegocio("RF-10", "La fecha «desde» no puede ser posterior a «hasta».")
        return (self._pedidos.listar_por_fechas(desde, hasta),
                self._ventas.listar_por_fechas(desde, hasta))
