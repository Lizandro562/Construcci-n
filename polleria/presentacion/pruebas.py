from tkinter import ttk

from .mensajes import mostrar_error, vaciar


class PantallaPruebas(ttk.Frame):
    """Ejecuta las pruebas automáticas y las muestra como las Tablas 17 (PU) y 18 (PS) del informe."""

    def __init__(self, master, casos, usuario):
        super().__init__(master, padding=10)
        self._casos, self._usuario = casos, usuario

        barra = ttk.Frame(self)
        barra.pack(fill="x")
        ttk.Button(barra, text="Ejecutar pruebas", command=self.ejecutar).pack(side="left")
        self.lbl_resumen = ttk.Label(barra, text="Pulse «Ejecutar pruebas».",
                                     font=("Segoe UI", 11, "bold"))
        self.lbl_resumen.pack(side="left", padx=14)

        columnas = (("tipo", "Tipo", 45), ("codigo", "Código", 60), ("ref", "Referencia", 80),
                    ("caso", "Caso", 150), ("entrada", "Entrada", 230),
                    ("esperado", "Resultado esperado", 250), ("obtenido", "Resultado obtenido", 250),
                    ("estado", "Estado", 95), ("tiempo", "Tiempo", 80))
        marco = ttk.Frame(self)
        marco.pack(fill="both", expand=True, pady=(10, 0))
        self.tabla = ttk.Treeview(marco, columns=[c[0] for c in columnas], show="headings",
                                  height=13, selectmode="browse")
        for clave, titulo, ancho in columnas:
            self.tabla.heading(clave, text=titulo)
            self.tabla.column(clave, width=ancho, minwidth=40, anchor="w", stretch=clave != "tipo")
        self.tabla.tag_configure("ok", foreground="#1a7f37")
        self.tabla.tag_configure("falla", foreground="#c62828")
        self.tabla.tag_configure("omitida", foreground="#8a6d00")
        barra_h = ttk.Scrollbar(marco, orient="horizontal", command=self.tabla.xview)
        self.tabla.configure(xscrollcommand=barra_h.set)
        self.tabla.pack(fill="both", expand=True)
        barra_h.pack(fill="x")

        self.lbl_detalle = ttk.Label(self, text="", wraplength=1000, justify="left")
        self.lbl_detalle.pack(fill="x", pady=(8, 0))
        self.tabla.bind("<<TreeviewSelect>>", self._mostrar_detalle)
        self._resultados = {}

    def ejecutar(self):
        self.lbl_resumen.config(text="Ejecutando pruebas…", foreground="")
        self.update_idletasks()
        try:
            resultados = self._casos.pruebas.ejecutar(self._usuario)
        except Exception as error:
            mostrar_error(error, self)
            return
        vaciar(self.tabla)
        self._resultados.clear()
        conteo = {"Aprobada": 0, "Falló": 0, "Omitida": 0}
        etiquetas = {"Aprobada": "ok", "Falló": "falla", "Omitida": "omitida"}
        simbolos = {"Aprobada": "✔ Aprobada", "Falló": "✘ Falló", "Omitida": "– Omitida"}
        for r in resultados:
            conteo[r.estado] += 1
            fila = self.tabla.insert("", "end", tags=(etiquetas[r.estado],), values=(
                r.tipo, r.codigo, r.referencia, r.caso, r.entrada, r.esperado, r.obtenido,
                simbolos[r.estado], f"{r.segundos:.3f} s"))
            self._resultados[fila] = r
        total = len(resultados)
        duracion = sum(r.segundos for r in resultados)
        texto = f"{conteo['Aprobada']} de {total} pruebas aprobadas · {duracion:.2f} s en total"
        if conteo["Falló"]:
            texto += f" · {conteo['Falló']} fallaron"
        if conteo["Omitida"]:
            texto += f" · {conteo['Omitida']} omitidas (revise la conexión a polleria_prueba)"
        color = "#c62828" if conteo["Falló"] else ("#8a6d00" if conteo["Omitida"] else "#1a7f37")
        self.lbl_resumen.config(text=texto, foreground=color)

    def _mostrar_detalle(self, _evento=None):
        seleccion = self.tabla.selection()
        r = self._resultados.get(seleccion[0]) if seleccion else None
        if r:
            self.lbl_detalle.config(text=f"{r.codigo} ({r.referencia}) · Entrada: {r.entrada}\n"
                                         f"Esperado: {r.esperado}\nObtenido: {r.obtenido} "
                                         f"\nTiempo de ejecución de la prueba: {r.segundos:.3f} s")
