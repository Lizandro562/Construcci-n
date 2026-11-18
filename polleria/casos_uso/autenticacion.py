from polleria.dominio.entidades import Usuario
from polleria.dominio.errores import CredencialesInvalidasError
from polleria.dominio.repositorios import HasheadorPassword, UsuarioRepositorio


class IniciarSesion:
    """HU-01 / RF-01. (Cerrar sesión, HU-05, solo descarta al usuario en la pantalla.)"""

    def __init__(self, usuarios: UsuarioRepositorio, hasheador: HasheadorPassword):
        self._usuarios = usuarios
        self._hasheador = hasheador

    def ejecutar(self, login: str, password: str) -> Usuario:
        usuario = self._usuarios.buscar_por_login((login or "").strip())
        if (usuario is None or not usuario.activo
                or not self._hasheador.verificar(password or "", usuario.hash_password)):
            raise CredencialesInvalidasError()
        return usuario
