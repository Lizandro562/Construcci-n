from datetime import datetime
from typing import Optional

from polleria.dominio.entidades import DetallePedido, Estado, Modalidad, Pedido, Usuario
from polleria.dominio.errores import ErrorDeNegocio
from polleria.dominio.reglas import validar_cantidad, validar_delivery
from polleria.dominio.repositorios import (ClienteRepositorio, PedidoRepositorio,
                                           ProductoRepositorio)
from .permisos import Permiso, exigir


class RegistrarPedido:
    """HU-07 / RF-05, RF-06, RF-11. `items` es una lista de (id_producto, cantidad)."""

    def __init__(self, pedidos: PedidoRepositorio, productos: ProductoRepositorio,
                 clientes: ClienteRepositorio):
        self._pedidos = pedidos
        self._productos = productos
        self._clientes = clientes

    def ejecutar(self, usuario: Usuario, modalidad: Modalidad, items: list,
                 id_cliente: Optional[int] = None, direccion: Optional[str] = None) -> Pedido:
        exigir(usuario, Permiso.CREAR_PEDIDO)
        if not items:                                              # RN-02
            raise ErrorDeNegocio("RN-02", "El pedido debe tener al menos un producto.")
        cliente = self._clientes.obtener(id_cliente) if id_cliente else None
        validar_delivery(modalidad, cliente, direccion)            # RN-10

        detalles = []
        for id_producto, cantidad in items:
            cantidad = validar_cantidad(cantidad)                  # RN-02
            producto = self._productos.obtener(id_producto)
            if producto is None:
                raise ErrorDeNegocio("RN-02", "Uno de los productos ya no existe.")
            if not producto.activo:                                # RN-03
                raise ErrorDeNegocio("RN-03", f"El producto «{producto.nombre}» está desactivado.")
            detalles.append(DetallePedido(
                id_producto=producto.id_producto, cantidad=cantidad,
                precio_aplicado=producto.precio,                   # RN-04: copia el precio vigente
                nombre_producto=producto.nombre))

        pedido = Pedido(
            id_pedido=None, fecha_hora=datetime.now(), modalidad=modalidad,
            estado=Estado.PENDIENTE, id_usuario=usuario.id_usuario,
            id_cliente=cliente.id_cliente if cliente else None,
            direccion=(direccion or "").strip() or None, detalles=detalles)
        return self._pedidos.guardar_nuevo(pedido)                 # RN-01, RNF-02
