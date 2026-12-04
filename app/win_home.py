"""Inicio: búsqueda rápida, resumen del catálogo y recomendaciones."""
from __future__ import annotations

import tkinter as tk

from app import data, theme
from app.theme import (BLANCO, CAFE, CREMA, GRIS, NARANJA, VERDE, boton, fuente)
from app.win_form import open_win_form
from app.win_list import open_win_list
from app.win_table import open_win_table


class PanelInicio(tk.Frame):
    """Panel reutilizable: se incrusta en la ventana principal y también
    se puede abrir solo en una ventana (open_win_home)."""

    def __init__(self, parent, raiz):
        super().__init__(parent, bg=CREMA)
        self._raiz = raiz

        tk.Label(self, text="¡Bienvenido a Fonda Foráneo!", font=fuente(24, "bold"),
                 bg=CREMA, fg=CAFE).pack(anchor="w")
        tk.Label(self, text="Compara precios, encuentra promociones y descubre "
                            "negocios locales cerca de ti.",
                 font=fuente(11), bg=CREMA, fg=GRIS).pack(anchor="w", pady=(6, 18))

        # --- búsqueda rápida
        busq = theme.tarjeta(self)
        busq.pack(fill="x")
        dentro = tk.Frame(busq, bg=BLANCO)
        dentro.pack(fill="x", padx=24, pady=20)
        tk.Label(dentro, text="¿Qué se te antoja hoy?", font=fuente(17, "bold"),
                 bg=BLANCO, fg=CAFE).pack(anchor="w")
        fila = tk.Frame(dentro, bg=BLANCO)
        fila.pack(fill="x", pady=(12, 10))
        self.v_busca = tk.StringVar()
        entrada = tk.Entry(fila, textvariable=self.v_busca, font=fuente(12),
                           relief="solid", bd=1, fg=CAFE)
        entrada.pack(side="left", fill="x", expand=True, ipady=9, padx=(0, 10))
        entrada.bind("<Return>", lambda e: self._buscar())
        boton(fila, "Buscar →", self._buscar).pack(side="right")
        chips = tk.Frame(dentro, bg=BLANCO)
        chips.pack(fill="x")
        for texto, filtros in (
                ("💸 Más baratos", {"orden": "precio_asc"}),
                ("🏷 Con promoción", {"solo_promo": True, "orden": "precio_asc"}),
                ("★ Mis favoritos", {"solo_favoritos": True})):
            boton(chips, texto, lambda f=filtros: open_win_table(self._raiz, f),
                  "neutro", tam=9, pady=6).pack(side="left", padx=(0, 8))

        # --- estadísticas
        fila_stats = tk.Frame(self, bg=CREMA)
        fila_stats.pack(fill="x", pady=16)
        self._stats = []
        for i, titulo in enumerate(("Establecimientos", "Precio promedio",
                                    "Con promoción", "Mis favoritos")):
            t = theme.tarjeta(fila_stats)
            t.pack(side="left", fill="x", expand=True, padx=(0, 10 if i < 3 else 0))
            valor = tk.Label(t, font=fuente(20, "bold"), bg=BLANCO,
                             fg=NARANJA if i % 2 == 0 else VERDE)
            valor.pack(anchor="w", padx=16, pady=(12, 0))
            tk.Label(t, text=titulo, font=fuente(9), bg=BLANCO,
                     fg=GRIS).pack(anchor="w", padx=16, pady=(0, 12))
            self._stats.append(valor)

        # --- recomendaciones
        cabecera = tk.Frame(self, bg=CREMA)
        cabecera.pack(fill="x", pady=(0, 8))
        tk.Label(cabecera, text="Recomendados para ti", font=fuente(15, "bold"),
                 bg=CREMA, fg=CAFE).pack(side="left")
        boton(cabecera, "⚙ Mis preferencias", lambda: open_win_form(self._raiz),
              "neutro", tam=9, pady=5).pack(side="right")
        self._tip = tk.Label(self, font=fuente(9), bg=CREMA, fg=GRIS, anchor="w")
        self._tip.pack(fill="x", pady=(0, 6))
        self._lista = tk.Frame(self, bg=CREMA)
        self._lista.pack(fill="both", expand=True)

        theme.suscribir(self, self.refrescar)
        self.refrescar()

    def _buscar(self):
        open_win_table(self._raiz, {"texto": self.v_busca.get().strip()})

    def refrescar(self):
        if not self.winfo_exists():
            return
        lista, avisos = data.cargar_catalogo()
        r = data.resumen(lista)
        self._stats[0].config(text=str(r["total"]))
        self._stats[1].config(text="—" if r["promedio"] is None
                              else f"${r['promedio']:.0f}")
        self._stats[2].config(text=str(r["con_promo"]))
        self._stats[3].config(text=str(r["favoritos"]))

        prefs = data.cargar_preferencias()
        sin_prefs = not (prefs["presupuesto"] or prefs["zona"] or prefs["tipos"]
                         or prefs["dietas"])
        self._tip.config(text="Tip: completa «Mis preferencias» para recomendaciones "
                              "más acertadas." if sin_prefs and lista else "")

        for w in self._lista.winfo_children():
            w.destroy()
        if not lista:
            tk.Label(self._lista, text=(avisos[0] if avisos else "El catálogo está vacío.")
                     + "\nAgrega establecimientos desde el catálogo.",
                     font=fuente(11), bg=CREMA, fg=GRIS, justify="left").pack(anchor="w")
            return
        for rec in data.recomendar(lista, prefs, limite=4):
            self._fila(rec)

    def _fila(self, rec):
        e = rec.est
        fila = theme.tarjeta(self._lista)
        fila.pack(fill="x", pady=(0, 8))
        izq = tk.Frame(fila, bg=BLANCO)
        izq.pack(side="left", fill="x", expand=True, padx=16, pady=10)
        tk.Label(izq, text=e.nombre, font=fuente(12, "bold"), bg=BLANCO,
                 fg=CAFE).pack(anchor="w")
        linea = f"{e.tipo or 'Sin tipo'}  ·  {e.precio_txt}"
        if e.tiene_promo:
            linea += f"  ·  🏷 {e.promocion}"
        tk.Label(izq, text=linea, font=fuente(10), bg=BLANCO,
                 fg=GRIS).pack(anchor="w")
        if rec.razones:
            tk.Label(izq, text="✓ " + "   ✓ ".join(rec.razones), font=fuente(9),
                     bg=BLANCO, fg=VERDE).pack(anchor="w", pady=(3, 0))
        der = tk.Frame(fila, bg=BLANCO)
        der.pack(side="right", padx=12)
        es_fav = data.es_favorito(e.nombre)
        boton(der, "★" if es_fav else "☆",
              lambda n=e.nombre: self._alternar(n), "neutro",
              tam=11, pady=5).pack(side="left", padx=(0, 6))
        boton(der, "Ver →",
              lambda n=e.nombre: open_win_table(self._raiz, {"texto": n}),
              tam=9, pady=7).pack(side="left")

    def _alternar(self, nombre):
        try:
            data.alternar_favorito(nombre)
        except OSError as err:
            theme.error_guardado(self, err)


def open_win_home(parent):
    """Abre el inicio en su propia ventana (el principal ya lo incrusta)."""
    def crear():
        win = tk.Toplevel(parent)
        theme.aplicar_estilos(win)
        theme.configurar_ventana(win, "Fonda Foráneo | Inicio", 980, 760, 800, 600)
        theme.encabezado(win, "🍽  Fonda Foráneo",
                         "Tu guía para comer rico y económico cerca de ti.")
        PanelInicio(win, parent).pack(fill="both", expand=True, padx=32, pady=22)
        return win
    return theme.abrir_unica(parent, "inicio", crear)
