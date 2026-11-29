from copy import deepcopy
from datetime import date, timedelta
from itertools import count
from typing import Optional

from polleria.dominio.entidades import (Cliente, Estado, HistorialEstado, Pedido, Producto,
                                        ResumenVenta, Usuario, Venta)
from polleria.dominio.errores import ErrorDeNegocio
from polleria.dominio.repositorios import (ClienteRepositorio, PedidoRepositorio,
                                           ProductoRepositorio, UsuarioRepositorio,
                                           VentaRepositorio)


class UsuarioRepositorioMemoria(UsuarioRepositorio):
    def __init__(self):
        self._datos, self._ids = {}, count(1)

    def agregar(self, usuario: Usuario) -> Usuario:       # solo para preparar datos de prueba
        usuario.id_usuario = next(self._ids)
        self._datos[usuario.id_usuario] = deepcopy(usuario)
        return usuario

    def buscar_por_login(self, login: str) -> Optional[Usuario]:
        return next((deepcopy(u) for u in self._datos.values() if u.login == login), None)

    def obtener(self, id_usuario: int) -> Optional[Usuario]:
        return deepcopy(self._datos.get(id_usuario))

    def listar(self) -> list:
        return [deepcopy(u) for _, u in sorted(self._datos.items())]

    def guardar(self, usuario: Usuario) -> Usuario:
        if usuario.id_usuario is None:
            usuario.id_usuario = next(self._ids)
        self._datos[usuario.id_usuario] = deepcopy(usuario)
        return usuario


class ProductoRepositorioMemoria(ProductoRepositorio):
    def __init__(self):
        self._datos, self._ids = {}, count(1)

    def guardar(self, producto: Producto) -> Producto:
        if producto.id_producto is None:
            producto.id_producto = next(self._ids)
        self._datos[producto.id_producto] = deepcopy(producto)
        return producto

    def obtener(self, id_producto: int) -> Optional[Producto]:
        return deepcopy(self._datos.get(id_producto))

    def buscar_por_codigo(self, codigo: str) -> Optional[Producto]:
        return next((deepcopy(p) for p in self._datos.values() if p.codigo == codigo), None)

    def listar(self, solo_activos: bool = True) -> list:
        productos = [deepcopy(p) for p in self._datos.values() if p.activo or not solo_activos]
        return sorted(productos, key=lambda p: p.codigo)


class ClienteRepositorioMemoria(ClienteRepositorio):
    def __init__(self):
        self._datos, self._ids = {}, count(1)

    def guardar(self, cliente: Cliente) -> Cliente:
        if cliente.id_cliente is None:
            cliente.id_cliente = next(self._ids)
        self._datos[cliente.id_cliente] = deepcopy(cliente)
        return cliente

    def obtener(self, id_cliente: int) -> Optional[Cliente]:
        return deepcopy(self._datos.get(id_cliente))

    def buscar_por_telefono(self, telefono: str) -> list:
        return [deepcopy(c) for c in self._datos.values() if c.telefono == telefono]


class PedidoRepositorioMemoria(PedidoRepositorio):
    def __init__(self):
        self._datos, self._historial = {}, []
        self._ids, self._ids_hist = count(1), count(1)

    def guardar_nuevo(self, pedido: Pedido) -> Pedido:
        pedido.id_pedido = next(self._ids)                # RN-01
        self._datos[pedido.id_pedido] = deepcopy(pedido)
        self._historial.append(HistorialEstado(           # RF-12: primer registro, como el trigger
            next(self._ids_hist), pedido.id_pedido, None, pedido.estado,
            "Pedido registrado", pedido.fecha_hora, pedido.id_usuario))
        return pedido

    def obtener(self, id_pedido: int) -> Optional[Pedido]:
        return deepcopy(self._datos.get(id_pedido))

    def listar_por_estados(self, estados: list) -> list:
        return [deepcopy(p) for _, p in sorted(self._datos.items()) if p.estado in estados]

    def listar_por_fechas(self, desde: date, hasta: date) -> list:
        return [deepcopy(p) for _, p in sorted(self._datos.items())
                if desde <= p.fecha_hora.date() <= hasta]

    def cambiar_estado(self, id_pedido: int, nuevo: Estado, historial: HistorialEstado) -> None:
        self._datos[id_pedido].estado = nuevo
        historial.id_historial = next(self._ids_hist)
        self._historial.append(deepcopy(historial))

    def listar_historial(self, id_pedido: int) -> list:
        return [deepcopy(h) for h in self._historial if h.id_pedido == id_pedido]


class VentaRepositorioMemoria(VentaRepositorio):
    def __init__(self, pedidos: PedidoRepositorioMemoria, usuarios: UsuarioRepositorioMemoria):
        self._datos, self._ids = {}, count(1)
        self._pedidos, self._usuarios = pedidos, usuarios

    def guardar(self, venta: Venta) -> Venta:
        if self.existe_para_pedido(venta.id_pedido):      # imita la restricción UNIQUE de la BD (RN-08)
            raise ErrorDeNegocio("RN-08", "Este pedido ya fue cobrado.")
        venta.id_venta = next(self._ids)
        self._datos[venta.id_venta] = deepcopy(venta)
        return venta

    def existe_para_pedido(self, id_pedido: int) -> bool:
        return any(v.id_pedido == id_pedido for v in self._datos.values())

    def listar_por_fechas(self, desde: date, hasta: date) -> list:
        resumenes = []
        for v in self._datos.values():
            if desde <= v.fecha_hora.date() <= hasta:
                pedido = self._pedidos.obtener(v.id_pedido)
                cajero = self._usuarios.obtener(v.id_usuario)
                resumenes.append(ResumenVenta(
                    v.id_venta, v.id_pedido, v.fecha_hora, v.medio_pago, pedido.modalidad,
                    pedido.total, cajero.nombre if cajero else "?"))
        return resumenes
