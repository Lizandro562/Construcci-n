# Sistema de Gestión de Pedidos y Ventas para una Pollería

Proyecto de Construcción de Software (UNAS). Aplicación de escritorio en Python + Tkinter con base de datos PostgreSQL.

## Arquitectura (arquitectura limpia)

```
presentacion (Tkinter) -> casos_uso -> dominio <- infraestructura (PostgreSQL, bcrypt, memoria)
```

`polleria/inicio.py` conecta los objetos (inyección de dependencias). El dominio no importa Tkinter ni psycopg2.

## Puesta en marcha

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**Sin base de datos** (datos de demostración en memoria):

```powershell
python main.py --memoria
```

**Con PostgreSQL:** en pgAdmin crear la base `polleria`, abrir su Query Tool, cargar `sql/polleria_completo_pgadmin.sql` y ejecutar (F5). Luego copiar `.env.example` como `.env`, completar `PGPASSWORD` (y `PGDATABASE` si la base tiene otro nombre) y ejecutar:

```powershell
python main.py
```

Usuarios de demostración (datos ficticios): `admin`, `atencion`, `cocina`, `caja`; contraseña `Demo123!`.

## Pruebas

Hay dos tipos de pruebas automáticas (Tablas 17 y 18 del informe):

| Tipo | Archivo | Qué usa |
|---|---|---|
| PU (unitarias) | `tests/test_casos_uso.py` | Casos de uso con repositorios en memoria. Sin ventanas ni base de datos. |
| PS (sistema) | `tests/test_sistema.py` | Casos de uso y repositorios PostgreSQL sobre la base de prueba. |

Las pruebas de aceptación (PA) no se automatizan: se hacen usando la aplicación con cada rol y se documentan en la Tabla 19.

### Preparar la base de prueba (una sola vez)

1. En pgAdmin: clic derecho en *Databases* > *Create* > *Database...* > nombre `polleria_prueba` > *Save*. Déjela vacía: las pruebas cargan `sql/polleria_completo_pgadmin.sql` solas.
2. En `.env` agregue la línea `PGDATABASE_PRUEBA=polleria_prueba` (ver `.env.example`).

Cada prueba PS **borra y recrea** la base de prueba antes de ejecutarse; nunca toca la base `polleria`.

### Ejecutar

```powershell
python ejecutar_pruebas.py                          # ventana con PU y PS (F12 guarda la captura)
python -m unittest discover -s tests -t . -v        # lo mismo en la terminal
python -m unittest tests.test_casos_uso -v          # solo PU
```

En VS Code: panel *Testing* (icono del matraz) o *Run and Debug* > "Pruebas (ventana)".
Si PostgreSQL no está disponible, las PS aparecen como «Omitida» y las PU se ejecutan igual.
