import os
from contextlib import contextmanager
from pathlib import Path

import psycopg2

from polleria.dominio.errores import ErrorDeNegocio

# Restricciones de sql/polleria_completo_pgadmin.sql -> (código del informe, mensaje)
_UNICOS = {
    "uq_producto_codigo": ("HU-03", "Ya existe un producto con ese código."),
    "uq_venta_pedido": ("RN-08", "Este pedido ya fue cobrado."),
    "uq_usuario_login": ("HU-02", "Ya existe una cuenta con ese usuario."),
}
_CHECKS = {
    "ck_producto_precio": ("HU-03", "El precio debe ser mayor que cero."),
    "ck_detalle_cantidad": ("RN-02", "La cantidad debe ser mayor que cero."),
    "ck_detalle_precio": ("RN-02", "El precio aplicado debe ser mayor que cero."),
    "ck_pedido_delivery": ("RN-10", "Un pedido delivery requiere cliente y dirección."),
    "ck_historial_motivo": ("RF-08", "Cancelar exige un motivo."),
}


def traducir_error(error: psycopg2.Error):
    """Devuelve un ErrorDeNegocio si el error de PostgreSQL es una regla; si no, None."""
    restriccion = getattr(getattr(error, "diag", None), "constraint_name", None)
    if error.pgcode == "23505" and restriccion in _UNICOS:
        return ErrorDeNegocio(*_UNICOS[restriccion])
    if error.pgcode == "23514" and restriccion in _CHECKS:
        return ErrorDeNegocio(*_CHECKS[restriccion])
    if error.pgcode == "P0001":                      # RAISE EXCEPTION de un trigger
        mensaje = error.diag.message_primary or str(error)
        codigo, separador, texto = mensaje.partition(": ")
        if separador and codigo[:3] in ("RN-", "RF-"):
            return ErrorDeNegocio(codigo, texto)
        return ErrorDeNegocio("BD", mensaje)
    return None


def cargar_env(ruta: Path = None) -> None:
    """Lee el archivo .env de la raíz del proyecto (líneas CLAVE=valor).
    Las variables de entorno ya definidas tienen prioridad sobre el archivo."""
    ruta = ruta or Path(__file__).resolve().parents[2] / ".env"
    if not ruta.is_file():
        return
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, _, valor = linea.partition("=")
        os.environ.setdefault(clave.strip(), valor.strip().strip('"').strip("'"))


class BaseDeDatos:
    def __init__(self, conexion):
        self._conexion = conexion

    @classmethod
    def desde_entorno(cls, dbname: str = None) -> "BaseDeDatos":
        """Lee PGHOST, PGPORT, PGDATABASE, PGUSER y PGPASSWORD del entorno o del archivo .env
        (nada de claves en el código). `dbname` permite abrir otra base, p. ej. la de pruebas."""
        cargar_env()
        parametros = dict(
            host=os.getenv("PGHOST", "localhost"), port=os.getenv("PGPORT", "5432"),
            dbname=dbname or os.getenv("PGDATABASE", "polleria"), user=os.getenv("PGUSER", "postgres"),
            password=os.getenv("PGPASSWORD", ""))
        try:
            return cls(psycopg2.connect(client_encoding="UTF8", **parametros))
        except UnicodeDecodeError as error:
            # PostgreSQL en Windows (idioma español) responde los errores en Windows-1252 y
            # psycopg2 intenta leerlos como UTF-8. La excepción guarda los bytes originales:
            # se decodifican bien para mostrar el mensaje real.
            texto = error.object.decode("cp1252", errors="replace").strip()
            raise psycopg2.OperationalError(texto) from None

    def cerrar(self) -> None:
        self._conexion.close()

    @contextmanager
    def transaccion(self):
        cursor = self._conexion.cursor()
        try:
            yield cursor
            self._conexion.commit()
        except psycopg2.Error as error:
            self._conexion.rollback()
            traducido = traducir_error(error)
            if traducido is not None:
                raise traducido from error
            raise
        except Exception:
            self._conexion.rollback()
            raise
        finally:
            cursor.close()
