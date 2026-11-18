from datetime import datetime
from typing import Optional

from polleria.dominio.entidades import Estado, HistorialEstado, Pedido, Usuario
from polleria.dominio.errores import ErrorDeNegocio
from polleria.dominio.reglas import validar_transicion
from polleria.dominio.repositorios import PedidoRepositorio, VentaRepositorio
from .permisos import Permiso, exigir


class CambiarEstadoPedido:
    """HU-08 (preparación) y HU-09 (cancelación) / RF-07, RF-08, RF-12."""

    def __init__(self, pedidos: PedidoRepositorio, ventas: VentaRepositorio):
        self._pedidos = pedidos
        self._ventas = ventas

    def ejecutar(self, usuario: Usuario, id_pedido: int, nuevo: Estado,
                 motivo: Optional[str] = None) -> Pedido:
        exigir(usuario, Permiso.CANCELAR_PEDIDO if nuevo == Estado.CANCELADO
               else Permiso.CAMBIAR_ESTADO)
        pedido = self._pedidos.obtener(id_pedido)
        if pedido is None:
            raise ErrorDeNegocio("RF-07", "El pedido no existe.")
        if self._ventas.existe_para_pedido(id_pedido):             # RN-09
            raise ErrorDeNegocio("RN-09", "Un pedido cobrado no puede modificarse ni cancelarse.")
        validar_transicion(pedido.estado, nuevo)                   # RN-06
        motivo = (motivo or "").strip() or None
        if nuevo == Estado.CANCELADO and motivo is None:           # RF-08
            raise ErrorDeNegocio("RF-08", "Indique el motivo de la cancelación.")
        historial = HistorialEstado(None, id_pedido, pedido.estado, nuevo, motivo,
                                    datetime.now(), usuario.id_usuario)   # RNF-06
        self._pedidos.cambiar_estado(id_pedido, nuevo, historial)
        pedido.estado = nuevo
        return pedido
