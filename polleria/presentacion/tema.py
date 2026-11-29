"""Diseño visual de la aplicación: colores, fuentes y estilos de los widgets ttk."""
from tkinter import font as tkfont
from tkinter import ttk

FUENTE = "Segoe UI"
FUENTE_TITULO = FUENTE        # se reemplaza por «Boogaloo» si está instalada
FUENTE_TEXTO = FUENTE         # se reemplaza por «Capriola» si está instalada

# Paleta del diseño del login (La Brasa Dorada)
PRIMARIO = "#9C2A00"
PRIMARIO_OSCURO = "#7E2200"
PRIMARIO_CLARO = "#F7EFEB"
ACENTO = "#D68200"
EXITO = "#2E6B34"
SUPERFICIE_OSCURA = "#1A1412"
FONDO = "#FFFDF9"
TARJETA = "#FFFFFF"
TEXTO = "#241A15"
TEXTO_SUAVE = "#58423B"
BORDE = "#DCCFC8"
ENCABEZADO_TABLA = "#F7EFEB"
PESTANA = "#F3E9E4"


def peso_titulo() -> str:
    """Las fuentes de título (Boogaloo, Berlin Sans FB Demi) ya son gruesas: no llevan negrita."""
    return "bold" if FUENTE_TITULO == FUENTE else "normal"


def aplicar_tema(raiz) -> None:
    """Aplica el tema a toda la ventana. Se llama una vez, antes de crear las pantallas."""
    global FUENTE_TITULO, FUENTE_TEXTO
    instaladas = set(tkfont.families(raiz))
    FUENTE_TITULO = next((f for f in ("Boogaloo", "Berlin Sans FB Demi") if f in instaladas), FUENTE)
    FUENTE_TEXTO = "Capriola" if "Capriola" in instaladas else FUENTE
    estilo = ttk.Style(raiz)
    estilo.theme_use("clam")
    raiz.configure(background=FONDO)

    estilo.configure(".", background=FONDO, foreground=TEXTO, font=(FUENTE, 10),
                     bordercolor=BORDE, lightcolor=FONDO, darkcolor=FONDO, focuscolor=FONDO)
    estilo.configure("TFrame", background=FONDO)
    estilo.configure("TLabel", background=FONDO, foreground=TEXTO)

    # Tarjetas blancas (login)
    estilo.configure("Tarjeta.TFrame", background=TARJETA)
    estilo.configure("Tarjeta.TLabel", background=TARJETA, foreground=TEXTO)
    estilo.configure("Suave.Tarjeta.TLabel", background=TARJETA, foreground=TEXTO_SUAVE,
                     font=(FUENTE, 9))
    estilo.configure("Titulo.Tarjeta.TLabel", background=TARJETA, foreground=TEXTO,
                     font=(FUENTE, 22, "bold"))
    estilo.configure("Campo.Tarjeta.TLabel", background=TARJETA, foreground=TEXTO,
                     font=(FUENTE, 9, "bold"))
    estilo.configure("Tarjeta.TCheckbutton", background=TARJETA, foreground=TEXTO_SUAVE,
                     font=(FUENTE, 9))
    estilo.map("Tarjeta.TCheckbutton", background=[("active", TARJETA)])

    # Botones
    estilo.configure("TButton", background=TARJETA, foreground=TEXTO, bordercolor=BORDE,
                     lightcolor=TARJETA, darkcolor=TARJETA, relief="flat", borderwidth=1,
                     focusthickness=0, padding=(14, 7))
    estilo.map("TButton", background=[("pressed", PRIMARIO_CLARO), ("active", PRIMARIO_CLARO)],
               bordercolor=[("active", PRIMARIO)])
    estilo.configure("Acento.TButton", background=PRIMARIO, foreground="#FFFFFF",
                     bordercolor=PRIMARIO, lightcolor=PRIMARIO, darkcolor=PRIMARIO,
                     font=(FUENTE, 10, "bold"), padding=(18, 9))
    estilo.map("Acento.TButton", background=[("pressed", PRIMARIO_OSCURO), ("active", PRIMARIO_OSCURO)],
               bordercolor=[("active", PRIMARIO_OSCURO)], foreground=[("active", "#FFFFFF")])

    estilo.configure("Pequeno.TButton", background=PRIMARIO, foreground="#FFFFFF",
                     bordercolor=PRIMARIO, lightcolor=PRIMARIO, darkcolor=PRIMARIO,
                     font=(FUENTE, 8, "bold"), padding=(10, 7))
    estilo.map("Pequeno.TButton", background=[("pressed", PRIMARIO_OSCURO), ("active", PRIMARIO_OSCURO)],
               foreground=[("active", "#FFFFFF")])

    # Campos de texto y listas desplegables
    for campo in ("TEntry", "TCombobox", "TSpinbox"):
        estilo.configure(campo, fieldbackground=TARJETA, background=TARJETA, foreground=TEXTO,
                         bordercolor=BORDE, lightcolor=BORDE, darkcolor=BORDE, padding=6,
                         insertcolor=TEXTO, arrowcolor=TEXTO_SUAVE)
        estilo.map(campo, bordercolor=[("focus", PRIMARIO)], lightcolor=[("focus", PRIMARIO)],
                   darkcolor=[("focus", PRIMARIO)])
    estilo.map("TCombobox", fieldbackground=[("readonly", TARJETA)],
               selectbackground=[("readonly", TARJETA)], selectforeground=[("readonly", TEXTO)])

    # Marcos con título
    estilo.configure("TLabelframe", background=FONDO, bordercolor=BORDE, lightcolor=FONDO,
                     darkcolor=FONDO, relief="solid", borderwidth=1)
    estilo.configure("TLabelframe.Label", background=FONDO, foreground=PRIMARIO_OSCURO,
                     font=(FUENTE, 10, "bold"))

    # Pestañas
    estilo.configure("TNotebook", background=FONDO, borderwidth=0, tabmargins=(8, 8, 8, 0))
    estilo.configure("TNotebook.Tab", background=PESTANA, foreground=TEXTO_SUAVE,
                     padding=(22, 10), borderwidth=0, font=(FUENTE, 10))
    estilo.map("TNotebook.Tab",
               background=[("selected", FONDO), ("active", PRIMARIO_CLARO)],
               foreground=[("selected", PRIMARIO)],
               font=[("selected", (FUENTE, 10, "bold"))])

    # Tablas
    estilo.configure("Treeview", background=TARJETA, fieldbackground=TARJETA, foreground=TEXTO,
                     rowheight=26, bordercolor=BORDE, lightcolor=BORDE, darkcolor=BORDE,
                     borderwidth=1, font=(FUENTE, 10))
    estilo.map("Treeview", background=[("selected", PRIMARIO)], foreground=[("selected", "#FFFFFF")])
    estilo.configure("Treeview.Heading", background=ENCABEZADO_TABLA, foreground=TEXTO,
                     font=(FUENTE, 10, "bold"), relief="flat", padding=(8, 8), borderwidth=0)
    estilo.map("Treeview.Heading", background=[("active", PRIMARIO_CLARO)])

    estilo.configure("Horizontal.TScrollbar", background=ENCABEZADO_TABLA, troughcolor=FONDO,
                     bordercolor=FONDO, arrowcolor=TEXTO_SUAVE)
