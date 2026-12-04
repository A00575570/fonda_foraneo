"""Tema visual y componentes reutilizables de Fonda Foráneo."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk, messagebox

from app import data

CAFE = "#3D2B1F"
NARANJA = "#E76F51"
NARANJA_OSC = "#D65B3F"
NARANJA_CLARO = "#F4A261"
CREMA = "#FFF8F0"
BLANCO = "#FFFFFF"
GRIS = "#756B64"
VERDE = "#2A9D8F"
VERDE_OSC = "#21867A"
BORDE = "#E9DED2"
ARENA = "#E8D8CA"
ZEBRA = "#FFF3E8"
FUENTE = "Segoe UI"


def fuente(tam=11, peso="normal"):
    return (FUENTE, tam, peso)


def estrellas_txt(n):
    n = int(n or 0)
    return "★" * n + "☆" * (5 - n) if n else "—"


# --------------------------------------------------------------- ventanas
_estilos_listos = set()


def aplicar_estilos(widget):
    """Configura los estilos ttk una sola vez por aplicación."""
    raiz = widget.nametowidget(".")
    if id(raiz) in _estilos_listos:
        return
    estilo = ttk.Style(raiz)
    estilo.theme_use("clam")
    estilo.configure("Fonda.Treeview", background=BLANCO, fieldbackground=BLANCO,
                     foreground=CAFE, rowheight=36, font=fuente(10), borderwidth=0)
    estilo.configure("Fonda.Treeview.Heading", background=CAFE, foreground=BLANCO,
                     font=fuente(10, "bold"), padding=10, relief="flat")
    estilo.map("Fonda.Treeview", background=[("selected", NARANJA)],
               foreground=[("selected", BLANCO)])
    estilo.map("Fonda.Treeview.Heading", background=[("active", "#5A4132")])
    _estilos_listos.add(id(raiz))


def configurar_ventana(win, titulo, ancho, alto, min_ancho=0, min_alto=0):
    """Título, color de fondo, tamaño y centrado (sin salirse de la pantalla)."""
    win.title(titulo)
    win.configure(bg=CREMA)
    ancho = min(ancho, win.winfo_screenwidth() - 40)
    alto = min(alto, win.winfo_screenheight() - 80)
    x = max((win.winfo_screenwidth() - ancho) // 2, 0)
    y = max((win.winfo_screenheight() - alto) // 2 - 20, 0)
    win.geometry(f"{ancho}x{alto}+{x}+{y}")
    win.minsize(min(min_ancho, ancho), min(min_alto, alto))


_ventanas = {}


def abrir_unica(parent, clave, crear):
    """Evita ventanas duplicadas: si ya está abierta, la trae al frente."""
    llave = (id(parent.nametowidget(".")), clave)
    win = _ventanas.get(llave)
    if win is not None:
        try:
            if win.winfo_exists():
                win.deiconify()
                win.lift()
                win.focus_force()
                return win
        except tk.TclError:
            pass
    win = crear()
    _ventanas[llave] = win
    return win


def suscribir(widget, callback):
    """Llama a callback cuando cambian los datos y deja de hacerlo al cerrar."""
    def seguro():
        try:
            if widget.winfo_exists():
                callback()
        except tk.TclError:
            pass
    quitar = data.al_cambiar(seguro)
    widget.bind("<Destroy>", lambda e: quitar() if e.widget is widget else None,
                add="+")


def error_guardado(parent, err):
    messagebox.showerror("No se pudo guardar",
                         f"Revisa que la carpeta data/ permita escribir.\n\n{err}",
                         parent=parent)


# ------------------------------------------------------------ componentes
_BOTONES = {
    "primario": (NARANJA, NARANJA_OSC, BLANCO),
    "exito": (VERDE, VERDE_OSC, BLANCO),
    "neutro": (ARENA, "#DCC8B6", CAFE),
    "oscuro": (CAFE, "#5A4132", BLANCO),
}


def boton(parent, texto, comando, tipo="primario", tam=10, **extra):
    bg, hover, fg = _BOTONES[tipo]
    opciones = dict(text=texto, command=comando, font=fuente(tam, "bold"),
                    bg=bg, fg=fg, activebackground=hover, activeforeground=fg,
                    relief="flat", bd=0, padx=16, pady=9, cursor="hand2")
    opciones.update(extra)
    b = tk.Button(parent, **opciones)
    b.bind("<Enter>", lambda e: b.config(bg=hover)
           if str(b["state"]) == "normal" else None)
    b.bind("<Leave>", lambda e: b.config(bg=bg))
    return b


def tarjeta(parent):
    return tk.Frame(parent, bg=BLANCO, highlightbackground=BORDE,
                    highlightthickness=1)


def encabezado(win, titulo, subtitulo):
    barra = tk.Frame(win, bg=CAFE, height=100)
    barra.pack(fill="x")
    barra.pack_propagate(False)
    tk.Label(barra, text=titulo, font=fuente(22, "bold"), bg=CAFE,
             fg=BLANCO).pack(anchor="w", padx=30, pady=(18, 4))
    tk.Label(barra, text=subtitulo, font=fuente(11), bg=CAFE,
             fg="#E9D8CA").pack(anchor="w", padx=32)
    return barra


def tabla(parent, columnas, anchos, alto=None):
    """Treeview con barra de desplazamiento y filas alternadas."""
    marco = tk.Frame(parent, bg=BLANCO, highlightbackground=BORDE,
                     highlightthickness=1)
    arbol = ttk.Treeview(marco, columns=columnas, show="headings",
                         style="Fonda.Treeview", selectmode="browse",
                         **({"height": alto} if alto else {}))
    barra = ttk.Scrollbar(marco, orient="vertical", command=arbol.yview)
    arbol.configure(yscrollcommand=barra.set)
    barra.pack(side="right", fill="y")
    arbol.pack(side="left", fill="both", expand=True)
    for col, ancho in zip(columnas, anchos):
        arbol.column(col, width=ancho, minwidth=50, anchor="w")
    arbol.tag_configure("par", background=ZEBRA)
    arbol.tag_configure("impar", background=BLANCO)
    return marco, arbol


class Estrellas(tk.Frame):
    """Cinco estrellas clicables. Al hacer clic en la misma, se quita."""

    def __init__(self, parent, comando=None, bg=BLANCO, tam=20):
        super().__init__(parent, bg=bg)
        self._valor = 0
        self._comando = comando
        self.activo = True
        self._labels = []
        for i in range(1, 6):
            lb = tk.Label(self, text="☆", font=("Segoe UI Symbol", tam),
                          bg=bg, fg=NARANJA, cursor="hand2")
            lb.pack(side="left")
            lb.bind("<Button-1>", lambda e, n=i: self._clic(n))
            self._labels.append(lb)

    @property
    def valor(self):
        return self._valor

    @valor.setter
    def valor(self, n):
        self._valor = int(n or 0)
        for i, lb in enumerate(self._labels, start=1):
            lb.config(text="★" if i <= self._valor else "☆")

    def _clic(self, n):
        if not self.activo:
            return
        self.valor = 0 if n == self._valor else n
        if self._comando:
            self._comando(self._valor)


class PanelEstablecimiento(tk.Frame):
    """Ficha lateral: datos, calificación, nota y favorito de un negocio."""
    ANCHO = 320

    def __init__(self, parent):
        super().__init__(parent, bg=BLANCO, highlightbackground=BORDE,
                         highlightthickness=1, width=self.ANCHO)
        self.pack_propagate(False)
        self._nombre = None
        cuerpo = tk.Frame(self, bg=BLANCO)
        cuerpo.pack(fill="both", expand=True, padx=20, pady=18)
        ancho_txt = self.ANCHO - 60

        self._titulo = tk.Label(cuerpo, font=fuente(15, "bold"), bg=BLANCO,
                                fg=CAFE, wraplength=ancho_txt, justify="left",
                                anchor="w")
        self._titulo.pack(fill="x")
        self._detalle = tk.Label(cuerpo, font=fuente(10), bg=BLANCO, fg=GRIS,
                                 wraplength=ancho_txt, justify="left", anchor="w")
        self._detalle.pack(fill="x", pady=(8, 14))

        tk.Label(cuerpo, text="Tu calificación", font=fuente(10, "bold"),
                 bg=BLANCO, fg=CAFE).pack(anchor="w")
        self._estrellas = Estrellas(cuerpo, comando=self._al_calificar)
        self._estrellas.pack(anchor="w", pady=(2, 10))

        tk.Label(cuerpo, text="Nota personal", font=fuente(10, "bold"),
                 bg=BLANCO, fg=CAFE).pack(anchor="w")
        self._nota = tk.StringVar()
        self._entrada = tk.Entry(cuerpo, textvariable=self._nota, font=fuente(10),
                                 relief="solid", bd=1, fg=CAFE)
        self._entrada.pack(fill="x", ipady=6, pady=(2, 8))
        self._entrada.bind("<Return>", lambda e: self._guardar_nota())
        self._btn_nota = boton(cuerpo, "Guardar nota", self._guardar_nota, "neutro")
        self._btn_nota.pack(fill="x")

        self._btn_fav = boton(cuerpo, "", self._alternar_fav, "primario")
        self._btn_fav.pack(fill="x", pady=(14, 0))
        self._estado = tk.Label(cuerpo, text="", font=fuente(9), bg=BLANCO, fg=VERDE)
        self._estado.pack(anchor="w", pady=(8, 0))
        self.mostrar(None)

    def mostrar(self, nombre, est=None):
        self._nombre = nombre
        if nombre is None:
            self._titulo.config(text="Selecciona un establecimiento")
            self._detalle.config(text="Aquí verás sus datos, podrás calificarlo "
                                      "y guardarlo en tus favoritos.")
            self._estrellas.valor = 0
            self._nota.set("")
            self._activar(False)
            self._btn_fav.config(text="☆  Guardar en favoritos")
            return
        self._activar(True)
        self._titulo.config(text=nombre)
        if est is None:
            self._detalle.config(text="Este lugar no está en el catálogo, "
                                      "solo en tus favoritos.")
        else:
            filas = [f"Tipo: {est.tipo or '—'}", f"Precio promedio: {est.precio_txt}",
                     f"Ubicación: {est.ubicacion or '—'}"]
            if est.zona:
                filas.append(f"Zona: {est.zona}")
            if est.horario:
                filas.append(f"Horario: {est.horario}")
            filas.append(f"Promoción: {est.promo_txt}")
            if est.etiquetas:
                filas.append("Etiquetas: " + ", ".join(est.etiquetas))
            self._detalle.config(text="\n".join(filas))
        estrellas, nota = data.obtener_calificacion(nombre)
        self._estrellas.valor = estrellas
        self._nota.set(nota)
        self._actualizar_fav()

    def _activar(self, activo):
        estado = "normal" if activo else "disabled"
        self._estrellas.activo = activo
        self._entrada.config(state=estado)
        self._btn_nota.config(state=estado)
        self._btn_fav.config(state=estado)

    def _actualizar_fav(self):
        if data.es_favorito(self._nombre):
            self._btn_fav.config(text="★  Quitar de favoritos")
        else:
            self._btn_fav.config(text="☆  Guardar en favoritos")

    def _alternar_fav(self):
        if self._nombre is None:
            return
        try:
            data.alternar_favorito(self._nombre)
        except OSError as err:
            error_guardado(self, err)
            return
        self._actualizar_fav()

    def _al_calificar(self, estrellas):
        self._guardar(estrellas)

    def _guardar_nota(self):
        self._guardar(self._estrellas.valor)

    def _guardar(self, estrellas):
        if self._nombre is None:
            return
        try:
            data.guardar_calificacion(self._nombre, estrellas, self._nota.get())
        except OSError as err:
            error_guardado(self, err)
            return
        self._estado.config(text="✓ Guardado")
        self.after(2000, self._limpiar_estado)

    def _limpiar_estado(self):
        try:
            self._estado.config(text="")
        except tk.TclError:
            pass
