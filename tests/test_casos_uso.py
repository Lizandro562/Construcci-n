"""Pruebas unitarias (PU): casos de uso con repositorios en memoria, sin ventanas ni base de datos."""
import os
import sys
import unittest
from datetime import date
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # permite ejecutar este archivo directamente

from polleria.casos_uso.autenticacion import IniciarSesion
from polleria.casos_uso.clientes import GestionarClientes
from polleria.casos_uso.cobros import CobrarPedido
from polleria.casos_uso.consultas import ConsultarPedidos
from polleria.casos_uso.estados import CambiarEstadoPedido
from polleria.casos_uso.pedidos import RegistrarPedido
from polleria.casos_uso.productos import GestionarProductos
from polleria.dominio.entidades import (Cliente, Estado, MedioPago, Modalidad, Producto, Rol,
                                        Usuario)
from polleria.dominio.errores import (CredencialesInvalidasError, ErrorDeNegocio,
                                      PermisoDenegadoError)
from polleria.dominio.repositorios import HasheadorPassword
from polleria.infraestructura.repos_memoria import (ClienteRepositorioMemoria,
                                                    PedidoRepositorioMemoria,
                                                    ProductoRepositorioMemoria,
                                                    UsuarioRepositorioMemoria,
                                                    VentaRepositorioMemoria)


class HasheadorFalso(HasheadorPassword):
    """Hash de mentira, instantáneo: las pruebas no necesitan bcrypt."""
    def hashear(self, password): return "hash:" + password
    def verificar(self, password, hash_guardado): return hash_guardado == "hash:" + password


class BaseDePruebas(unittest.TestCase):
    def setUp(self):
        self.hasheador = HasheadorFalso()
        self.usuarios = UsuarioRepositorioMemoria()
        self.productos = ProductoRepositorioMemoria()
        self.clientes = ClienteRepositorioMemoria()
        self.pedidos = PedidoRepositorioMemoria()
        self.ventas = VentaRepositorioMemoria(self.pedidos, self.usuarios)

        self.admin = self._usuario("admin", Rol.ADMINISTRADOR)
        self.atencion = self._usuario("atencion", Rol.ATENCION)
        self.cocina = self._usuario("cocina", Rol.COCINA)
        self.caja = self._usuario("caja", Rol.CAJA)

        # Anexo B: cuarto de pollo S/ 18,00 y gaseosa S/ 5,00
        self.cuarto = self.productos.guardar(
            Producto(None, "POL-001", "Cuarto de pollo", "POLLO", Decimal("18.00")))
        self.gaseosa = self.productos.guardar(
            Producto(None, "BEB-001", "Gaseosa", "BEBIDA", Decimal("5.00")))

        self.registrar = RegistrarPedido(self.pedidos, self.productos, self.clientes)
        self.cambiar = CambiarEstadoPedido(self.pedidos, self.ventas)
        self.cobrar = CobrarPedido(self.pedidos, self.ventas)
        self.consultas = ConsultarPedidos(self.pedidos, self.ventas)
        self.gestion_productos = GestionarProductos(self.productos)
        self.gestion_clientes = GestionarClientes(self.clientes)

    def _usuario(self, login, rol):
        return self.usuarios.agregar(
            Usuario(None, login.title(), login, self.hasheador.hashear("clave"), rol))

    def _pedido_anexo_b(self):
        return self.registrar.ejecutar(
            self.atencion, Modalidad.LOCAL, [(self.cuarto.id_producto, 1), (self.gaseosa.id_producto, 2)])

    def _pedido_listo(self):
        pedido = self._pedido_anexo_b()
        self.cambiar.ejecutar(self.cocina, pedido.id_pedido, Estado.EN_PREPARACION)
        self.cambiar.ejecutar(self.cocina, pedido.id_pedido, Estado.LISTO)
        return pedido


class PruebasAcceso(BaseDePruebas):
    def test_cp01_credenciales_invalidas(self):
        """PU-01 | CP-01 | Acceso inválido | Usuario admin con clave «mal»; usuario «noexiste» | Rechazar la sesión con el mismo mensaje, sin exponer la contraseña"""
        login = IniciarSesion(self.usuarios, self.hasheador)
        with self.assertRaises(CredencialesInvalidasError):
            login.ejecutar("admin", "mal")
        with self.assertRaises(CredencialesInvalidasError):
            login.ejecutar("noexiste", "clave")
        self.assertEqual(login.ejecutar("admin", "clave").login, "admin")
        self.obtenido = "Ambos intentos rechazados con «Usuario o contraseña incorrectos.»; la clave correcta sí entra"

    def test_hu02_cocina_no_edita_productos_ni_cobra(self):
        """PU-07 | HU-02 | Permisos de cocina | Cuenta de Cocina registra un producto y cobra un pedido listo | Rechazar ambas operaciones por permiso"""
        with self.assertRaises(PermisoDenegadoError):
            self.gestion_productos.registrar(self.cocina, "X-1", "Algo", "POLLO", "10")
        pedido = self._pedido_listo()
        with self.assertRaises(PermisoDenegadoError):
            self.cobrar.ejecutar(self.cocina, pedido.id_pedido, MedioPago.EFECTIVO)
        self.obtenido = "Ambas operaciones rechazadas con PermisoDenegadoError"


class PruebasPedidos(BaseDePruebas):
    def test_cp02_cantidad_cero_o_invalida(self):
        """PU-02 | CP-02 | Cantidad cero o inválida | Cantidades 0, -1, «abc», «1.5» y vacía | Rechazar el detalle y explicar el error (RN-02)"""
        for mala in (0, -1, "abc", "1.5", ""):
            with self.assertRaises(ErrorDeNegocio, msg=f"cantidad {mala!r}") as ctx:
                self.registrar.ejecutar(self.atencion, Modalidad.LOCAL, [(self.cuarto.id_producto, mala)])
            self.assertEqual(ctx.exception.codigo, "RN-02")
        self.obtenido = "Las 5 cantidades fueron rechazadas con el código RN-02"

    def test_cp03_precio_cambiado_no_altera_pedido_previo(self):
        """PU-03 | CP-03 | Precio cambiado | Pedido de S/ 28,00; el cuarto de pollo sube de S/ 18,00 a S/ 20,00 | Conservar el precio aplicado al pedido previo (RN-04)"""
        pedido = self._pedido_anexo_b()
        self.gestion_productos.editar(self.admin, self.cuarto.id_producto, "Cuarto de pollo", "POLLO", "20.00")
        self.assertEqual(self.pedidos.obtener(pedido.id_pedido).total, Decimal("28.00"))
        nuevo = self.registrar.ejecutar(self.atencion, Modalidad.LOCAL, [(self.cuarto.id_producto, 1)])
        self.assertEqual(nuevo.total, Decimal("20.00"))
        self.obtenido = "El pedido previo sigue en S/ 28,00; el pedido nuevo usa S/ 20,00"

    def test_rn10_delivery_exige_cliente_y_direccion(self):
        """PU-09 | RN-10 | Delivery incompleto | Delivery sin cliente; con cliente y dirección vacía; completo | Exigir cliente con teléfono y dirección"""
        items = [(self.cuarto.id_producto, 1)]
        with self.assertRaises(ErrorDeNegocio) as ctx:
            self.registrar.ejecutar(self.atencion, Modalidad.DELIVERY, items)
        self.assertEqual(ctx.exception.codigo, "RN-10")
        cliente = self.gestion_clientes.registrar(self.atencion, "Ana", "999111222")
        with self.assertRaises(ErrorDeNegocio):                      # falta dirección
            self.registrar.ejecutar(self.atencion, Modalidad.DELIVERY, items, cliente.id_cliente, "  ")
        ok = self.registrar.ejecutar(self.atencion, Modalidad.DELIVERY, items,
                                     cliente.id_cliente, "Jr. Lima 123")
        self.assertEqual(ok.direccion, "Jr. Lima 123")
        self.obtenido = "Los dos pedidos incompletos se rechazaron (RN-10); el completo se registró"

class PruebasEstadosYCobros(BaseDePruebas):
    def test_transiciones_validas_e_historial(self):
        """PU-08 | HU-08 | Flujo de preparación | Cocina pasa un pedido a En preparación y a Listo | Pendiente, en preparación y listo, con historial y usuario (RF-12)"""
        pedido = self._pedido_listo()
        estados = [h.estado_nuevo for h in self.pedidos.listar_historial(pedido.id_pedido)]
        self.assertEqual(estados, [Estado.PENDIENTE, Estado.EN_PREPARACION, Estado.LISTO])
        ultimo = self.pedidos.listar_historial(pedido.id_pedido)[-1]
        self.assertEqual(ultimo.id_usuario, self.cocina.id_usuario)        # RNF-06
        self.obtenido = "Historial: PENDIENTE → EN_PREPARACION → LISTO, último cambio hecho por Cocina"

    def test_cp05_pedido_cancelado_no_se_cobra(self):
        """PU-05 | CP-05 | Pedido cancelado | Pedido cancelado con motivo «Error de pedido»; Caja intenta cobrarlo | Impedir el cobro y conservar el motivo (RN-07)"""
        pedido = self._pedido_anexo_b()
        self.cambiar.ejecutar(self.atencion, pedido.id_pedido, Estado.CANCELADO, "Error de pedido")
        with self.assertRaises(ErrorDeNegocio) as ctx:
            self.cobrar.ejecutar(self.caja, pedido.id_pedido, MedioPago.EFECTIVO)
        self.assertEqual(ctx.exception.codigo, "RN-07")
        self.obtenido = "Cobro rechazado con el código RN-07"

    def test_cp04_cobro_repetido_y_rn09_pedido_cobrado_bloqueado(self):
        """PU-04 | CP-04 | Cobro repetido | Pedido listo cobrado en efectivo; se cobra otra vez y se intenta cancelar | Impedir una segunda venta (RN-08) y bloquear el pedido cobrado (RN-09)"""
        pedido = self._pedido_listo()
        self.cobrar.ejecutar(self.caja, pedido.id_pedido, MedioPago.EFECTIVO)
        with self.assertRaises(ErrorDeNegocio) as ctx:
            self.cobrar.ejecutar(self.caja, pedido.id_pedido, MedioPago.EFECTIVO)
        self.assertEqual(ctx.exception.codigo, "RN-08")
        with self.assertRaises(ErrorDeNegocio) as ctx:
            self.cambiar.ejecutar(self.atencion, pedido.id_pedido, Estado.CANCELADO, "tarde")
        self.assertEqual(ctx.exception.codigo, "RN-09")
        self.obtenido = "Segundo cobro rechazado (RN-08) y cancelación rechazada (RN-09)"

    def test_cp06_flujo_completo_y_consulta(self):
        """PU-06 | CP-06 | Flujo completo | Anexo B: 1 cuarto de pollo (S/ 18,00) y 2 gaseosas (S/ 5,00) | Registrar, preparar, cobrar y consultar una venta de S/ 28,00"""
        pedido = self._pedido_listo()
        self.assertEqual([p.id_pedido for p in self.consultas.por_cobrar(self.caja)], [pedido.id_pedido])
        self.cobrar.ejecutar(self.caja, pedido.id_pedido, MedioPago.EFECTIVO)
        self.assertEqual(self.consultas.por_cobrar(self.caja), [])
        hoy = date.today()
        pedidos, ventas = self.consultas.por_fechas(self.admin, hoy, hoy)
        self.assertEqual(len(ventas), 1)
        self.assertEqual(ventas[0].total, Decimal("28.00"))
        self.assertEqual(len(pedidos), 1)
        self.obtenido = "Una venta de S/ 28,00 en la consulta del día; el pedido ya no figura por cobrar"

if __name__ == "__main__":
    unittest.main()
