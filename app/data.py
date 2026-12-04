"""Capa de datos de Fonda Foráneo.

Aquí vive todo lo que NO es interfaz: leer/guardar el catálogo (CSV),
preferencias, favoritos y calificaciones (JSON), además de filtrar y
recomendar. Todas las ventanas usan este módulo, así que una regla se
cambia en un solo lugar.
"""
from __future__ import annotations

import csv
import io
import json
import os
import re
import tempfile
import traceback
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import NamedTuple

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
ARCHIVO_CATALOGO = "sample.csv"
ARCHIVO_PREFERENCIAS = "preferencias.json"
ARCHIVO_FAVORITOS = "favoritos.json"
ARCHIVO_CALIFICACIONES = "calificaciones.json"

# Columnas con las que se guarda el catálogo. Zona, Etiquetas y Horario son
# opcionales: si no existen en tu CSV, la app funciona igual.
COLUMNAS = ["Nombre", "Tipo", "Precio_promedio", "Ubicación",
            "Promoción", "Zona", "Etiquetas", "Horario"]
ETIQUETAS_DIETA = ["Vegetariana", "Vegana", "Sin gluten"]

_SIN_PROMO = {"", "sin promocion", "sin promociones", "ninguna", "ninguno",
              "no", "n/a", "na", "-"}
_ALIAS = {
    "nombre": "nombre", "tipo": "tipo",
    "precio_promedio": "precio", "precio": "precio",
    "ubicacion": "ubicacion", "direccion": "ubicacion",
    "promocion": "promocion", "zona": "zona",
    "etiquetas": "etiquetas", "horario": "horario",
}


def normalizar(texto) -> str:
    """Minúsculas, sin acentos y sin espacios repetidos (para comparar)."""
    texto = unicodedata.normalize("NFKD", str(texto or ""))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return " ".join(texto.lower().split())


def parsear_precio(valor) -> float | None:
    """Acepta 60, '60$', '$85', '85 MXN', '1,200'. Devuelve None si no es válido."""
    if valor is None or isinstance(valor, bool):
        return None
    if isinstance(valor, (int, float)):
        return float(valor) if valor > 0 else None
    m = re.search(r"\d[\d,]*(?:\.\d+)?", str(valor))
    if not m:
        return None
    numero = float(m.group().replace(",", ""))
    return numero if numero > 0 else None


@dataclass
class Establecimiento:
    nombre: str
    tipo: str = ""
    precio: float | None = None
    ubicacion: str = ""
    promocion: str = ""
    zona: str = ""
    etiquetas: list[str] = field(default_factory=list)
    horario: str = ""

    @property
    def clave(self) -> str:
        return normalizar(self.nombre)

    @property
    def tiene_promo(self) -> bool:
        return normalizar(self.promocion) not in _SIN_PROMO

    @property
    def promo_txt(self) -> str:
        return self.promocion.strip() if self.tiene_promo else "Sin promoción"

    @property
    def precio_txt(self) -> str:
        return "—" if self.precio is None else f"${self.precio:g}"


# ---------------------------------------------------------------- avisos
_oyentes: list = []


def al_cambiar(callback):
    """Registra una función a llamar cuando cambien los datos.
    Devuelve otra función para cancelar el registro."""
    _oyentes.append(callback)

    def quitar():
        if callback in _oyentes:
            _oyentes.remove(callback)
    return quitar


def notificar():
    for cb in list(_oyentes):
        try:
            cb()
        except Exception:  # una ventana rota no debe romper a las demás
            traceback.print_exc()


# ------------------------------------------------------------ utilidades
_estado = {"catalogo": None, "favs": None, "cal": None}


def reiniciar_cache():
    _estado.update(catalogo=None, favs=None, cal=None)


def _leer_json(nombre, defecto):
    try:
        with open(DATA_DIR / nombre, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return defecto


def _escritura_atomica(nombre, escribir, **abrir):
    """Escribe en un temporal y lo renombra: nunca deja un archivo a medias."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=DATA_DIR, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", **abrir) as f:
            escribir(f)
        os.replace(tmp, DATA_DIR / nombre)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _escribir_json(nombre, datos):
    _escritura_atomica(
        nombre, lambda f: json.dump(datos, f, ensure_ascii=False, indent=2),
        encoding="utf-8")


# -------------------------------------------------------------- catálogo
def _leer_texto(ruta: Path) -> str:
    for codificacion in ("utf-8-sig", "cp1252"):  # cp1252: CSV de Excel
        try:
            with open(ruta, "r", encoding=codificacion, newline="") as f:
                return f.read()
        except UnicodeDecodeError:
            continue
    raise UnicodeError("No se reconoce la codificación del archivo.")


def _leer_csv(ruta: Path):
    texto = _leer_texto(ruta)
    primera = texto.splitlines()[0] if texto.strip() else ""
    delimitador = ";" if primera.count(";") > primera.count(",") else ","
    filas = list(csv.reader(io.StringIO(texto), delimiter=delimitador))
    if not filas:
        return [], ["El archivo está vacío."]
    columnas = [_ALIAS.get(normalizar(c)) for c in filas[0]]
    if "nombre" not in columnas:
        return [], ["Falta la columna 'Nombre' en el encabezado."]

    lista, avisos, vistos = [], [], set()
    for n, fila in enumerate(filas[1:], start=2):
        if not any(c.strip() for c in fila):
            continue
        d = {}
        for campo, valor in zip(columnas, fila):
            if campo and campo not in d:
                d[campo] = valor.strip()
        nombre = d.get("nombre", "")
        if not nombre:
            avisos.append(f"Fila {n}: no tiene nombre, se omitió.")
            continue
        if normalizar(nombre) in vistos:
            avisos.append(f"Fila {n}: «{nombre}» está repetido, se omitió.")
            continue
        vistos.add(normalizar(nombre))
        precio = parsear_precio(d.get("precio"))
        if precio is None:
            avisos.append(f"Fila {n}: «{nombre}» no tiene un precio válido.")
        etiquetas = [x.strip() for x in re.split(r"[;,|]", d.get("etiquetas", ""))
                     if x.strip()]
        lista.append(Establecimiento(
            nombre=nombre, tipo=d.get("tipo", ""), precio=precio,
            ubicacion=d.get("ubicacion", ""), promocion=d.get("promocion", ""),
            zona=d.get("zona", ""), etiquetas=etiquetas,
            horario=d.get("horario", "")))
    return lista, avisos


def _firma_catalogo():
    try:
        st = (DATA_DIR / ARCHIVO_CATALOGO).stat()
        return (st.st_mtime_ns, st.st_size)
    except OSError:
        return None


def cargar_catalogo(forzar=False):
    """Devuelve (lista de Establecimiento, lista de avisos).
    Se vuelve a leer solo si el archivo cambió."""
    firma = _firma_catalogo()
    c = _estado["catalogo"]
    if c is not None and not forzar and c[0] == firma:
        return list(c[1]), list(c[2])
    if firma is None:
        lista, avisos = [], [f"No se encontró data/{ARCHIVO_CATALOGO}."]
    else:
        try:
            lista, avisos = _leer_csv(DATA_DIR / ARCHIVO_CATALOGO)
        except (OSError, csv.Error, UnicodeError) as err:
            lista, avisos = [], [f"No se pudo leer el catálogo: {err}"]
    _estado["catalogo"] = (firma, lista, avisos)
    return list(lista), list(avisos)


def recargar_catalogo():
    cargar_catalogo(forzar=True)
    notificar()


def guardar_catalogo(lista):
    def escribir(f):
        w = csv.writer(f)
        w.writerow(COLUMNAS)
        for e in lista:
            w.writerow([e.nombre, e.tipo,
                        "" if e.precio is None else f"{e.precio:g}",
                        e.ubicacion, e.promocion, e.zona,
                        "; ".join(e.etiquetas), e.horario])
    _escritura_atomica(ARCHIVO_CATALOGO, escribir,
                       encoding="utf-8-sig", newline="")
    _estado["catalogo"] = None
    notificar()


def agregar_establecimiento(est: Establecimiento):
    """Agrega un negocio al CSV. Lanza ValueError con un mensaje claro."""
    est.nombre = est.nombre.strip()
    if not est.nombre:
        raise ValueError("El nombre es obligatorio.")
    if est.precio is None:
        raise ValueError("Escribe un precio promedio mayor que cero.")
    lista, _ = cargar_catalogo()
    if any(e.clave == est.clave for e in lista):
        raise ValueError(f"«{est.nombre}» ya está en el catálogo.")
    lista.append(est)
    guardar_catalogo(lista)


def tipos_disponibles(lista):
    return sorted({e.tipo for e in lista if e.tipo}, key=normalizar)


def zonas_disponibles(lista):
    return sorted({e.zona for e in lista if e.zona}, key=normalizar)


def hay_etiquetas(lista):
    return any(e.etiquetas for e in lista)


def resumen(lista):
    precios = [e.precio for e in lista if e.precio is not None]
    return {
        "total": len(lista),
        "promedio": sum(precios) / len(precios) if precios else None,
        "minimo": min(precios) if precios else None,
        "con_promo": sum(1 for e in lista if e.tiene_promo),
        "favoritos": len(cargar_favoritos()),
    }


# ----------------------------------------------------------- preferencias
def cargar_preferencias():
    prefs = {"presupuesto": None, "zona": "", "tipos": [], "dietas": []}
    datos = _leer_json(ARCHIVO_PREFERENCIAS, {})
    if not isinstance(datos, dict):
        return prefs
    prefs["presupuesto"] = parsear_precio(datos.get("presupuesto"))
    zona = str(datos.get("zona") or "").strip()
    prefs["zona"] = "" if normalizar(zona) == "todas" else zona
    for clave, origen in (("tipos", "tipos"), ("dietas", "dietas")):
        valor = datos.get(origen)
        if origen == "dietas" and valor is None:
            valor = datos.get("preferencias")  # nombre usado en la versión anterior
        if isinstance(valor, list):
            prefs[clave] = [str(x) for x in valor]
    return prefs


def guardar_preferencias(prefs):
    _escribir_json(ARCHIVO_PREFERENCIAS, prefs)
    notificar()


# --------------------------------------------------------------- favoritos
def cargar_favoritos():
    if _estado["favs"] is None:
        datos = _leer_json(ARCHIVO_FAVORITOS, [])
        favs, vistos = [], set()
        for x in datos if isinstance(datos, list) else []:
            nombre = str(x).strip()
            if nombre and normalizar(nombre) not in vistos:
                vistos.add(normalizar(nombre))
                favs.append(nombre)
        _estado["favs"] = favs
    return list(_estado["favs"])


def _guardar_favoritos(favs):
    _escribir_json(ARCHIVO_FAVORITOS, favs)
    _estado["favs"] = favs
    notificar()


def claves_favoritas():
    return {normalizar(n) for n in cargar_favoritos()}


def es_favorito(nombre):
    return normalizar(nombre) in claves_favoritas()


def agregar_favorito(nombre) -> bool:
    nombre = nombre.strip()
    if not nombre:
        raise ValueError("Escribe el nombre de un establecimiento.")
    favs = cargar_favoritos()
    if normalizar(nombre) in {normalizar(f) for f in favs}:
        return False
    _guardar_favoritos(favs + [nombre])
    return True


def quitar_favorito(nombre):
    favs = cargar_favoritos()
    nuevos = [f for f in favs if normalizar(f) != normalizar(nombre)]
    if len(nuevos) != len(favs):
        _guardar_favoritos(nuevos)


def alternar_favorito(nombre) -> bool:
    """Devuelve True si quedó como favorito, False si se quitó."""
    if es_favorito(nombre):
        quitar_favorito(nombre)
        return False
    agregar_favorito(nombre)
    return True


def vaciar_favoritos():
    _guardar_favoritos([])


# ----------------------------------------------------------- calificaciones
def calificaciones():
    """Diccionario clave -> {'nombre', 'estrellas', 'nota'} (tus calificaciones)."""
    if _estado["cal"] is None:
        datos = _leer_json(ARCHIVO_CALIFICACIONES, {})
        _estado["cal"] = datos if isinstance(datos, dict) else {}
    return dict(_estado["cal"])


def obtener_calificacion(nombre):
    c = calificaciones().get(normalizar(nombre), {})
    return int(c.get("estrellas", 0)), str(c.get("nota", ""))


def guardar_calificacion(nombre, estrellas, nota=""):
    estrellas = max(0, min(5, int(estrellas)))
    nota = (nota or "").strip()
    nuevo = calificaciones()
    if estrellas == 0 and not nota:
        nuevo.pop(normalizar(nombre), None)
    else:
        nuevo[normalizar(nombre)] = {"nombre": nombre, "estrellas": estrellas,
                                     "nota": nota}
    _escribir_json(ARCHIVO_CALIFICACIONES, nuevo)
    _estado["cal"] = nuevo
    notificar()


# ------------------------------------------------------ filtrar y recomendar
def filtrar(lista, *, texto="", tipo="", tipos=(), precio_max=None,
            solo_promo=False, zona="", dietas=(), solo_favoritos=False):
    t, z, tipo_n = normalizar(texto), normalizar(zona), normalizar(tipo)
    tipos_n = {normalizar(x) for x in tipos}
    dietas_n = [normalizar(d) for d in dietas]
    favs = claves_favoritas() if solo_favoritos else None
    salida = []
    for e in lista:
        if t:
            pajar = normalizar(" ".join([e.nombre, e.tipo, e.ubicacion,
                                         e.promocion, e.zona, *e.etiquetas]))
            if t not in pajar:
                continue
        if tipo_n and normalizar(e.tipo) != tipo_n:
            continue
        if tipos_n and normalizar(e.tipo) not in tipos_n:
            continue
        if precio_max is not None and (e.precio is None or e.precio > precio_max):
            continue
        if solo_promo and not e.tiene_promo:
            continue
        if z and z not in normalizar(f"{e.zona} {e.ubicacion}"):
            continue
        if dietas_n and not set(dietas_n) <= {normalizar(x) for x in e.etiquetas}:
            continue
        if favs is not None and e.clave not in favs:
            continue
        salida.append(e)
    return salida


class Recomendacion(NamedTuple):
    est: Establecimiento
    puntos: int
    razones: list


def recomendar(lista, prefs=None, limite=None):
    """Ordena por qué tanto le conviene al usuario y explica por qué."""
    prefs = prefs or cargar_preferencias()
    favs, cal = claves_favoritas(), calificaciones()
    tipos = {normalizar(t) for t in prefs.get("tipos", [])}
    dietas = {normalizar(d) for d in prefs.get("dietas", [])}
    zona = normalizar(prefs.get("zona", ""))
    presupuesto = prefs.get("presupuesto")
    resultado = []
    for e in lista:
        puntos, razones = 0, []
        if presupuesto is not None and e.precio is not None:
            if e.precio <= presupuesto:
                puntos += 3
                razones.append("Dentro de tu presupuesto")
            else:
                puntos -= 3
        if e.tiene_promo:
            puntos += 2
            razones.append("Tiene promoción")
        if tipos and normalizar(e.tipo) in tipos:
            puntos += 2
            razones.append("Tu tipo de comida")
        if zona and zona in normalizar(f"{e.zona} {e.ubicacion}"):
            puntos += 2
            razones.append("En tu zona")
        if dietas and dietas <= {normalizar(x) for x in e.etiquetas}:
            puntos += 2
            razones.append("Cumple tu dieta")
        if cal.get(e.clave, {}).get("estrellas", 0) >= 4:
            puntos += 1
            razones.append("Lo calificaste bien")
        if e.clave in favs:
            puntos += 1
            razones.append("Es favorito")
        resultado.append(Recomendacion(e, puntos, razones))
    resultado.sort(key=lambda r: (-r.puntos,
                                  r.est.precio if r.est.precio is not None else 1e12,
                                  r.est.clave))
    return resultado[:limite] if limite else resultado
