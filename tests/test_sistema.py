"""Pruebas de sistema (PS): casos de uso + repositorios reales sobre PostgreSQL.

Usan SOLO la base de prueba (PGDATABASE_PRUEBA, por defecto «polleria_prueba»), nunca la de
trabajo. Antes de cada prueba se recrea la base con sql/polleria_completo_pgadmin.sql, así cada
prueba empieza con los mismos datos ficticios (RNF-08) y no depende de las demás.
Si no hay conexión, las pruebas se marcan como omitidas (no como fallidas).
"""
import atexit
import os
import sys
import time
import unittest
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))  # permite ejecutar este archivo directamente

from polleria.casos_uso.cobros import CobrarPedido
from polleria.casos_uso.consultas import ConsultarPedidos
from polleria.casos_uso.estados import CambiarEstadoPedido
from polleria.casos_uso.pedidos import RegistrarPedido
from polleria.dominio.entidades import DetallePedido, Estado, MedioPago, Modalidad, Pedido, Venta
from polleria.dominio.errores import ErrorDeNegocio

SCRIPT_BD = RAIZ / "sql" / "polleria_completo_pgadmin.sql"
LIMITE_SEGUNDOS = 3.0          # RNF-04
PEDIDOS_RENDIMIENTO = 1000     # RNF-04

_conexion = {"bd": None, "motivo": None, "intentado": False}


def _base_de_prueba():
    """Abre (una sola vez) la conexión a la base de prueba. Devuelve (bd, motivo_si_falla)."""
    if not _conexion["intentado"]:
        _conexion["intentado"] = True
        try:
            from polleria.infraestructura.postgres import BaseDeDatos, cargar_env
            cargar_env()
            nombre = os.getenv("PGDATABASE_PRUEBA", "polleria_prueba")
            if nombre == os.getenv("PGDATABASE", "polleria"):
                raise RuntimeError("PGDATABASE_PRUEBA no puede ser la misma base de trabajo")
            _conexion["bd"] = BaseDeDatos.desde_entorno(dbname=nombre)
            atexit.register(_conexion["bd"].cerrar)
        except ImportError:
            _conexion["motivo"] = "falta psycopg2 (pip install -r requirements.txt)"
        except Exception as error:
            _conexion["motivo"] = f"sin conexión a la base de prueba ({str(error).strip()[:120]})"
    return _conexion["bd"], _conexion["motivo"]


class BaseSistema(unittest.TestCase):
    def setUp(self):
        self.bd, motivo = _base_de_prueba()
        if self.bd is None:
            self.skipTest(motivo)
        with self.bd.transaccion() as cur:                       # base limpia en cada prueba
            cur.execute(SCRIPT_BD.read_text(encoding="utf-8"))

        from polleria.infraestructura.repos_postgres import (
            ClienteRepositorioPG, PedidoRepositorioPG, ProductoRepositorioPG,
            UsuarioRepositorioPG, VentaRepositorioPG)
        self.usuarios = UsuarioRepositorioPG(self.bd)
        self.productos = ProductoRepositorioPG(self.bd)
        self.pedidos = PedidoRepositorioPG(self.bd)
        self.ventas = VentaRepositorioPG(self.bd)
        clientes = ClienteRepositorioPG(self.bd)

        self.admin = self.usuarios.buscar_por_login("admin")       # usuarios ficticios del script
        self.atencion = self.usuarios.buscar_por_login("atencion")
        self.cocina = self.usuarios.buscar_por_login("cocina")
        self.caja = self.usuarios.buscar_por_login("caja")
        self.cuarto = self.productos.buscar_por_codigo("POL-001")  # S/ 18,00 (Anexo B)
        self.gaseosa = self.productos.buscar_por_codigo("BEB-001") # S/ 5,00 (Anexo B)

        self.registrar = RegistrarPedido(self.pedidos, self.productos, clientes)
        self.cambiar = CambiarEstadoPedido(self.pedidos, self.ventas)
        self.cobrar = CobrarPedido(self.pedidos, self.ventas)
        self.consultas = ConsultarPedidos(self.pedidos, self.ventas)

    def _contar(self, tabla: str) -> int:
        with self.bd.transaccion() as cur:
            cur.execute(f"SELECT count(*) FROM {tabla}")         # nombre fijo, no viene del usuario
            return cur.fetchone()[0]

    def _pedido_listo(self) -> Pedido:
        pedido = self.registrar.ejecutar(
            self.atencion, Modalidad.LOCAL,
            [(self.cuarto.id_producto, 1), (self.gaseosa.id_producto, 2)])
        self.cambiar.ejecutar(self.cocina, pedido.id_pedido, Estado.EN_PREPARACION)
        self.cambiar.ejecutar(self.cocina, pedido.id_pedido, Estado.LISTO)
        return pedido


class PruebasSistema(BaseSistema):
    def test_ps01_transaccion_pedido_y_detalle(self):
        """PS-01 | RNF-02 | Transacción de pedido | Pedido con un detalle válido y otro de un producto inexistente | No queda pedido ni detalle parcial en PostgreSQL"""
        pedidos_antes, detalles_antes = self._contar("pedido"), self._contar("detalle_pedido")
        pedido = Pedido(None, datetime.now(), Modalidad.LOCAL, Estado.PENDIENTE,
                        self.atencion.id_usuario, detalles=[
                            DetallePedido(self.cuarto.id_producto, 1, Decimal("18.00")),
                            DetallePedido(999999, 1, Decimal("5.00"))])   # falla al guardarlo
        with self.assertRaises(Exception):
            self.pedidos.guardar_nuevo(pedido)
        self.assertEqual(self._contar("pedido"), pedidos_antes)
        self.assertEqual(self._contar("detalle_pedido"), detalles_antes)
        self.obtenido = (f"Error al guardar el 2.º detalle; pedidos: {pedidos_antes} → "
                         f"{self._contar('pedido')}, detalles sin cambio (rollback)")

    def test_ps02_venta_unica_en_base_de_datos(self):
        """PS-02 | CP-04, RN-08 | Venta única en la base | Pedido cobrado; se inserta otra venta directamente en el repositorio | PostgreSQL rechaza la segunda venta (uq_venta_pedido)"""
        pedido = self._pedido_listo()
        self.cobrar.ejecutar(self.caja, pedido.id_pedido, MedioPago.EFECTIVO)
        with self.assertRaises(ErrorDeNegocio) as ctx:          # sin pasar por CobrarPedido
            self.ventas.guardar(Venta(None, pedido.id_pedido, datetime.now(),
                                      MedioPago.EFECTIVO, self.caja.id_usuario))
        self.assertEqual(ctx.exception.codigo, "RN-08")
        with self.bd.transaccion() as cur:
            cur.execute("SELECT count(*) FROM venta WHERE id_pedido = %s", (pedido.id_pedido,))
            self.assertEqual(cur.fetchone()[0], 1)
        self.obtenido = "La base rechazó la segunda venta (RN-08); el pedido tiene una sola venta"

    def test_ps03_flujo_completo_en_postgresql(self):
        """PS-03 | CP-06, RF-12 | Flujo completo en PostgreSQL | Anexo B: 1 cuarto de pollo y 2 gaseosas; preparar, cobrar en efectivo y consultar el día | Venta de S/ 28,00 en la consulta e historial de 3 registros con usuario"""
        pedido = self._pedido_listo()
        self.cobrar.ejecutar(self.caja, pedido.id_pedido, MedioPago.EFECTIVO)
        hoy = date.today()
        _, ventas = self.consultas.por_fechas(self.admin, hoy, hoy)
        venta = next(v for v in ventas if v.id_pedido == pedido.id_pedido)
        self.assertEqual(venta.total, Decimal("28.00"))
        historial = self.pedidos.listar_historial(pedido.id_pedido)
        self.assertEqual([h.estado_nuevo for h in historial],
                         [Estado.PENDIENTE, Estado.EN_PREPARACION, Estado.LISTO])
        self.assertEqual(historial[-1].id_usuario, self.cocina.id_usuario)      # RNF-06
        self.obtenido = (f"Venta del pedido {pedido.id_pedido} por S/ {str(venta.total).replace('.', ',')}; "
                         f"historial con {len(historial)} registros, último por Cocina")

    def test_ps04_rendimiento_consulta_por_fechas(self):
        """PS-04 | RNF-04 | Rendimiento de la consulta | 1 000 pedidos ficticios cobrados en los últimos 30 días; consulta del periodo | La consulta responde en 3 segundos o menos"""
        with self.bd.transaccion() as cur:                       # carga de datos ficticios
            cur.execute("""
                DO $$
                DECLARE
                  v_atencion INTEGER := (SELECT id_usuario FROM usuario WHERE login = 'atencion');
                  v_caja     INTEGER := (SELECT id_usuario FROM usuario WHERE login = 'caja');
                  v_pollo    INTEGER := (SELECT id_producto FROM producto WHERE codigo = 'POL-001');
                  v_bebida   INTEGER := (SELECT id_producto FROM producto WHERE codigo = 'BEB-001');
                  v_pedido   INTEGER;
                  v_fecha    TIMESTAMP;
                BEGIN
                  FOR i IN 1..%s LOOP
                    v_fecha := now() - (random() * 29) * INTERVAL '1 day';
                    INSERT INTO pedido (fecha_hora, modalidad, id_usuario)
                    VALUES (v_fecha, 'LOCAL', v_atencion) RETURNING id_pedido INTO v_pedido;
                    INSERT INTO detalle_pedido (id_pedido, id_producto, cantidad, precio_aplicado)
                    VALUES (v_pedido, v_pollo, 1, 18.00), (v_pedido, v_bebida, 2, 5.00);
                    UPDATE pedido SET estado = 'EN_PREPARACION' WHERE id_pedido = v_pedido;
                    UPDATE pedido SET estado = 'LISTO' WHERE id_pedido = v_pedido;
                    INSERT INTO venta (id_pedido, fecha_hora, medio_pago, id_usuario)
                    VALUES (v_pedido, v_fecha, 'EFECTIVO', v_caja);
                  END LOOP;
                END $$;""" % int(PEDIDOS_RENDIMIENTO))
        hoy = date.today()
        inicio = time.perf_counter()
        pedidos, ventas = self.consultas.por_fechas(self.admin, hoy - timedelta(days=30), hoy)
        segundos = time.perf_counter() - inicio
        self.assertGreaterEqual(len(ventas), PEDIDOS_RENDIMIENTO)
        self.assertLessEqual(segundos, LIMITE_SEGUNDOS)
        self.obtenido = (f"{len(pedidos)} pedidos y {len(ventas)} ventas consultados en "
                         f"{segundos:.3f} s (límite {LIMITE_SEGUNDOS:.0f} s)")


if __name__ == "__main__":
    unittest.main()
