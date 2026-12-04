"""Preferencias del usuario y búsqueda personalizada con resultados en pantalla."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk, messagebox

from app import data, theme
from app.theme import BLANCO, CAFE, CREMA, GRIS, NARANJA, boton, fuente


class VentanaPreferencias(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self._raiz = parent
        theme.aplicar_estilos(self)
        theme.configurar_ventana(self, "Fonda Foráneo | Mis preferencias",
                                 1180, 760, 980, 640)
        self._lista, _ = data.cargar_catalogo()
        prefs = data.cargar_preferencias()

        theme.encabezado(self, "⚙  Configuración de preferencias",
                         "Dinos qué buscas y te mostramos lo que más te conviene.")

        principal = tk.Frame(self, bg=CREMA)
        principal.pack(fill="both", expand=True, padx=28, pady=20)
        izquierda = tk.Frame(principal, bg=CREMA, width=440)
        izquierda.pack(side="left", fill="y")
        izquierda.pack_propagate(False)
        derecha = tk.Frame(principal, bg=CREMA)
        derecha.pack(side="left", fill="both", expand=True, padx=(24, 0))

        # ---- 1. presupuesto y zona
        c1 = self._tarjeta(izquierda, "01  Presupuesto y ubicación")
        self.presupuesto = tk.StringVar(
            value="" if prefs["presupuesto"] is None else f"{prefs['presupuesto']:g}")
        self.zona = tk.StringVar(value=prefs["zona"])
        c1.columnconfigure(1, weight=1)
        tk.Label(c1, text="Presupuesto máximo ($)", font=fuente(10), bg=BLANCO,
                 fg=CAFE).grid(row=0, column=0, sticky="w", pady=6)
        tk.Entry(c1, textvariable=self.presupuesto, font=fuente(11), relief="solid",
                 bd=1, fg=CAFE).grid(row=0, column=1, sticky="ew", padx=(14, 0),
                                     pady=6, ipady=4)
        tk.Label(c1, text="Zona, colonia o calle", font=fuente(10), bg=BLANCO,
                 fg=CAFE).grid(row=1, column=0, sticky="w", pady=6)
        ttk.Combobox(c1, textvariable=self.zona, font=fuente(10),
                     values=data.zonas_disponibles(self._lista)
                     ).grid(row=1, column=1, sticky="ew", padx=(14, 0), pady=6, ipady=3)
        tk.Label(c1, text="Busca el texto en la dirección y la zona del negocio.",
                 font=fuente(9), bg=BLANCO, fg=GRIS).grid(
            row=2, column=0, columnspan=2, sticky="w")

        # ---- 2. tipos de comida (salen del catálogo real)
        c2 = self._tarjeta(izquierda, "02  Tipo de comida")
        elegidos = {data.normalizar(t) for t in prefs["tipos"]}
        tipos = data.tipos_disponibles(self._lista)
        self.tipos_vars = {t: tk.BooleanVar(value=data.normalizar(t) in elegidos)
                           for t in tipos}
        if not tipos:
            tk.Label(c2, text="El catálogo aún no tiene tipos de comida.",
                     font=fuente(10), bg=BLANCO, fg=GRIS).pack(anchor="w")
        grid = tk.Frame(c2, bg=BLANCO)
        grid.pack(fill="x")
        for i, (nombre, var) in enumerate(self.tipos_vars.items()):
            self._check(grid, nombre, var).grid(row=i // 2, column=i % 2,
                                                sticky="w", padx=(0, 20), pady=3)

        # ---- 3. dieta
        c3 = self._tarjeta(izquierda, "03  Preferencias alimenticias")
        elegidas = {data.normalizar(d) for d in prefs["dietas"]}
        self.dietas_vars = {d: tk.BooleanVar(value=data.normalizar(d) in elegidas)
                            for d in data.ETIQUETAS_DIETA}
        fila = tk.Frame(c3, bg=BLANCO)
        fila.pack(fill="x")
        for nombre, var in self.dietas_vars.items():
            self._check(fila, nombre, var).pack(side="left", padx=(0, 16))
        if not data.hay_etiquetas(self._lista):
            tk.Label(c3, text="Ningún establecimiento tiene etiquetas todavía. Se "
                              "guardan tus preferencias, pero no se aplican hasta "
                              "llenar la columna Etiquetas del catálogo.",
                     font=fuente(9), bg=BLANCO, fg=GRIS, wraplength=380,
                     justify="left").pack(anchor="w", pady=(8, 0))

        botones = tk.Frame(izquierda, bg=CREMA)
        botones.pack(fill="x", pady=(6, 0))
        boton(botones, "Guardar", self._guardar, "exito").pack(side="left")
        boton(botones, "Buscar comida", self._buscar).pack(side="left", padx=8)
        boton(botones, "Limpiar", self._limpiar, "neutro").pack(side="left")

        # ---- resultados
        tk.Label(derecha, text="Resultados para ti", font=fuente(16, "bold"),
                 bg=CREMA, fg=CAFE).pack(anchor="w", pady=(0, 10))
        marco, self.tabla = theme.tabla(
            derecha, ("nombre", "tipo", "precio", "promocion", "por_que"),
            (190, 110, 70, 120, 220))
        marco.pack(fill="both", expand=True)
        for col, titulo in zip(("nombre", "tipo", "precio", "promocion", "por_que"),
                               ("Nombre", "Tipo", "Precio", "Promoción", "Por qué")):
            self.tabla.heading(col, text=titulo)
        self.tabla.column("precio", anchor="center")
        self.tabla.bind("<Double-1>", self._abrir_en_catalogo)
        self.estado = tk.Label(derecha, text="Pulsa «Buscar comida» para ver "
                                             "resultados. Doble clic abre el negocio "
                                             "en el catálogo.",
                               font=fuente(10), bg=CREMA, fg=GRIS, justify="left",
                               wraplength=620)
        self.estado.pack(anchor="w", pady=(10, 0))
        boton(derecha, "Cerrar", self.destroy, "oscuro").pack(anchor="e", pady=(10, 0))

    # ---------------------------------------------------------- utilidades
    def _tarjeta(self, parent, titulo):
        t = theme.tarjeta(parent)
        t.pack(fill="x", pady=(0, 14))
        tk.Label(t, text=titulo, font=fuente(13, "bold"), bg=BLANCO,
                 fg=CAFE).pack(anchor="w", padx=20, pady=(14, 8))
        interior = tk.Frame(t, bg=BLANCO)
        interior.pack(fill="x", padx=20, pady=(0, 14))
        return interior

    @staticmethod
    def _check(parent, texto, var):
        return tk.Checkbutton(parent, text=texto, variable=var, font=fuente(10),
                              bg=BLANCO, fg=CAFE, activebackground=BLANCO,
                              selectcolor=BLANCO, anchor="w")

    def _leer(self):
        texto = self.presupuesto.get().strip()
        presupuesto = None
        if texto:
            presupuesto = data.parsear_precio(texto)
            if presupuesto is None:
                messagebox.showwarning("Presupuesto inválido",
                                       "Escribe un número mayor que cero, por "
                                       "ejemplo 80.", parent=self)
                return None
        return {"presupuesto": presupuesto, "zona": self.zona.get().strip(),
                "tipos": [t for t, v in self.tipos_vars.items() if v.get()],
                "dietas": [d for d, v in self.dietas_vars.items() if v.get()]}

    # ------------------------------------------------------------ acciones
    def _guardar(self):
        prefs = self._leer()
        if prefs is None:
            return
        try:
            data.guardar_preferencias(prefs)
        except OSError as err:
            theme.error_guardado(self, err)
            return
        self.estado.config(text="✓ Preferencias guardadas. Tus recomendaciones del "
                                "inicio ya se actualizaron.")

    def _buscar(self):
        prefs = self._leer()
        if prefs is None:
            return
        lista, _ = data.cargar_catalogo()
        usar_dietas = data.hay_etiquetas(lista)
        encontrados = data.filtrar(
            lista, tipos=prefs["tipos"], precio_max=prefs["presupuesto"],
            zona=prefs["zona"], dietas=prefs["dietas"] if usar_dietas else [])
        ranking = data.recomendar(encontrados, prefs)

        self.tabla.delete(*self.tabla.get_children())
        for i, r in enumerate(ranking):
            e = r.est
            self.tabla.insert("", "end", iid=e.clave,
                              values=(e.nombre, e.tipo or "—", e.precio_txt,
                                      e.promo_txt, " · ".join(r.razones) or "—"),
                              tags=("par" if i % 2 == 0 else "impar",))

        if ranking:
            nota = ""
            if prefs["dietas"] and not usar_dietas:
                nota = ("  Nota: el catálogo aún no tiene etiquetas de dieta, por eso "
                        "no se aplicó ese filtro.")
            self.estado.config(text=f"{len(ranking)} establecimiento(s) encontrados, "
                                    f"ordenados por conveniencia.{nota}")
        elif not lista:
            self.estado.config(text="El catálogo está vacío.")
        else:
            baratos = [e.precio for e in lista if e.precio is not None]
            ayuda = (f" El más barato del catálogo cuesta ${min(baratos):g}."
                     if baratos else "")
            self.estado.config(text="Ningún establecimiento cumple todos esos "
                                    f"filtros.{ayuda} Prueba con menos condiciones.")

    def _limpiar(self):
        self.presupuesto.set("")
        self.zona.set("")
        for var in (*self.tipos_vars.values(), *self.dietas_vars.values()):
            var.set(False)
        self.tabla.delete(*self.tabla.get_children())
        self.estado.config(text="Filtros limpios. Pulsa «Guardar» para conservarlos.")

    def _abrir_en_catalogo(self, _evento=None):
        seleccion = self.tabla.selection()
        if seleccion:
            from app.win_table import open_win_table  # evita importación circular
            e = next((x for x in data.cargar_catalogo()[0] if x.clave == seleccion[0]),
                     None)
            if e:
                open_win_table(self._raiz, {"texto": e.nombre})


def open_win_form(parent):
    return theme.abrir_unica(parent, "preferencias",
                             lambda: VentanaPreferencias(parent))
