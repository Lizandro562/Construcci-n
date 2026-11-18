from polleria.dominio.entidades import Producto, Usuario
from polleria.dominio.errores import ErrorDeNegocio
from polleria.dominio.reglas import convertir_precio, validar_texto_obligatorio
from polleria.dominio.repositorios import ProductoRepositorio
from .permisos import Permiso, exigir


class GestionarProductos:
    """HU-03, HU-04, RF-03."""

    def __init__(self, productos: ProductoRepositorio):
        self._productos = productos

    def listar(self, usuario: Usuario, solo_activos: bool = True) -> list:
        exigir(usuario, Permiso.LISTAR_PRODUCTOS)
        return self._productos.listar(solo_activos)

    def registrar(self, usuario: Usuario, codigo, nombre, categoria, precio) -> Producto:
        exigir(usuario, Permiso.GESTIONAR_PRODUCTOS)
        codigo = validar_texto_obligatorio(codigo, "Código", "HU-03").upper()
        nombre = validar_texto_obligatorio(nombre, "Nombre", "HU-03")
        categoria = validar_texto_obligatorio(categoria, "Categoría", "HU-03")
        precio = convertir_precio(precio)
        if self._productos.buscar_por_codigo(codigo) is not None:     # HU-03: código único
            raise ErrorDeNegocio("HU-03", f"Ya existe un producto con el código {codigo}.")
        return self._productos.guardar(Producto(None, codigo, nombre, categoria, precio))

    def editar(self, usuario: Usuario, id_producto: int, nombre, categoria, precio) -> Producto:
        exigir(usuario, Permiso.GESTIONAR_PRODUCTOS)
        producto = self._productos.obtener(id_producto)
        if producto is None:
            raise ErrorDeNegocio("HU-03", "El producto ya no existe.")
        producto.nombre = validar_texto_obligatorio(nombre, "Nombre", "HU-03")
        producto.categoria = validar_texto_obligatorio(categoria, "Categoría", "HU-03")
        producto.precio = convertir_precio(precio)    # RN-04: no altera pedidos anteriores
        return self._productos.guardar(producto)

    def desactivar(self, usuario: Usuario, id_producto: int) -> None:   # HU-04
        exigir(usuario, Permiso.GESTIONAR_PRODUCTOS)
        producto = self._productos.obtener(id_producto)
        if producto is None:
            raise ErrorDeNegocio("HU-04", "El producto ya no existe.")
        producto.activo = False
        self._productos.guardar(producto)
