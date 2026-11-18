from datetime import datetime

from polleria.dominio.entidades import Estado, MedioPago, Usuario, Venta
from polleria.dominio.errores import ErrorDeNegocio
from polleria.dominio.repositorios import PedidoRepositorio, VentaRepositorio
from .permisos import Permiso, exigir


class CobrarPedido:
    """HU-10 / RF-09: una venta por pedido LISTO y no cancelado."""

    def __init__(self, pedidos: PedidoRepositorio, ventas: VentaRepositorio):
        self._pedidos = pedidos
        self._ventas = ventas

    def ejecutar(self, usuario: Usuario, id_pedido: int, medio_pago: MedioPago) -> Venta:
        exigir(usuario, Permiso.COBRAR)
        pedido = self._pedidos.obtener(id_pedido)
        if pedido is None:
            raise ErrorDeNegocio("RF-09", "El pedido no existe.")
        if pedido.estado == Estado.CANCELADO:                      # RN-07
            raise ErrorDeNegocio("RN-07", "Un pedido cancelado no puede cobrarse.")
        if self._ventas.existe_para_pedido(id_pedido):             # RN-08
            raise ErrorDeNegocio("RN-08", "Este pedido ya fue cobrado.")
        if pedido.estado != Estado.LISTO:                          # RF-09
            raise ErrorDeNegocio("RF-09", "Solo se cobran pedidos en estado LISTO.")
        if not pedido.detalles:                                    # RN-02
            raise ErrorDeNegocio("RN-02", "El pedido no tiene productos.")
        return self._ventas.guardar(
            Venta(None, id_pedido, datetime.now(), medio_pago, usuario.id_usuario))
