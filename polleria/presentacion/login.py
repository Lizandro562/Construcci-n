import os
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox, ttk

try:
    from PIL import Image, ImageDraw, ImageTk
except ImportError:      # sin Pillow la pantalla funciona igual, solo que sin la foto
    Image = ImageDraw = ImageTk = None

from . import tema
from .mensajes import mostrar_error

# Datos ficticios de la «demo rápida» (RNF-08). Ponga MOSTRAR_DEMO = False para ocultar esa barra.
MOSTRAR_DEMO = True
USUARIO_DEMO = "admin"
CLAVE_DEMO = "Demo123!"

# Módulo de entrada -> pestaña que se abre primero (si la cuenta tiene acceso a ella)
MODULOS = [
    ("Administración (Reportes y Cierre)", "Productos"),
    ("Caja y Facturación (Cobro y Arqueo)", "Cobro"),
    ("Horno y Cocina (Pedidos y Tiempos)", "Cocina"),
    ("Atención / Mozos (Comandas de Mesa)", "Nuevo pedido"),
]

RUTA_FOTO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "recursos",
                         "calidad_tradicion.png")

FONDO_DERECHO = "#FAFBFA"
BORDE_CAMPO = "#D9DEDC"
GRIS = "#6B7280"
GRIS_CLARO = "#A0A6AD"
OSCURO = "#1F2328"
MARGEN = 36


def _mezclar(color1: str, color2: str, t: float) -> str:
    a = [int(color1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(color2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


def _redondeado(lienzo, x1, y1, x2, y2, radio, **opciones):
    puntos = [x1 + radio, y1, x2 - radio, y1, x2, y1, x2, y1 + radio, x2, y2 - radio, x2, y2,
              x2 - radio, y2, x1 + radio, y2, x1, y2, x1, y2 - radio, x1, y1 + radio, x1, y1]
    return lienzo.create_polygon(puntos, smooth=True, **opciones)


def _pildora(padre, texto, color_texto, fondo, borde, fuente, fondo_padre):
    """Etiqueta con bordes redondeados (un Canvas del tamaño del texto)."""
    medida = tkfont.Font(font=fuente)
    ancho, alto = medida.measure(texto) + 26, medida.metrics("linespace") + 10
    lienzo = tk.Canvas(padre, width=ancho, height=alto, background=fondo_padre, highlightthickness=0)
    _redondeado(lienzo, 1, 1, ancho - 1, alto - 1, (alto - 2) // 2, fill=fondo, outline=borde)
    lienzo.create_text(ancho // 2, alto // 2, text=texto, fill=color_texto, font=fuente)
    return lienzo


class CampoIcono(tk.Frame):
    """Campo de texto con icono a la izquierda y texto de ayuda (placeholder), como en el diseño."""

    def __init__(self, master, icono, ayuda, variable, oculto=False):
        super().__init__(master, background="#FFFFFF", highlightthickness=1,
                         highlightbackground=BORDE_CAMPO)
        tk.Label(self, text=icono, font=("Segoe UI Emoji", 11), background="#FFFFFF",
                 foreground="#8A9099").pack(side="left", padx=(12, 6))
        self._ojo = None
        if oculto:
            self._ojo = tk.Label(self, text="👁", font=("Segoe UI Emoji", 11), cursor="hand2",
                                 background="#FFFFFF", foreground="#8A9099")
            self._ojo.pack(side="right", padx=(6, 12))
            self._ojo.bind("<Button-1>", lambda _e: self._alternar())
        self.entrada = tk.Entry(self, textvariable=variable, relief="flat", borderwidth=0,
                                background="#FFFFFF", foreground=OSCURO, insertbackground=OSCURO,
                                highlightthickness=0, font=(tema.FUENTE, 10),
                                show="•" if oculto else "")
        self.entrada.pack(side="left", fill="x", expand=True, ipady=7)
        self._ayuda = tk.Label(self, text=ayuda, background="#FFFFFF", foreground=GRIS_CLARO,
                               font=(tema.FUENTE, 10))
        self._ayuda.place(in_=self.entrada, x=2, rely=0.5, anchor="w")
        self._ayuda.bind("<Button-1>", lambda _e: self.entrada.focus_set())
        variable.trace_add("write", lambda *_: self._actualizar_ayuda(variable))
        self.entrada.bind("<FocusIn>", lambda _e: self.config(highlightbackground=tema.PRIMARIO))
        self.entrada.bind("<FocusOut>", lambda _e: self.config(highlightbackground=BORDE_CAMPO))

    def _actualizar_ayuda(self, variable):
        if variable.get():
            self._ayuda.place_forget()
        else:
            self._ayuda.place(in_=self.entrada, x=2, rely=0.5, anchor="w")

    def _alternar(self):
        self.entrada.config(show="" if self.entrada.cget("show") else "•")

    def focus(self):
        self.entrada.focus_set()


class PantallaLogin(tk.Frame):
    """Login (HU-01, RF-01) con el diseño «BRASA & POLLO». Las cuentas son internas (HU-02)."""

    def __init__(self, master, casos, al_exito):
        super().__init__(master, background=FONDO_DERECHO)
        self._casos = casos
        self._al_exito = al_exito
        self.var_login = tk.StringVar()
        self.var_password = tk.StringVar()
        self.var_modulo = tk.StringVar(value=MODULOS[1][0])

        self.columnconfigure(0, weight=5, uniform="columnas")
        self.columnconfigure(1, weight=7, uniform="columnas")
        self.rowconfigure(0, weight=1)

        self._foto_original = None          # foto «Calidad & Tradición» bajo la marca
        self._foto = None
        if Image is not None and os.path.exists(RUTA_FOTO):
            try:
                # la foto original trae un marco rojizo de unos 8 px: se recorta
                self._foto_original = Image.open(RUTA_FOTO).convert("RGB").crop((9, 5, 313, 179))
            except OSError:
                pass

        self._lienzo = tk.Canvas(self, highlightthickness=0, background="#1B1512")
        self._lienzo.grid(row=0, column=0, sticky="nsew")
        self._lienzo.bind("<Configure>", self._dibujar_marca)

        derecho = tk.Frame(self, background=FONDO_DERECHO)
        derecho.grid(row=0, column=1, sticky="nsew")
        self._construir_formulario(derecho)

        self.entrada_login = self._campo_usuario.entrada
        self.entrada_password = self._campo_clave.entrada
        self.entrada_login.bind("<Return>", lambda _e: self.entrada_password.focus())
        self.entrada_password.bind("<Return>", lambda _e: self.ingresar())
        self.entrada_login.focus()

    # ------------------------------------------------------------------ formulario
    def _construir_formulario(self, derecho):
        fondo = FONDO_DERECHO
        titulo, peso = tema.FUENTE_TITULO, tema.peso_titulo()

        superior = tk.Frame(derecho, background=fondo)
        superior.pack(fill="x", padx=48, pady=(26, 0))
        tk.Label(superior, text="🔒  Conexión Segura SSL • Red Local de Pollería", font=(tema.FUENTE, 8),
                 background=fondo, foreground=GRIS).pack(side="left")
        _pildora(superior, "Sede Principal #01", GRIS, "#F1F3F2", BORDE_CAMPO,
                 (tema.FUENTE, 8, "bold"), fondo).pack(side="right")

        formulario = tk.Frame(derecho, background=fondo)
        formulario.place(relx=0.5, rely=0.5, anchor="center", width=470)

        fila = tk.Frame(formulario, background=fondo)
        fila.pack(fill="x")
        tk.Label(fila, text="¡Bienvenido!", font=(titulo, 28, peso), background=fondo,
                 foreground=tema.PRIMARIO).pack(side="left")
        _pildora(fila, "🏢  Acceso de Personal", tema.PRIMARIO, "#FBEEE9", "#EBCFC4",
                 (tema.FUENTE, 8, "bold"), fondo).pack(side="right")
        tk.Label(formulario, text="Ingresa a tu cuenta para continuar al panel operativo.",
                 font=(tema.FUENTE, 9), background=fondo, foreground=GRIS).pack(anchor="w", pady=(0, 14))

        self._rotulo(formulario, "Usuario del Sistema", "ID de Colaborador", GRIS)
        self._campo_usuario = CampoIcono(formulario, "👤", "Ingresa tu usuario", self.var_login)
        self._campo_usuario.pack(fill="x", pady=(5, 10))

        self._rotulo(formulario, "Contraseña", "¿Olvidaste tu contraseña?", tema.PRIMARIO,
                     accion=self._olvido)
        self._campo_clave = CampoIcono(formulario, "🔒", "Ingresa tu contraseña", self.var_password,
                                       oculto=True)
        self._campo_clave.pack(fill="x", pady=(5, 10))

        self._rotulo(formulario, "Módulo de Entrada:", "Turno Tarde / Noche", tema.PRIMARIO)
        ttk.Combobox(formulario, textvariable=self.var_modulo, state="readonly",
                     values=[m[0] for m in MODULOS], font=(tema.FUENTE, 10)).pack(
            fill="x", pady=(5, 12), ipady=3)

        ttk.Button(formulario, text="→   INICIAR SESIÓN", style="Acento.TButton",
                   command=self.ingresar).pack(fill="x", ipady=3)

        nuevo = tk.Frame(formulario, background=fondo)
        nuevo.pack(fill="x", pady=(14, 0))
        texto = tk.Frame(nuevo, background=fondo)
        texto.pack(side="left")
        tk.Label(texto, text="¿Eres nuevo colaborador en la pollería?", font=(tema.FUENTE, 8, "bold"),
                 background=fondo, foreground=OSCURO).pack(anchor="w")
        tk.Label(texto, text="Solicita tu usuario o regístrate en el sistema", font=(tema.FUENTE, 8),
                 background=fondo, foreground=GRIS).pack(anchor="w")
        ttk.Button(nuevo, text="👤+  Crear una cuenta nueva", style="Pequeno.TButton",
                   command=self._cuenta_nueva).pack(side="right")

        if MOSTRAR_DEMO:
            demo = tk.Frame(formulario, background="#F3F5F4", highlightthickness=1,
                            highlightbackground=BORDE_CAMPO)
            demo.pack(fill="x", pady=(12, 0))
            tk.Label(demo, text="ⓘ  Demo rápida: usuario", font=(tema.FUENTE, 8), background="#F3F5F4",
                     foreground=GRIS).pack(side="left", padx=(10, 4), pady=9)
            for valor, relleno in ((USUARIO_DEMO, None), ("/ pass", "texto"), (CLAVE_DEMO, None)):
                if relleno:
                    tk.Label(demo, text=valor, font=(tema.FUENTE, 8), background="#F3F5F4",
                             foreground=GRIS).pack(side="left", padx=2)
                else:
                    tk.Label(demo, text=valor, font=("Consolas", 8), background="#FFFFFF",
                             foreground=OSCURO, highlightthickness=1, highlightbackground=BORDE_CAMPO,
                             padx=5).pack(side="left", padx=2)
            auto = tk.Label(demo, text="Autocompletar", font=(tema.FUENTE, 8, "bold"), cursor="hand2",
                            background="#F3F5F4", foreground=tema.PRIMARIO)
            auto.pack(side="right", padx=10)
            auto.bind("<Button-1>", lambda _e: self._autocompletar())

        pie = tk.Frame(derecho, background=fondo)
        pie.place(relx=0.5, rely=1.0, y=-26, anchor="s")
        tk.Label(pie, text="Sistema de Gestión de Pedidos y Ventas", font=(tema.FUENTE, 8, "bold"),
                 background=fondo, foreground=OSCURO).pack()
        tk.Label(pie, text="© 2026 BRASA & POLLO | Sistema interno • Curso Construcción de Software",
                 font=(tema.FUENTE, 8), background=fondo, foreground=GRIS).pack()

    def _rotulo(self, padre, izquierda, derecha, color_derecha, accion=None):
        fila = tk.Frame(padre, background=FONDO_DERECHO)
        fila.pack(fill="x")
        tk.Label(fila, text=izquierda, font=(tema.FUENTE, 10, "bold"), background=FONDO_DERECHO,
                 foreground=OSCURO).pack(side="left")
        lado = tk.Label(fila, text=derecha, font=(tema.FUENTE, 8, "bold" if accion else "normal"),
                        background=FONDO_DERECHO, foreground=color_derecha,
                        cursor="hand2" if accion else "")
        lado.pack(side="right")
        if accion:
            lado.bind("<Button-1>", lambda _e: accion())

    # ------------------------------------------------------------------ panel de marca
    def _foto_redondeada(self, ancho, alto):
        """Foto recortada por arriba (el texto va abajo) con esquinas redondeadas."""
        original = self._foto_original
        escala = ancho / original.width
        desde = max(0, round(original.height - alto / escala))
        recorte = original.crop((0, desde, original.width, original.height))
        recorte = recorte.resize((ancho, alto), Image.LANCZOS).convert("RGBA")
        mascara = Image.new("L", (ancho, alto), 0)
        ImageDraw.Draw(mascara).rounded_rectangle((0, 0, ancho - 1, alto - 1), radius=14, fill=255)
        recorte.putalpha(mascara)
        return ImageTk.PhotoImage(recorte)

    def _dibujar_marca(self, _evento=None):
        c = self._lienzo
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 220 or h < 420:
            return
        m = MARGEN
        titulo, peso = tema.FUENTE_TITULO, tema.peso_titulo()
        base = lambda y: _mezclar("#2B1F1A", "#14100E", min(1.0, y / h))

        for i in range(60):                                     # fondo oscuro degradado
            color = base(h * i / 60)
            c.create_rectangle(0, h * i / 60, w, h * (i + 1) / 60 + 1, fill=color, outline=color)
        cx, cy = w * 0.68, h * 0.74                             # resplandor de brasa
        for i in range(26):
            t = i / 25
            radio = w * 0.95 * (1 - t) + 20
            color = _mezclar(base(cy), "#4B3417", (t ** 1.6) * 0.85)
            c.create_oval(cx - radio, cy - radio * 0.75, cx + radio, cy + radio * 0.75,
                          fill=color, outline=color)

        def vidrio(y, claridad=0.07):
            return _mezclar(base(y), "#FFFFFF", claridad)

        # --- tarjeta de marca ---
        y0 = 34
        _redondeado(c, m, y0, w - m, y0 + 66, 16, fill=vidrio(y0 + 33, 0.08),
                    outline=vidrio(y0 + 33, 0.16))
        c.create_oval(m + 14, y0 + 11, m + 58, y0 + 55, fill="#F2E3C8", outline="#D9B98A")
        c.create_text(m + 36, y0 + 34, text="🍗", font=("Segoe UI Emoji", 17), fill=tema.PRIMARIO)
        nombre = c.create_text(m + 72, y0 + 22, text="BRASA & POLLO", anchor="w",
                               font=(titulo, 18, peso), fill="#FFFFFF")
        x = c.bbox(nombre)[2] + 10
        texto = c.create_text(x + 13, y0 + 22, text="PRO", font=(tema.FUENTE, 8, "bold"), fill="#C8B7A4")
        caja = c.bbox(texto)
        _redondeado(c, caja[0] - 8, caja[1] - 3, caja[2] + 8, caja[3] + 3, 9, fill="", outline="#8A7A6C")
        c.create_text(m + 72, y0 + 46, anchor="w", text="🔥 “El sabor que nos une”",
                      font=(tema.FUENTE, 9, "bold"), fill="#E9A23B")

        # --- foto «Calidad & Tradición» al pie de la marca ---
        y_foto = y0 + 66 + 14
        alto_foto = min(200, h - 570)           # lo que sobra de alto una vez colocado todo lo demás
        y_base = int(h * 0.285)
        if self._foto_original is not None and alto_foto >= 100:
            ancho_foto = w - 2 * m
            alto_foto = min(alto_foto, round(self._foto_original.height * ancho_foto / self._foto_original.width))
            self._foto = self._foto_redondeada(ancho_foto, alto_foto)
            c.create_image(m, y_foto, anchor="nw", image=self._foto)
            _redondeado(c, m, y_foto, m + ancho_foto, y_foto + alto_foto, 14, fill="",
                        outline=vidrio(y_foto, 0.18))
            y_base = y_foto + alto_foto + 22

        # --- insignia, titular y texto ---
        y = y_base
        texto = c.create_text(m + 28, y + 14, text="Portal Interno del Personal", anchor="w",
                              font=(tema.FUENTE, 8, "bold"), fill="#FF7A4D")
        x2 = c.bbox(texto)[2]
        insignia = _redondeado(c, m, y, x2 + 14, y + 28, 14, fill="#3B1F17", outline="#D9552B")
        c.tag_lower(insignia, texto)
        c.create_text(m + 14, y + 14, text="🛡", font=("Segoe UI Emoji", 8), fill="#FF7A4D")

        titular = c.create_text(m, y + 48, anchor="nw", width=w - 2 * m, fill="#FFFFFF",
                                text="Control integral de\npedidos, hornos y ventas",
                                font=(titulo, 22, peso))
        y = c.bbox(titular)[3] + 12
        parrafo = c.create_text(m, y, anchor="nw", width=w - 2 * m, fill="#D3C8C0",
                                text="Plataforma centralizada para la gestión eficiente de comandas en "
                                     "tiempo real, control de stock de pollos a la brasa y sincronización "
                                     "entre salón, cocina y caja.",
                                font=(tema.FUENTE, 10))
        y = c.bbox(parrafo)[3] + 20

        # --- tarjetas de roles ---
        ancho = (w - 2 * m - 12) / 2
        alto = 56
        roles = (("Administración", "Reportes & Cierre", "📊", "#FF6A3D"),
                 ("Caja & Cobros", "Boletas & Facturación", "🧾", "#E9A23B"),
                 ("Horno & Cocina", "KDS & Tiempos", "🍳", "#3FA45B"),
                 ("Atención / Mozos", "Comandas de Mesa", "🍽", "#E6E6E6"))
        for i, (rol, detalle, icono, color) in enumerate(roles):
            fx, fy = m + (i % 2) * (ancho + 12), y + (i // 2) * (alto + 10)
            fondo_t = vidrio(fy + alto / 2, 0.07)
            _redondeado(c, fx, fy, fx + ancho, fy + alto, 10, fill=fondo_t, outline=vidrio(fy, 0.15))
            c.create_oval(fx + 12, fy + 14, fx + 40, fy + 42, fill=_mezclar(fondo_t, color, 0.2),
                          outline=color)
            c.create_text(fx + 26, fy + 28, text=icono, font=("Segoe UI Emoji", 10), fill=color)
            c.create_text(fx + 50, fy + 21, anchor="w", text=rol, font=(tema.FUENTE, 9, "bold"),
                          fill="#FFFFFF")
            c.create_text(fx + 50, fy + 38, anchor="w", text=detalle, font=(tema.FUENTE, 8),
                          fill="#A99D95")

        # --- pie ---
        c.create_text(m, h - 46, anchor="w", text="Construcción de Software • 2026",
                      font=(tema.FUENTE, 9, "bold"), fill="#FFFFFF")
        c.create_text(m, h - 29, anchor="w", text="Proyecto Universitario",
                      font=(tema.FUENTE, 8), fill="#A99D95")
        chip = c.create_text(w - m - 12, h - 38, anchor="e", text="Terminal Online",
                             font=("Consolas", 8), fill="#D3C8C0")
        caja = c.bbox(chip)
        _redondeado(c, caja[0] - 22, caja[1] - 6, caja[2] + 12, caja[3] + 6, 8,
                    fill=vidrio(h - 38, 0.07), outline=vidrio(h - 38, 0.16))
        c.create_oval(caja[0] - 13, h - 42, caja[0] - 7, h - 36, fill=tema.EXITO, outline=tema.EXITO)
        c.tag_raise(chip)

    # ------------------------------------------------------------------ comportamiento
    def _autocompletar(self):
        self.var_login.set(USUARIO_DEMO)
        self.var_password.set(CLAVE_DEMO)

    def _olvido(self):
        messagebox.showinfo("Contraseña olvidada",
                            "Las cuentas las administra el Administrador del sistema.\n"
                            "Pídale que restablezca su contraseña.", parent=self)

    def _cuenta_nueva(self):
        messagebox.showinfo("Cuentas de empleados",
                            "En esta versión no hay registro público: las cuentas y los roles los "
                            "asigna el Administrador (HU-02).\nSolicite su usuario al Administrador.",
                            parent=self)

    def ingresar(self):
        try:
            usuario = self._casos.iniciar_sesion.ejecutar(
                self.var_login.get(), self.var_password.get())
        except Exception as error:
            mostrar_error(error, self)
            self.var_password.set("")          # CP-01: no deja la contraseña escrita
            self.entrada_password.focus()
            return
        self._al_exito(usuario, self.var_modulo.get())
