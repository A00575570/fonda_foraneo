"""Favoritos: lugares guardados, con su calificación y nota personal."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk, messagebox

from app import data, theme
from app.theme import CAFE, CREMA, GRIS, boton, fuente

COLUMNAS = ("nombre", "tipo", "precio", "calificacion")
TITULOS = ("Nombre", "Tipo", "Precio", "Tu calificación")
ANCHOS = (240, 140, 80, 120)


class VentanaFavoritos(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        theme.aplicar_estilos(self)
        theme.configurar_ventana(self, "Fonda Foráneo | Mis favoritos",
                                 1100, 700, 900, 560)
        self._nombres = {}   # clave -> nombre guardado
        self._por_clave = {}

        theme.encabezado(self, "★  Mis establecimientos favoritos",
                         "Tus lugares preferidos, con tu calificación y tus notas.")

        acciones = tk.Frame(self, bg=CREMA)
        acciones.pack(side="bottom", fill="x", padx=28, pady=(0, 18))
        boton(acciones, "Quitar seleccionado", self._quitar).pack(side="left")
        boton(acciones, "Vaciar lista", self._vaciar, "neutro").pack(side="left",
                                                                      padx=10)
        boton(acciones, "Cerrar", self.destroy, "oscuro").pack(side="right")

        principal = tk.Frame(self, bg=CREMA)
        principal.pack(fill="both", expand=True, padx=28, pady=(20, 10))
        self.panel = theme.PanelEstablecimiento(principal)
        self.panel.pack(side="right", fill="y", padx=(20, 0))
        izquierda = tk.Frame(principal, bg=CREMA)
        izquierda.pack(side="left", fill="both", expand=True)

        tk.Label(izquierda, text="Agregar a favoritos", font=fuente(13, "bold"),
                 bg=CREMA, fg=CAFE).pack(anchor="w", pady=(0, 8))
        fila = tk.Frame(izquierda, bg=CREMA)
        fila.pack(fill="x", pady=(0, 14))
        self.v_nuevo = tk.StringVar()
        self.combo = ttk.Combobox(fila, textvariable=self.v_nuevo, font=fuente(11))
        self.combo.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 10))
        self.combo.bind("<Return>", lambda e: self._agregar())
        boton(fila, "+ Agregar", self._agregar).pack(side="right")
        tk.Label(izquierda, text="Elige uno del catálogo o escribe un nombre.",
                 font=fuente(9), bg=CREMA, fg=GRIS).pack(anchor="w", pady=(0, 10))

        self.v_buscar = tk.StringVar()
        tk.Entry(izquierda, textvariable=self.v_buscar, font=fuente(11),
                 relief="solid", bd=1, fg=CAFE).pack(fill="x", ipady=7, pady=(0, 10))
        self.v_buscar.trace_add("write", lambda *a: self.actualizar())

        marco, self.tabla = theme.tabla(izquierda, COLUMNAS, ANCHOS)
        marco.pack(fill="both", expand=True)
        for col, titulo in zip(COLUMNAS, TITULOS):
            self.tabla.heading(col, text=titulo)
        self.tabla.column("precio", anchor="center")
        self.tabla.column("calificacion", anchor="center")
        self.tabla.bind("<<TreeviewSelect>>", self._al_seleccionar)

        self.contador = tk.Label(izquierda, font=fuente(10, "bold"), bg=CREMA,
                                 fg=GRIS)
        self.contador.pack(anchor="w", pady=(10, 0))

        theme.suscribir(self, self.actualizar)
        self.actualizar()

    def actualizar(self):
        if not self.winfo_exists():
            return
        lista, _ = data.cargar_catalogo()
        self._por_clave = {e.clave: e for e in lista}
        favoritos = data.cargar_favoritos()
        self._nombres = {data.normalizar(n): n for n in favoritos}
        cal = data.calificaciones()

        # el combo ofrece solo lo que aún no es favorito
        self.combo["values"] = [e.nombre for e in lista
                                if e.clave not in self._nombres]

        texto = data.normalizar(self.v_buscar.get())
        previo = self.tabla.selection()
        previo = previo[0] if previo else None
        self.tabla.delete(*self.tabla.get_children())
        mostrados = 0
        for nombre in favoritos:
            clave = data.normalizar(nombre)
            e = self._por_clave.get(clave)
            if texto and texto not in clave and not (
                    e and texto in data.normalizar(e.tipo)):
                continue
            estrellas = cal.get(clave, {}).get("estrellas", 0)
            self.tabla.insert("", "end", iid=clave,
                              values=(nombre, e.tipo if e and e.tipo else "—",
                                      e.precio_txt if e else "—",
                                      theme.estrellas_txt(estrellas)),
                              tags=("par" if mostrados % 2 == 0 else "impar",))
            mostrados += 1
        if previo and self.tabla.exists(previo):
            self.tabla.selection_set(previo)
        else:
            self.panel.mostrar(None)

        if not favoritos:
            self.contador.config(text="Aún no tienes favoritos. Agrégalos desde aquí "
                                      "o con ☆ en el catálogo.")
        else:
            self.contador.config(text=f"Mis favoritos ({len(favoritos)})")

    def _al_seleccionar(self, _evento=None):
        seleccion = self.tabla.selection()
        if not seleccion:
            return
        clave = seleccion[0]
        self.panel.mostrar(self._nombres.get(clave, clave), self._por_clave.get(clave))

    def _agregar(self):
        texto = self.v_nuevo.get().strip()
        if not texto:
            messagebox.showwarning("Aviso", "Escribe o elige el nombre de un "
                                            "establecimiento.", parent=self)
            return
        est = self._por_clave.get(data.normalizar(texto))
        nombre = est.nombre if est else texto
        try:
            nuevo = data.agregar_favorito(nombre)
        except OSError as err:
            theme.error_guardado(self, err)
            return
        if not nuevo:
            messagebox.showinfo("Duplicado", "Ese establecimiento ya está en tus "
                                             "favoritos.", parent=self)
            return
        self.v_nuevo.set("")

    def _quitar(self):
        seleccion = self.tabla.selection()
        if not seleccion:
            messagebox.showinfo("Aviso", "Selecciona un establecimiento para "
                                         "quitarlo.", parent=self)
            return
        try:
            data.quitar_favorito(self._nombres.get(seleccion[0], seleccion[0]))
        except OSError as err:
            theme.error_guardado(self, err)

    def _vaciar(self):
        if not data.cargar_favoritos():
            return
        if messagebox.askyesno("Confirmar", "¿Quitar todos tus favoritos?",
                               parent=self):
            try:
                data.vaciar_favoritos()
            except OSError as err:
                theme.error_guardado(self, err)


def open_win_list(parent):
    return theme.abrir_unica(parent, "favoritos", lambda: VentanaFavoritos(parent))
