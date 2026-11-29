"""Repositorios reales. Todas las consultas usan parámetros (%s): nunca se arma SQL con texto."""
from datetime import date, timedelta
from typing import Optional

from polleria.dominio.entidades import (Cliente, DetallePedido, Estado, HistorialEstado,
                                        MedioPago, Modalidad, Pedido, Producto, ResumenVenta,
                                        Rol, Usuario, Venta)
from polleria.dominio.repositorios import (ClienteRepositorio, PedidoRepositorio,
                                           ProductoRepositorio, UsuarioRepositorio,
                                           VentaRepositorio)
from .postgres import BaseDeDatos


class UsuarioRepositorioPG(UsuarioRepositorio):
    _SELECT = ("SELECT u.id_usuario, u.nombre, u.login, u.hash_password, r.nombre, u.activo "
               "FROM usuario u JOIN rol r ON r.id_rol = u.id_rol ")

    def __init__(self, bd: BaseDeDatos):
        self._bd = bd

    @staticmethod
    def _a_usuario(f) -> Usuario:
        return Usuario(f[0], f[1], f[2], f[3], Rol(f[4]), f[5])

    def buscar_por_login(self, login: str) -> Optional[Usuario]:
        with self._bd.transaccion() as cur:
            cur.execute(self._SELECT + "WHERE u.login = %s", (login,))
            fila = cur.fetchone()
        return self._a_usuario(fila) if fila else None

    def obtener(self, id_usuario: int) -> Optional[Usuario]:
        with self._bd.transaccion() as cur:
            cur.execute(self._SELECT + "WHERE u.id_usuario = %s", (id_usuario,))
            fila = cur.fetchone()
        return self._a_usuario(fila) if fila else None

    def listar(self) -> list:
        with self._bd.transaccion() as cur:
            cur.execute(self._SELECT + "ORDER BY u.id_usuario")
            return [self._a_usuario(f) for f in cur.fetchall()]

    def guardar(self, usuario: Usuario) -> Usuario:
        with self._bd.transaccion() as cur:
            if usuario.id_usuario is None:
                cur.execute(
                    "INSERT INTO usuario (nombre, login, hash_password, id_rol, activo) "
                    "VALUES (%s, %s, %s, (SELECT id_rol FROM rol WHERE nombre = %s), %s) "
                    "RETURNING id_usuario",
                    (usuario.nombre, usuario.login, usuario.hash_password, usuario.rol.value,
                     usuario.activo))
                usuario.id_usuario = cur.fetchone()[0]
            else:
                cur.execute(
                    "UPDATE usuario SET nombre = %s, hash_password = %s, activo = %s, "
                    "id_rol = (SELECT id_rol FROM rol WHERE nombre = %s) WHERE id_usuario = %s",
                    (usuario.nombre, usuario.hash_password, usuario.activo, usuario.rol.value,
                     usuario.id_usuario))
        return usuario


class ProductoRepositorioPG(ProductoRepositorio):
    _SELECT = "SELECT id_producto, codigo, nombre, categoria, precio, activo FROM producto "

    def __init__(self, bd: BaseDeDatos):
        self._bd = bd

    @staticmethod
    def _a_producto(f) -> Producto:
        return Producto(f[0], f[1], f[2], f[3], f[4], f[5])      # f[4] ya es Decimal

    def guardar(self, producto: Producto) -> Producto:
        with self._bd.transaccion() as cur:
            if producto.id_producto is None:
                cur.execute(
                    "INSERT INTO producto (codigo, nombre, categoria, precio, activo) "
                    "VALUES (%s, %s, %s, %s, %s) RETURNING id_producto",
                    (producto.codigo, producto.nombre, producto.categoria,
                     producto.precio, producto.activo))
                producto.id_producto = cur.fetchone()[0]
            else:
                cur.execute(
                    "UPDATE producto SET nombre = %s, categoria = %s, precio = %s, activo = %s "
                    "WHERE id_producto = %s",
                    (producto.nombre, producto.categoria, producto.precio, producto.activo,
                     producto.id_producto))
        return producto

    def obtener(self, id_producto: int) -> Optional[Producto]:
        with self._bd.transaccion() as cur:
            cur.execute(self._SELECT + "WHERE id_producto = %s", (id_producto,))
            fila = cur.fetchone()
        return self._a_producto(fila) if fila else None

    def buscar_por_codigo(self, codigo: str) -> Optional[Producto]:
        with self._bd.transaccion() as cur:
            cur.execute(self._SELECT + "WHERE codigo = %s", (codigo,))
            fila = cur.fetchone()
        return self._a_producto(fila) if fila else None

    def listar(self, solo_activos: bool = True) -> list:
        filtro = "WHERE activo " if solo_activos else ""
        with self._bd.transaccion() as cur:
            cur.execute(self._SELECT + filtro + "ORDER BY codigo")
            return [self._a_producto(f) for f in cur.fetchall()]


class ClienteRepositorioPG(ClienteRepositorio):
    def __init__(self, bd: BaseDeDatos):
        self._bd = bd

    def guardar(self, cliente: Cliente) -> Cliente:
        with self._bd.transaccion() as cur:
            cur.execute("INSERT INTO cliente (nombre, telefono) VALUES (%s, %s) RETURNING id_cliente",
                        (cliente.nombre, cliente.telefono))
            cliente.id_cliente = cur.fetchone()[0]
        return cliente

    def obtener(self, id_cliente: int) -> Optional[Cliente]:
        with self._bd.transaccion() as cur:
            cur.execute("SELECT id_cliente, nombre, telefono FROM cliente WHERE id_cliente = %s",
                        (id_cliente,))
            fila = cur.fetchone()
        return Cliente(*fila) if fila else None

    def buscar_por_telefono(self, telefono: str) -> list:
        with self._bd.transaccion() as cur:
            cur.execute("SELECT id_cliente, nombre, telefono FROM cliente "
                        "WHERE telefono = %s ORDER BY id_cliente", (telefono,))
            return [Cliente(*f) for f in cur.fetchall()]


class PedidoRepositorioPG(PedidoRepositorio):
    _SELECT = ("SELECT id_pedido, fecha_hora, modalidad, estado, id_usuario, id_cliente, direccion "
               "FROM pedido ")

    def __init__(self, bd: BaseDeDatos):
        self._bd = bd

    @staticmethod
    def _a_pedido(f) -> Pedido:
        return Pedido(f[0], f[1], Modalidad(f[2]), Estado(f[3]), f[4], f[5], f[6], [])

    @staticmethod
    def _cargar_detalles(cur, pedidos: list) -> list:
        """Una sola consulta trae los detalles de todos los pedidos (evita N consultas, RNF-04)."""
        if pedidos:
            por_id = {p.id_pedido: p for p in pedidos}
            cur.execute(
                "SELECT d.id_pedido, d.id_detalle, d.id_producto, d.cantidad, d.precio_aplicado, pr.nombre "
                "FROM detalle_pedido d JOIN producto pr ON pr.id_producto = d.id_producto "
                "WHERE d.id_pedido = ANY(%s) ORDER BY d.id_detalle", (list(por_id),))
            for id_pedido, id_det, id_prod, cant, precio, nombre in cur.fetchall():
                por_id[id_pedido].detalles.append(
                    DetallePedido(id_prod, cant, precio, nombre, id_det))
        return pedidos

    def guardar_nuevo(self, pedido: Pedido) -> Pedido:
        with self._bd.transaccion() as cur:                 # pedido + detalles: todo o nada (RNF-02)
            cur.execute(
                "INSERT INTO pedido (fecha_hora, modalidad, estado, id_usuario, id_cliente, direccion) "
                "VALUES (%s, %s, %s, %s, %s, %s) RETURNING id_pedido",
                (pedido.fecha_hora, pedido.modalidad.value, pedido.estado.value,
                 pedido.id_usuario, pedido.id_cliente, pedido.direccion))
            pedido.id_pedido = cur.fetchone()[0]            # el trigger crea el primer historial
            for d in pedido.detalles:
                cur.execute(
                    "INSERT INTO detalle_pedido (id_pedido, id_producto, cantidad, precio_aplicado) "
                    "VALUES (%s, %s, %s, %s)",
                    (pedido.id_pedido, d.id_producto, d.cantidad, d.precio_aplicado))
        return pedido

    def obtener(self, id_pedido: int) -> Optional[Pedido]:
        with self._bd.transaccion() as cur:
            cur.execute(self._SELECT + "WHERE id_pedido = %s", (id_pedido,))
            fila = cur.fetchone()
            if fila is None:
                return None
            return self._cargar_detalles(cur, [self._a_pedido(fila)])[0]

    def listar_por_estados(self, estados: list) -> list:
        with self._bd.transaccion() as cur:
            cur.execute(self._SELECT + "WHERE estado::text = ANY(%s) ORDER BY fecha_hora, id_pedido",
                        ([e.value for e in estados],))
            return self._cargar_detalles(cur, [self._a_pedido(f) for f in cur.fetchall()])

    def listar_por_fechas(self, desde: date, hasta: date) -> list:
        with self._bd.transaccion() as cur:
            cur.execute(self._SELECT + "WHERE fecha_hora >= %s AND fecha_hora < %s "
                        "ORDER BY fecha_hora, id_pedido", (desde, hasta + timedelta(days=1)))
            return self._cargar_detalles(cur, [self._a_pedido(f) for f in cur.fetchall()])

    def cambiar_estado(self, id_pedido: int, nuevo: Estado, historial: HistorialEstado) -> None:
        with self._bd.transaccion() as cur:                 # estado + historial: todo o nada (RF-12)
            cur.execute("UPDATE pedido SET estado = %s WHERE id_pedido = %s",
                        (nuevo.value, id_pedido))
            cur.execute(
                "INSERT INTO historial_estado "
                "(id_pedido, estado_anterior, estado_nuevo, motivo, fecha_hora, id_usuario) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (id_pedido, historial.estado_anterior.value if historial.estado_anterior else None,
                 historial.estado_nuevo.value, historial.motivo, historial.fecha_hora,
                 historial.id_usuario))

    def listar_historial(self, id_pedido: int) -> list:
        with self._bd.transaccion() as cur:
            cur.execute(
                "SELECT id_historial, id_pedido, estado_anterior, estado_nuevo, motivo, fecha_hora, id_usuario "
                "FROM historial_estado WHERE id_pedido = %s ORDER BY id_historial", (id_pedido,))
            return [HistorialEstado(f[0], f[1], Estado(f[2]) if f[2] else None, Estado(f[3]),
                                    f[4], f[5], f[6]) for f in cur.fetchall()]


class VentaRepositorioPG(VentaRepositorio):
    def __init__(self, bd: BaseDeDatos):
        self._bd = bd

    def guardar(self, venta: Venta) -> Venta:
        with self._bd.transaccion() as cur:
            cur.execute(
                "INSERT INTO venta (id_pedido, fecha_hora, medio_pago, id_usuario) "
                "VALUES (%s, %s, %s, %s) RETURNING id_venta",
                (venta.id_pedido, venta.fecha_hora, venta.medio_pago.value, venta.id_usuario))
            venta.id_venta = cur.fetchone()[0]
        return venta

    def existe_para_pedido(self, id_pedido: int) -> bool:
        with self._bd.transaccion() as cur:
            cur.execute("SELECT 1 FROM venta WHERE id_pedido = %s", (id_pedido,))
            return cur.fetchone() is not None

    def listar_por_fechas(self, desde: date, hasta: date) -> list:
        with self._bd.transaccion() as cur:
            cur.execute(
                "SELECT id_venta, id_pedido, fecha_venta, medio_pago, modalidad, total, cajero "
                "FROM v_ventas WHERE fecha_venta >= %s AND fecha_venta < %s ORDER BY fecha_venta",
                (desde, hasta + timedelta(days=1)))
            return [ResumenVenta(f[0], f[1], f[2], MedioPago(f[3]), Modalidad(f[4]), f[5], f[6])
                    for f in cur.fetchall()]
