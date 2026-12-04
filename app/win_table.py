"""Catálogo de establecimientos: buscar, filtrar, ordenar, calificar y agregar."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk, messagebox

from app import data, theme
from app.theme import (BLANCO, CAFE, CREMA, GRIS, NARANJA, VERDE, boton,
                       fuente)

COLUMNAS = ("fav", "nombre", "tipo", "precio", "ubicacion", "promocion",
            "calificacion")
TITULOS = {"fav": "★", "nombre": "Nombre", "tipo": "Tipo", "precio": "Precio",
           "ubicacion": "Ubicación", "promocion": "Promoción",
           "calificacion": "Tu calificación"}
ANCHOS = (40, 210, 130, 80, 220, 150, 120)
ORDENES = {  # nombre en filtros -> (columna, descendente)
    "nombre": ("nombre", False),
    "precio_asc": ("precio", False),
    "precio_desc": ("precio", True),
    "calificacion": ("calificacion", True),
}


class VentanaCatalogo(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        theme.aplicar_estilos(self)
        theme.configurar_ventana(self, "Fonda Foráneo | Catálogo de establecimientos",
                                 1280, 760, 1000, 600)
        self._suspender = True
        self._por_clave = {}
        self._orden = ["nombre", False]
        self._seleccionar_tras = None

        theme.encabezado(self, "🍽  Catálogo de establecimientos",
                         "Compara precios, encuentra promociones y guarda tus lugares.")

        acciones = tk.Frame(self, bg=CREMA)
        acciones.pack(side="bottom", fill="x", padx=28, pady=(0, 18))
        boton(acciones, "+ Agregar establecimiento", self._agregar,
              "exito").pack(side="left")
        boton(acciones, "↻ Recargar archivo", data.recargar_catalogo,
              "neutro").pack(side="left", padx=10)
        boton(acciones, "Cerrar", self.destroy, "oscuro").pack(side="right")

        principal = tk.Frame(self, bg=CREMA)
        principal.pack(fill="both", expand=True, padx=28, pady=(20, 10))

        derecha = tk.Frame(principal, bg=CREMA)
        derecha.pack(side="right", fill="y", padx=(20, 0))
        self.panel = theme.PanelEstablecimiento(derecha)
        self.panel.pack(fill="y", expand=True)

        izquierda = tk.Frame(principal, bg=CREMA)
        izquierda.pack(side="left", fill="both", expand=True)

        # --- filtros
        self.v_texto = tk.StringVar()
        self.v_tipo = tk.StringVar(value="Todos")
        self.v_precio = tk.StringVar()
        self.v_promo = tk.BooleanVar()
        self.v_fav = tk.BooleanVar()

        fila1 = tk.Frame(izquierda, bg=CREMA)
        fila1.pack(fill="x", pady=(0, 10))
        tk.Label(fila1, text="🔍", font=fuente(13), bg=CREMA).pack(side="left")
        tk.Entry(fila1, textvariable=self.v_texto, font=fuente(11), relief="solid",
                 bd=1, fg=CAFE).pack(side="left", fill="x", expand=True,
                                     ipady=8, padx=(6, 12))
        self.selector = ttk.Combobox(fila1, textvariable=self.v_tipo,
                                     state="readonly", width=22, font=fuente(10))
        self.selector.pack(side="right", ipady=4)

        fila2 = tk.Frame(izquierda, bg=CREMA)
        fila2.pack(fill="x", pady=(0, 12))
        tk.Label(fila2, text="Precio máx. $", font=fuente(10), bg=CREMA,
                 fg=CAFE).pack(side="left")
        tk.Entry(fila2, textvariable=self.v_precio, width=7, font=fuente(10),
                 relief="solid", bd=1).pack(side="left", padx=(6, 18), ipady=4)
        for texto, var in (("Solo promociones", self.v_promo),
                           ("Solo favoritos", self.v_fav)):
            tk.Checkbutton(fila2, text=texto, variable=var, font=fuente(10),
                           bg=CREMA, fg=CAFE, activebackground=CREMA,
                           selectcolor=BLANCO).pack(side="left", padx=(0, 14))
        boton(fila2, "Limpiar filtros", self._limpiar, "neutro", tam=9,
              pady=5).pack(side="right")

        # --- tabla
        marco, self.tabla = theme.tabla(izquierda, COLUMNAS, ANCHOS)
        marco.pack(fill="both", expand=True)
        self.tabla.column("fav", anchor="center")
        self.tabla.column("precio", anchor="center")
        self.tabla.column("calificacion", anchor="center")
        for col in COLUMNAS:
            self.tabla.heading(col, command=lambda c=col: self._cambiar_orden(c))
        self.tabla.bind("<<TreeviewSelect>>", self._al_seleccionar)

        pie = tk.Frame(izquierda, bg=CREMA)
        pie.pack(fill="x", pady=(10, 0))
        self.contador = tk.Label(pie, font=fuente(10), bg=CREMA, fg=GRIS)
        self.contador.pack(side="left")
        self.avisos = tk.Label(pie, font=fuente(9), bg=CREMA, fg=NARANJA)
        self.avisos.pack(side="right")

        for var in (self.v_texto, self.v_tipo, self.v_precio, self.v_promo, self.v_fav):
            var.trace_add("write", lambda *a: self.actualizar())
        theme.suscribir(self, self.actualizar)
        self._suspender = False
        self.actualizar()

    # ------------------------------------------------------------ filtros
    def aplicar_filtros(self, filtros):
        """Usado por el inicio: abre el catálogo ya filtrado."""
        self._suspender = True
        self.v_texto.set(filtros.get("texto", ""))
        self.v_tipo.set(filtros.get("tipo") or "Todos")
        precio = filtros.get("precio_max")
        self.v_precio.set("" if precio is None else f"{precio:g}")
        self.v_promo.set(bool(filtros.get("solo_promo")))
        self.v_fav.set(bool(filtros.get("solo_favoritos")))
        if filtros.get("orden") in ORDENES:
            self._orden = list(ORDENES[filtros["orden"]])
        self._suspender = False
        self.actualizar()

    def _limpiar(self):
        self.aplicar_filtros({})

    def _cambiar_orden(self, columna):
        if self._orden[0] == columna:
            self._orden[1] = not self._orden[1]
        else:
            self._orden = [columna, columna == "calificacion"]
        self.actualizar()

    def _ordenar(self, lista, favs, cal):
        columna, desc = self._orden
        if columna == "precio":
            con = sorted((e for e in lista if e.precio is not None),
                         key=lambda e: e.precio, reverse=desc)
            return con + [e for e in lista if e.precio is None]
        if columna == "calificacion":
            clave = lambda e: cal.get(e.clave, {}).get("estrellas", 0)
        elif columna == "fav":
            clave = lambda e: e.clave in favs
        elif columna == "promocion":
            clave = lambda e: data.normalizar(e.promo_txt)
        else:
            clave = lambda e: data.normalizar(getattr(e, columna))
        return sorted(lista, key=clave, reverse=desc)

    # ------------------------------------------------------------- tabla
    def actualizar(self):
        if self._suspender or not self.winfo_exists():
            return
        lista, avisos = data.cargar_catalogo()
        self._por_clave = {e.clave: e for e in lista}

        tipos = ["Todos"] + data.tipos_disponibles(lista)
        self.selector["values"] = tipos
        if self.v_tipo.get() not in tipos:
            self._suspender = True
            self.v_tipo.set("Todos")
            self._suspender = False

        tipo = self.v_tipo.get()
        filtrados = data.filtrar(
            lista, texto=self.v_texto.get(),
            tipo="" if tipo == "Todos" else tipo,
            precio_max=data.parsear_precio(self.v_precio.get()),
            solo_promo=self.v_promo.get(), solo_favoritos=self.v_fav.get())
        favs, cal = data.claves_favoritas(), data.calificaciones()
        filtrados = self._ordenar(filtrados, favs, cal)

        seleccion = self.tabla.selection()
        previo = self._seleccionar_tras or (seleccion[0] if seleccion else None)
        self._seleccionar_tras = None

        self.tabla.delete(*self.tabla.get_children())
        for i, e in enumerate(filtrados):
            estrellas = cal.get(e.clave, {}).get("estrellas", 0)
            self.tabla.insert("", "end", iid=e.clave,
                              values=("★" if e.clave in favs else "", e.nombre,
                                      e.tipo or "—", e.precio_txt,
                                      e.ubicacion or "—", e.promo_txt,
                                      theme.estrellas_txt(estrellas)),
                              tags=("par" if i % 2 == 0 else "impar",))
        self._pintar_encabezados()

        if previo and self.tabla.exists(previo):
            self.tabla.selection_set(previo)
            self.tabla.see(previo)
        else:
            self.panel.mostrar(None)

        if not lista:
            self.contador.config(text="El catálogo está vacío. Agrega un "
                                      "establecimiento o revisa data/sample.csv.")
        else:
            self.contador.config(
                text=f"Mostrando {len(filtrados)} de {len(lista)} establecimientos")
        self.avisos.config(text=f"⚠ {avisos[0]}" + (f"  (+{len(avisos) - 1} más)"
                                                     if len(avisos) > 1 else "")
                           if avisos else "")

    def _pintar_encabezados(self):
        columna, desc = self._orden
        for col in COLUMNAS:
            flecha = (" ▼" if desc else " ▲") if col == columna else ""
            self.tabla.heading(col, text=TITULOS[col] + flecha)

    def _al_seleccionar(self, _evento=None):
        seleccion = self.tabla.selection()
        if not seleccion:
            return
        clave = seleccion[0]
        est = self._por_clave.get(clave)
        self.panel.mostrar(est.nombre if est else clave, est)

    # ------------------------------------------------------------ agregar
    def _agregar(self):
        DialogoNuevo(self, data.tipos_disponibles(data.cargar_catalogo()[0]),
                     self._tras_agregar)

    def _tras_agregar(self, est):
        self._seleccionar_tras = est.clave
        self.v_texto.set("")  # que el nuevo no quede oculto por un filtro


class DialogoNuevo(tk.Toplevel):
    """Formulario para que un negocio (o el equipo) agregue un establecimiento."""

    def __init__(self, parent, tipos, al_guardar):
        super().__init__(parent)
        self._al_guardar = al_guardar
        theme.configurar_ventana(self, "Agregar establecimiento", 520, 620, 480, 560)
        self.transient(parent)
        try:  # modal: bloquea la ventana de atrás hasta cerrar este formulario
            self.wait_visibility()
            self.grab_set()
        except tk.TclError:
            pass
        tk.Label(self, text="Nuevo establecimiento", font=fuente(18, "bold"),
                 bg=CREMA, fg=CAFE).pack(anchor="w", padx=28, pady=(22, 4))
        tk.Label(self, text="* obligatorio", font=fuente(9), bg=CREMA,
                 fg=GRIS).pack(anchor="w", padx=28)

        form = tk.Frame(self, bg=CREMA)
        form.pack(fill="x", padx=28, pady=14)
        form.columnconfigure(1, weight=1)
        self.v = {k: tk.StringVar() for k in
                  ("nombre", "tipo", "precio", "ubicacion", "zona", "horario",
                   "promocion")}
        campos = [("Nombre *", "nombre"), ("Tipo de comida", "tipo"),
                  ("Precio promedio ($) *", "precio"), ("Dirección", "ubicacion"),
                  ("Zona o colonia", "zona"), ("Horario", "horario"),
                  ("Promoción", "promocion")]
        for fila, (texto, clave) in enumerate(campos):
            tk.Label(form, text=texto, font=fuente(10), bg=CREMA,
                     fg=CAFE).grid(row=fila, column=0, sticky="w", pady=6)
            if clave == "tipo":
                w = ttk.Combobox(form, textvariable=self.v[clave], values=tipos,
                                 font=fuente(10))
            else:
                w = tk.Entry(form, textvariable=self.v[clave], font=fuente(10),
                             relief="solid", bd=1, fg=CAFE)
            w.grid(row=fila, column=1, sticky="ew", padx=(14, 0), pady=6, ipady=3)

        tk.Label(self, text="Opciones alimenticias disponibles", font=fuente(10),
                 bg=CREMA, fg=CAFE).pack(anchor="w", padx=28, pady=(4, 2))
        marco = tk.Frame(self, bg=CREMA)
        marco.pack(anchor="w", padx=28)
        self.etiquetas = {n: tk.BooleanVar() for n in data.ETIQUETAS_DIETA}
        for nombre, var in self.etiquetas.items():
            tk.Checkbutton(marco, text=nombre, variable=var, font=fuente(10),
                           bg=CREMA, fg=CAFE, activebackground=CREMA,
                           selectcolor=BLANCO).pack(side="left", padx=(0, 14))

        botones = tk.Frame(self, bg=CREMA)
        botones.pack(side="bottom", fill="x", padx=28, pady=20)
        boton(botones, "Guardar", self._guardar, "exito").pack(side="left")
        boton(botones, "Cancelar", self.destroy, "neutro").pack(side="right")
        self.bind("<Escape>", lambda e: self.destroy())

    def _guardar(self):
        precio = data.parsear_precio(self.v["precio"].get())
        est = data.Establecimiento(
            nombre=self.v["nombre"].get(), tipo=self.v["tipo"].get().strip(),
            precio=precio, ubicacion=self.v["ubicacion"].get().strip(),
            promocion=self.v["promocion"].get().strip(),
            zona=self.v["zona"].get().strip(), horario=self.v["horario"].get().strip(),
            etiquetas=[n for n, var in self.etiquetas.items() if var.get()])
        try:
            data.agregar_establecimiento(est)
        except ValueError as err:
            messagebox.showwarning("Revisa los datos", str(err), parent=self)
            return
        except OSError as err:
            theme.error_guardado(self, err)
            return
        self._al_guardar(est)
        self.destroy()


def open_win_table(parent, filtros=None):
    """Abre el catálogo (una sola ventana). `filtros` es opcional."""
    win = theme.abrir_unica(parent, "catalogo", lambda: VentanaCatalogo(parent))
    if filtros:
        win.aplicar_filtros(filtros)
    return win
