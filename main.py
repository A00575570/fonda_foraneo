"""Fonda Foráneo | Proyecto Integrador MVP.

"""
import tkinter as tk
from datetime import datetime

from app import theme
from app.theme import BLANCO, CAFE, CREMA, GRIS, NARANJA, NARANJA_CLARO, fuente
# from app.win_canvas import open_win_canvas
from app.win_form import open_win_form
from app.win_home import PanelInicio
from app.win_list import open_win_list
from app.win_table import open_win_table


def main():
    root = tk.Tk()
    theme.aplicar_estilos(root)
    theme.configurar_ventana(root, "Fonda Foráneo | Proyecto Integrador",
                             1100, 760, 900, 640)

    contenedor = tk.Frame(root, bg=CREMA)
    contenedor.pack(fill="both", expand=True)

    # ---- panel lateral
    lateral = tk.Frame(contenedor, bg=CAFE, width=250)
    lateral.pack(side="left", fill="y")
    lateral.pack_propagate(False)
    tk.Label(lateral, text="🍽", font=("Segoe UI Emoji", 42), bg=CAFE,
             fg=BLANCO).pack(pady=(35, 5))
    tk.Label(lateral, text="FONDA", font=fuente(23, "bold"), bg=CAFE,
             fg=BLANCO).pack()
    tk.Label(lateral, text="FORÁNEO", font=fuente(13, "bold"), bg=CAFE,
             fg=NARANJA_CLARO).pack(pady=(0, 25))
    tk.Frame(lateral, bg="#6B5142", height=1).pack(fill="x", padx=25, pady=10)

    def item_menu(texto, comando):
        b = tk.Button(lateral, text=texto, command=comando, font=fuente(11),
                      bg=CAFE, fg=BLANCO, activebackground=NARANJA,
                      activeforeground=BLANCO, relief="flat", bd=0, anchor="w",
                      padx=25, pady=13, cursor="hand2")
        b.pack(fill="x", padx=10, pady=3)
        b.bind("<Enter>", lambda e: b.config(bg=NARANJA))
        b.bind("<Leave>", lambda e: b.config(bg=CAFE))

    # ---- contenido
    contenido = tk.Frame(contenedor, bg=CREMA)
    contenido.pack(side="right", fill="both", expand=True)

    barra = tk.Frame(contenido, bg=BLANCO, height=70)
    barra.pack(fill="x")
    barra.pack_propagate(False)
    tk.Label(barra, text="Fonda Foráneo", font=fuente(17, "bold"), bg=BLANCO,
             fg=CAFE).pack(side="left", padx=30)
    tk.Label(barra, text=datetime.now().strftime("%d/%m/%Y"), font=fuente(10),
             bg=BLANCO, fg=GRIS).pack(side="right", padx=30)

    pie = tk.Frame(contenido, bg=BLANCO, height=32)
    pie.pack(side="bottom", fill="x")
    tk.Label(pie, text="Fonda Foráneo  |  Proyecto Integrador MVP", font=fuente(9),
             bg=BLANCO, fg=GRIS).pack(pady=7)

    panel = PanelInicio(contenido, root)
    panel.pack(fill="both", expand=True, padx=35, pady=25)

    item_menu("⌂   Inicio", panel.refrescar)
    item_menu("⚙   Mis preferencias", lambda: open_win_form(root))
    item_menu("★   Favoritos", lambda: open_win_list(root))
    item_menu("☰   Catálogo", lambda: open_win_table(root))
  #  item_menu("⌖   Mapa", lambda: open_win_canvas(root))

    tk.Frame(lateral, bg=CAFE).pack(fill="both", expand=True)
    tk.Button(lateral, text="⏻   Salir", command=root.destroy, bg="#6B5142",
              fg=BLANCO, activebackground=NARANJA, activeforeground=BLANCO,
              relief="flat", font=fuente(11, "bold"), pady=12,
              cursor="hand2").pack(fill="x", padx=15, pady=25)

    root.mainloop()


if __name__ == "__main__":
    main()

# Se utilizó IA (Claude) como apoyo para comprender la estructura del código,
# recibir retroalimentación y proponer mejoras. El código fue revisado y
# adaptado para el proyecto.
