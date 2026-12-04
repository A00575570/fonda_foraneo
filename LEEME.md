# Fonda Foráneo (MVP mejorado)

Ejecutar:  `python main.py`   ·   Pruebas:  `python -m unittest discover`

Estructura
- main.py            ventana principal (menú lateral + inicio incrustado)
- app/data.py        catálogo CSV, preferencias, favoritos, calificaciones, filtros y recomendación
- app/theme.py       colores, estilos y componentes compartidos (botones, estrellas, ficha)
- app/win_home.py    inicio: búsqueda rápida, estadísticas, recomendados
- app/win_form.py    preferencias + resultados en pantalla
- app/win_list.py    favoritos con calificación y notas
- app/win_table.py   catálogo: filtros, orden, ficha, agregar establecimiento
- app/win_canvas.py  (tu archivo del mapa, no incluido aquí: copia el tuyo)
- data/sample.csv    Nombre, Tipo, Precio_promedio, Ubicación, Promoción + opcionales Zona, Etiquetas, Horario

Etiquetas: separa con ; por ejemplo  Vegana; Sin gluten  (activa el filtro de dieta).
