import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from polleria.casos_uso.permisos import Permiso, tiene_permiso
from polleria.dominio.entidades import Estado
from .mensajes import mostrar_error, vaciar

NOMBRE_ESTADO = {Estado.PENDIENTE: "Pendiente", Estado.EN_PREPARACION: "En preparación",
                 Estado.LISTO: "Listo", Estado.CANCELADO: "Cancelado"}
REFRESCO_MS = 5000


class PantallaCocina(ttk.Frame):
    def __init__(self, master, casos, usuario):
        super().__init__(master, padding=10)
        self._casos, self._usuario = casos, usuario
        self._temporizador = None

        columnas = (("pedido", "N.º", 60), ("hora", "Hora", 70), ("modalidad", "Modalidad", 100),
                    ("estado", "Estado", 120), ("productos", "Productos", 520))
        self.tabla = ttk.Treeview(self, columns=[c[0] for c in columnas], show="headings",
                                  height=11, selectmode="browse")
        for clave, titulo, ancho in columnas:
            self.tabla.heading(clave, text=titulo)
            self.tabla.column(clave, width=ancho, anchor="w")
        self.tabla.pack(fill="both", expand=True)

        barra = ttk.Frame(self)
        barra.pack(fill="x", pady=(10, 0))
        if tiene_permiso(usuario, Permiso.CAMBIAR_ESTADO):
            ttk.Button(barra, text="Pasar a En preparación",
                       command=lambda: self.cambiar(Estado.EN_PREPARACION)).pack(side="left", padx=4)
            ttk.Button(barra, text="Marcar Listo",
                       command=lambda: self.cambiar(Estado.LISTO)).pack(side="left", padx=4)
        if tiene_permiso(usuario, Permiso.CANCELAR_PEDIDO):
            ttk.Button(barra, text="Cancelar pedido…", command=self.cancelar).pack(side="left", padx=4)
        ttk.Button(barra, text="Actualizar", command=self.cargar).pack(side="right")

    def al_mostrar(self):
        self.cargar()
        self._programar_refresco()

    def destroy(self):
        if self._temporizador is not None:
            self.after_cancel(self._temporizador)
        super().destroy()

    def _programar_refresco(self):
        if self._temporizador is not None:
            self.after_cancel(self._temporizador)
        self._temporizador = self.after(REFRESCO_MS, self._refrescar_si_visible)

    def _refrescar_si_visible(self):
        if self.winfo_ismapped():          # solo si la pestaña está a la vista
            self.cargar()
        self._programar_refresco()

    def cargar(self):
        seleccionado = self.tabla.selection()
        try:
            pedidos = self._casos.consultas.activos(self._usuario)
        except Exception as error:
            mostrar_error(error, self)
            return
        vaciar(self.tabla)
        for p in pedidos:
            resumen = ", ".join(f"{d.cantidad} × {d.nombre_producto}" for d in p.detalles)
            self.tabla.insert("", "end", iid=str(p.id_pedido), values=(
                p.id_pedido, p.fecha_hora.strftime("%H:%M"), p.modalidad.value,
                NOMBRE_ESTADO[p.estado], resumen))
        if seleccionado and self.tabla.exists(seleccionado[0]):
            self.tabla.selection_set(seleccionado[0])

    def _pedido_elegido(self):
        seleccion = self.tabla.selection()
        if not seleccion:
            messagebox.showinfo("Seleccione un pedido", "Elija un pedido de la tabla.", parent=self)
            return None
        return int(seleccion[0])

    def cambiar(self, nuevo: Estado):
        id_pedido = self._pedido_elegido()
        if id_pedido is None:
            return
        try:
            self._casos.cambiar_estado.ejecutar(self._usuario, id_pedido, nuevo)
        except Exception as error:
            mostrar_error(error, self)
            return
        self.cargar()

    def cancelar(self):
        id_pedido = self._pedido_elegido()
        if id_pedido is None:
            return
        motivo = simpledialog.askstring("Cancelar pedido", "Motivo de la cancelación:", parent=self)
        if motivo is None:                  # el usuario cerró la ventanita
            return
        try:
            self._casos.cambiar_estado.ejecutar(self._usuario, id_pedido, Estado.CANCELADO, motivo)
        except Exception as error:
            mostrar_error(error, self)
            return
        self.cargar()
