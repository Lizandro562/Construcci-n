from polleria.dominio.entidades import Cliente, Usuario
from polleria.dominio.reglas import validar_texto_obligatorio
from polleria.dominio.repositorios import ClienteRepositorio
from .permisos import Permiso, exigir


class GestionarClientes:
    """HU-06 / RF-04: nombre y teléfono."""

    def __init__(self, clientes: ClienteRepositorio):
        self._clientes = clientes

    def registrar(self, usuario: Usuario, nombre, telefono) -> Cliente:
        exigir(usuario, Permiso.REGISTRAR_CLIENTE)
        nombre = validar_texto_obligatorio(nombre, "Nombre del cliente", "HU-06")
        telefono = validar_texto_obligatorio(telefono, "Teléfono", "HU-06")
        return self._clientes.guardar(Cliente(None, nombre, telefono))

    def buscar_por_telefono(self, usuario: Usuario, telefono) -> list:
        exigir(usuario, Permiso.REGISTRAR_CLIENTE)
        return self._clientes.buscar_por_telefono((telefono or "").strip())
