import bcrypt

from polleria.dominio.repositorios import HasheadorPassword


class HasheadorBcrypt(HasheadorPassword):
    """RNF-01: hash con sal. Solo esta clase conoce bcrypt."""

    def __init__(self, rondas: int = 12):
        self._rondas = rondas

    def hashear(self, password: str) -> str:
        return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(self._rondas)).decode("ascii")

    def verificar(self, password: str, hash_guardado: str) -> bool:
        try:
            return bcrypt.checkpw(password.encode("utf-8"), hash_guardado.encode("ascii"))
        except ValueError:      # hash inválido (p. ej. 'HASH_PENDIENTE') o contraseña > 72 bytes
            return False
