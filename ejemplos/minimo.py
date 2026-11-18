import tkinter as tk
from tkinter import ttk, messagebox

raiz = tk.Tk()
raiz.title("Ejemplo mínimo")
raiz.geometry("460x360")

marco = ttk.Frame(raiz, padding=12)          # Frame: caja contenedora
marco.pack(fill="both", expand=True)         # pack: ocupa todo el espacio

# --- grid para el formulario ---
ttk.Label(marco, text="Producto:").grid(row=0, column=0, sticky="e", padx=4, pady=4)
var_producto = tk.StringVar()                # variable de control del Entry
ttk.Entry(marco, textvariable=var_producto, width=24).grid(row=0, column=1, pady=4)

ttk.Label(marco, text="Categoría:").grid(row=1, column=0, sticky="e", padx=4, pady=4)
combo = ttk.Combobox(marco, values=["POLLO", "ACOMPANAMIENTO", "BEBIDA"], state="readonly", width=22)
combo.grid(row=1, column=1, pady=4)
combo.current(0)

# --- Treeview (tabla) ---
tabla = ttk.Treeview(marco, columns=("producto", "categoria"), show="headings", height=6)
tabla.heading("producto", text="Producto")
tabla.heading("categoria", text="Categoría")
tabla.column("producto", width=200)
tabla.column("categoria", width=140)
tabla.grid(row=3, column=0, columnspan=2, pady=10, sticky="nsew")

# --- eventos ---
def agregar():
    if not var_producto.get().strip():
        messagebox.showwarning("Falta dato", "Escriba el nombre del producto.")
        return
    tabla.insert("", "end", values=(var_producto.get().strip(), combo.get()))
    var_producto.set("")                     # limpia el Entry

def al_seleccionar(_evento):
    fila = tabla.selection()
    if fila:
        print("Seleccionó:", tabla.item(fila[0], "values"))

ttk.Button(marco, text="Agregar", command=agregar).grid(row=2, column=0, columnspan=2, pady=6)
tabla.bind("<<TreeviewSelect>>", al_seleccionar)   # evento: cambió la selección

marco.rowconfigure(3, weight=1)              # la tabla crece al agrandar la ventana
raiz.mainloop()
