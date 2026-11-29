"""Módulo de inicio: único lugar que conoce las clases concretas y las conecta."""
from dataclasses import dataclass

from polleria.casos_uso.autenticacion import IniciarSesion
from polleria.casos_uso.clientes import GestionarClientes
from polleria.casos_uso.cobros import CobrarPedido
from polleria.casos_uso.consultas import ConsultarPedidos
from polleria.casos_uso.cuentas import GestionarCuentas
from polleria.casos_uso.estados import CambiarEstadoPedido
from polleria.casos_uso.pedidos import RegistrarPedido
from polleria.casos_uso.productos import GestionarProductos
from polleria.casos_uso.pruebas import EjecutarPruebas
from polleria.infraestructura.seguridad import HasheadorBcrypt


@dataclass
class CasosDeUso:
    """Bolsa de casos de uso que reciben las pantallas (y nada más)."""
    iniciar_sesion: IniciarSesion
    productos: GestionarProductos
    clientes: GestionarClientes
    registrar_pedido: RegistrarPedido
    cambiar_estado: CambiarEstadoPedido
    consultas: ConsultarPedidos
    cobrar: CobrarPedido
    pruebas: EjecutarPruebas
    cuentas: GestionarCuentas


def crear_casos_de_uso(modo: str = "pg") -> CasosDeUso:
    """modo='pg' usa PostgreSQL; modo='memoria' usa repositorios de prueba."""
    if modo == "memoria":
        from polleria.infraestructura.datos_demo import cargar_datos_demo
        from polleria.infraestructura.repos_memoria import (
            ClienteRepositorioMemoria, PedidoRepositorioMemoria,
            ProductoRepositorioMemoria, UsuarioRepositorioMemoria,
            VentaRepositorioMemoria)
        hasheador = HasheadorBcrypt(rondas=4)  # 4 = rápido, solo para la demo en memoria
        usuarios = UsuarioRepositorioMemoria()
        productos = ProductoRepositorioMemoria()
        clientes = ClienteRepositorioMemoria()
        pedidos = PedidoRepositorioMemoria()
        ventas = VentaRepositorioMemoria(pedidos, usuarios)
        cargar_datos_demo(usuarios, productos, clientes, hasheador)
    else:
        from polleria.infraestructura.postgres import BaseDeDatos
        from polleria.infraestructura.repos_postgres import (
            ClienteRepositorioPG, PedidoRepositorioPG, ProductoRepositorioPG,
            UsuarioRepositorioPG, VentaRepositorioPG)
        hasheador = HasheadorBcrypt()
        bd = BaseDeDatos.desde_entorno()
        usuarios = UsuarioRepositorioPG(bd)
        productos = ProductoRepositorioPG(bd)
        clientes = ClienteRepositorioPG(bd)
        pedidos = PedidoRepositorioPG(bd)
        ventas = VentaRepositorioPG(bd)

    return CasosDeUso(
        iniciar_sesion=IniciarSesion(usuarios, hasheador),
        productos=GestionarProductos(productos),
        clientes=GestionarClientes(clientes),
        registrar_pedido=RegistrarPedido(pedidos, productos, clientes),
        cambiar_estado=CambiarEstadoPedido(pedidos, ventas),
        consultas=ConsultarPedidos(pedidos, ventas),
        cobrar=CobrarPedido(pedidos, ventas),
        pruebas=EjecutarPruebas(),
        cuentas=GestionarCuentas(usuarios, hasheador),
    )
