class ErrorDeNegocio(Exception):
    """Error que el usuario puede corregir. Lleva un código del informe (RN-02, HU-03...)."""

    def __init__(self, codigo: str, mensaje: str):
        super().__init__(f"{codigo}: {mensaje}")
        self.codigo = codigo
        self.mensaje = mensaje


class PermisoDenegadoError(ErrorDeNegocio):
    def __init__(self, mensaje: str = "Su rol no permite realizar esta operación."):
        super().__init__("PERMISO", mensaje)


class CredencialesInvalidasError(ErrorDeNegocio):
    def __init__(self):
        # CP-01: mensaje genérico, no dice si falló el usuario o la contraseña
        super().__init__("HU-01", "Usuario o contraseña incorrectos.")
