"""Datos ficticios (RNF-08). Misma información que sql/polleria_completo_pgadmin.sql."""
from decimal import Decimal

from polleria.dominio.entidades import Cliente, Producto, Rol, Usuario

CLAVE_DEMO = "Demo123!"        # solo para pruebas locales con datos ficticios
USUARIOS_DEMO = [
    ("Admin Demo", "admin", Rol.ADMINISTRADOR),
    ("Atencion Demo", "atencion", Rol.ATENCION),
    ("Cocina Demo", "cocina", Rol.COCINA),
    ("Caja Demo", "caja", Rol.CAJA),
]
PRODUCTOS_DEMO = [
    ("POL-001", "Cuarto de pollo a la brasa", "POLLO", "18.00"),
    ("POL-002", "Medio pollo a la brasa", "POLLO", "35.00"),
    ("ACO-001", "Porcion de papas fritas", "ACOMPANAMIENTO", "8.00"),
    ("ACO-002", "Ensalada fresca", "ACOMPANAMIENTO", "6.00"),
    ("BEB-001", "Gaseosa personal", "BEBIDA", "5.00"),
    ("BEB-002", "Jarra de chicha morada", "BEBIDA", "12.00"),
]


def cargar_datos_demo(usuarios, productos, clientes, hasheador) -> None:
    hash_demo = hasheador.hashear(CLAVE_DEMO)
    for nombre, login, rol in USUARIOS_DEMO:
        usuarios.agregar(Usuario(None, nombre, login, hash_demo, rol))
    for codigo, nombre, categoria, precio in PRODUCTOS_DEMO:
        productos.guardar(Producto(None, codigo, nombre, categoria, Decimal(precio)))
    clientes.guardar(Cliente(None, "Cliente Demo", "999000111"))
