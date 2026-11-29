import re

from polleria.dominio.entidades import Rol, Usuario
from polleria.dominio.errores import ErrorDeNegocio
from polleria.dominio.reglas import validar_texto_obligatorio
from polleria.dominio.repositorios import HasheadorPassword, UsuarioRepositorio
from .permisos import Permiso, exigir

MIN_PASSWORD = 6          # SUPUESTO: el informe no fija la longitud mínima de la contraseña


def _validar_login(login) -> str:
    login = (login or "").strip().lower()
    if len(login) < 3 or not re.fullmatch(r"[a-z0-9._-]+", login):
        raise ErrorDeNegocio("HU-02", "El usuario debe tener al menos 3 caracteres: letras, números, "
                                      "punto, guion o guion bajo, sin espacios.")
    return login


def _validar_password(password) -> str:
    password = password or ""
    if len(password) < MIN_PASSWORD or len(password.encode("utf-8")) > 72:
        raise ErrorDeNegocio("HU-02", f"La contraseña debe tener entre {MIN_PASSWORD} y 72 caracteres.")
    return password


class GestionarCuentas:
    """HU-02 / RF-02: el Administrador crea las cuentas internas y asigna roles (sin registro público)."""

    def __init__(self, usuarios: UsuarioRepositorio, hasheador: HasheadorPassword):
        self._usuarios = usuarios
        self._hasheador = hasheador

    def listar(self, usuario: Usuario) -> list:
        exigir(usuario, Permiso.GESTIONAR_CUENTAS)
        return self._usuarios.listar()

    def crear(self, usuario: Usuario, nombre, login, password, rol: Rol) -> Usuario:
        exigir(usuario, Permiso.GESTIONAR_CUENTAS)
        nombre = validar_texto_obligatorio(nombre, "Nombre completo", "HU-02")
        login = _validar_login(login)
        password = _validar_password(password)
        if self._usuarios.buscar_por_login(login) is not None:
            raise ErrorDeNegocio("HU-02", f"Ya existe una cuenta con el usuario «{login}».")
        nueva = Usuario(None, nombre, login, self._hasheador.hashear(password), rol, True)   # RNF-01
        return self._usuarios.guardar(nueva)

    def cambiar_estado(self, usuario: Usuario, id_usuario: int, activa: bool) -> Usuario:
        exigir(usuario, Permiso.GESTIONAR_CUENTAS)
        objetivo = self._obtener(id_usuario)
        if not activa:
            if objetivo.id_usuario == usuario.id_usuario:
                raise ErrorDeNegocio("HU-02", "No puede desactivar su propia cuenta.")
            self._exigir_otro_administrador(objetivo)
        objetivo.activo = activa
        return self._usuarios.guardar(objetivo)

    def cambiar_rol(self, usuario: Usuario, id_usuario: int, rol: Rol) -> Usuario:
        exigir(usuario, Permiso.GESTIONAR_CUENTAS)
        objetivo = self._obtener(id_usuario)
        if objetivo.rol == Rol.ADMINISTRADOR and rol != Rol.ADMINISTRADOR:
            self._exigir_otro_administrador(objetivo)
        objetivo.rol = rol
        return self._usuarios.guardar(objetivo)

    def restablecer_password(self, usuario: Usuario, id_usuario: int, nueva) -> Usuario:
        exigir(usuario, Permiso.GESTIONAR_CUENTAS)
        objetivo = self._obtener(id_usuario)
        objetivo.hash_password = self._hasheador.hashear(_validar_password(nueva))
        return self._usuarios.guardar(objetivo)

    # ---------- apoyo ----------
    def _obtener(self, id_usuario: int) -> Usuario:
        objetivo = self._usuarios.obtener(id_usuario)
        if objetivo is None:
            raise ErrorDeNegocio("HU-02", "La cuenta ya no existe.")
        return objetivo

    def _exigir_otro_administrador(self, objetivo: Usuario) -> None:
        """Siempre debe quedar al menos un Administrador activo."""
        if objetivo.rol == Rol.ADMINISTRADOR and objetivo.activo:
            otros = [u for u in self._usuarios.listar()
                     if u.rol == Rol.ADMINISTRADOR and u.activo and u.id_usuario != objetivo.id_usuario]
            if not otros:
                raise ErrorDeNegocio("HU-02", "Debe quedar al menos un Administrador activo.")
