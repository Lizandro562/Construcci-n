"""Qué puede hacer cada rol. Se valida en CADA caso de uso, no solo en las pantallas."""
from enum import Enum

from polleria.dominio.entidades import Rol, Usuario
from polleria.dominio.errores import PermisoDenegadoError


class Permiso(Enum):
    GESTIONAR_PRODUCTOS = "gestionar_productos"   # HU-03, HU-04
    LISTAR_PRODUCTOS = "listar_productos"
    REGISTRAR_CLIENTE = "registrar_cliente"       # HU-06
    CREAR_PEDIDO = "crear_pedido"                 # HU-07
    VER_COCINA = "ver_cocina"                     # HU-08 (lista de pedidos activos)
    CAMBIAR_ESTADO = "cambiar_estado"             # HU-08
    CANCELAR_PEDIDO = "cancelar_pedido"           # HU-09
    COBRAR = "cobrar"                             # HU-10
    GESTIONAR_CUENTAS = "gestionar_cuentas"       # HU-02, RF-02
    CONSULTAR = "consultar"                       # HU-11
    EJECUTAR_PRUEBAS = "ejecutar_pruebas"         # SUPUESTO: evidencia de las Tablas 17 y 18


# SUPUESTO: matriz deducida de las historias de usuario (el informe no la tabula).
PERMISOS_POR_ROL = {
    Rol.ADMINISTRADOR: {Permiso.GESTIONAR_PRODUCTOS, Permiso.LISTAR_PRODUCTOS, Permiso.CONSULTAR,
                        Permiso.EJECUTAR_PRUEBAS, Permiso.GESTIONAR_CUENTAS},
    Rol.ATENCION: {Permiso.LISTAR_PRODUCTOS, Permiso.REGISTRAR_CLIENTE, Permiso.CREAR_PEDIDO,
                   Permiso.VER_COCINA, Permiso.CANCELAR_PEDIDO},
    Rol.COCINA: {Permiso.LISTAR_PRODUCTOS, Permiso.VER_COCINA, Permiso.CAMBIAR_ESTADO},
    Rol.CAJA: {Permiso.COBRAR},
}


def tiene_permiso(usuario: Usuario, permiso: Permiso) -> bool:
    return permiso in PERMISOS_POR_ROL.get(usuario.rol, set())


def exigir(usuario: Usuario, permiso: Permiso) -> None:
    if usuario is None or not usuario.activo or not tiene_permiso(usuario, permiso):
        raise PermisoDenegadoError()
