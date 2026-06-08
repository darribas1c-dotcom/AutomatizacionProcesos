import sys
import re
import requests
import csv
import time
import json
from datetime import date, timedelta
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')


ORIGEN_NOMBRE = "Madrid"
ORIGEN_CODIGO = "11613"

DESTINOS = [
    {"nombre": "Sevilla",   "codigo": "11318"},
    {"nombre": "Valencia",  "codigo": "11614"},
    {"nombre": "Barcelona", "codigo": "11610"},
    {"nombre": "Málaga",    "codigo": "10871"},
    {"nombre": "A Coruña",  "codigo": "10001"},
    {"nombre": "Alicante",  "codigo": "10048"},
    {"nombre": "Zaragoza",  "codigo": "11617"},
    {"nombre": "Córdoba",   "codigo": "10426"},
    {"nombre": "Murcia",    "codigo": "10317"},
]

BASE_URL = "https://www.trenes.com"
RESULTS_URL = "https://www.trenes.com/resultados/"
API_URL = "https://www.trenes.com/apisTR/vResults.php"

HEADERS_HTML = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "es-ES,es;q=0.9",
    "Referer": "https://www.trenes.com/",
}
HEADERS_AJAX = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/javascript, */*; q=0.01",
    "Accept-Language": "es-ES,es;q=0.9",
    "X-Requested-With": "XMLHttpRequest",
}

# Sentinel para distinguir "error" de "lista vacía sin error"
_ERROR = object()


def proximo_sabado() -> date:
    hoy = date.today()
    dias_hasta_sabado = (5 - hoy.weekday()) % 7
    if dias_hasta_sabado == 0:
        dias_hasta_sabado = 7
    return hoy + timedelta(days=dias_hasta_sabado)


def iniciar_session() -> requests.Session:
    session = requests.Session()
    try:
        session.get(BASE_URL, headers=HEADERS_HTML, timeout=15)
    except requests.RequestException as e:
        raise RuntimeError(
            f"No se pudo conectar con {BASE_URL}: {e}"
        ) from e
    return session


def _extraer_hidden(html: str, field_name: str) -> str:
    for inp in re.finditer(r'<input[^>]+>', html, re.IGNORECASE):
        tag = inp.group()
        nm = re.search(r'name=["\']([^"\']+)["\']', tag)
        if nm and nm.group(1) == field_name:
            vm = re.search(r'value=["\']([^"\']*)["\']', tag)
            return vm.group(1) if vm else ""
    return ""


def cargar_pagina_resultados(
    session: requests.Session,
    destino: dict,
    fecha_str: str,
) -> tuple[str, str] | None:
    url = (
        f"{RESULTS_URL}"
        f"?ot={ORIGEN_CODIGO}&dt={destino['codigo']}"
        f"&fi={fecha_str}&iv=0&tt=0&p1=30&pn=1"
    )
    try:
        r = session.get(url, headers=HEADERS_HTML, timeout=20, allow_redirects=True)
        r.raise_for_status()
    except requests.RequestException:
        return None

    cb1 = _extraer_hidden(r.text, "cb1")
    sessiondb = _extraer_hidden(r.text, "sessiondb")

    if not cb1 or not sessiondb:
        return None

    return cb1, sessiondb


def buscar_destino(
    session: requests.Session,
    destino: dict,
    fecha_str: str,
) -> list[dict] | object:
    nombre = destino["nombre"]

    sesion_data = cargar_pagina_resultados(session, destino, fecha_str)
    if sesion_data is None:
        print(f"[AVISO] Error buscando {ORIGEN_NOMBRE} -> {nombre}, continuando... (no se pudo cargar pagina de resultados)")
        return _ERROR

    cb1, sessiondb = sesion_data
    referer = (
        f"{RESULTS_URL}?ot={ORIGEN_CODIGO}&dt={destino['codigo']}"
        f"&fi={fecha_str}&iv=0&tt=0&p1=30&pn=1&sessiondb={sessiondb}"
    )

    params = {
        "apV": "21", "si": "0", "v": "1", "tt": "0",
        "cambios": "0", "anulaciones": "0", "directos": "0",
        "ida_tarifa": "", "SQLComp": "",
        "tipo": "ida", "orden": "precio", "ur": "1",
        "cb": cb1, "hi": "", "hv": "",
        "sessiondb": sessiondb, "lang": "es",
        "IdPedido": "", "codigo": "",
        "opi": "0", "opv": "0", "rb": "0",
        "tarifasSeleccionadas": "0", "dv": "0", "ppr": "0",
    }

    try:
        r = session.get(
            API_URL,
            params=params,
            headers={**HEADERS_AJAX, "Referer": referer},
            timeout=25,
        )
        r.raise_for_status()
        data = json.loads(r.text, strict=False)
    except requests.Timeout:
        print(f"[AVISO] Error buscando {ORIGEN_NOMBRE} -> {nombre}, continuando... (timeout)")
        return _ERROR
    except requests.HTTPError as e:
        print(f"[AVISO] Error buscando {ORIGEN_NOMBRE} -> {nombre}, continuando... (HTTP {e.response.status_code})")
        return _ERROR
    except requests.RequestException as e:
        print(f"[AVISO] Error buscando {ORIGEN_NOMBRE} -> {nombre}, continuando... ({e})")
        return _ERROR
    except (json.JSONDecodeError, ValueError):
        print(f"[AVISO] Error buscando {ORIGEN_NOMBRE} -> {nombre}, continuando... (respuesta no es JSON valido)")
        return _ERROR

    try:
        trayectos = data[0]["trayectos"]
    except (KeyError, IndexError, TypeError):
        print(f"[AVISO] Error buscando {ORIGEN_NOMBRE} -> {nombre}, continuando... (estructura JSON inesperada)")
        return _ERROR

    resultados = []
    for t in trayectos:
        try:
            precio = float(t["price"])
            hora_salida = t["origin"]["time"]
            hora_llegada = t["destination"]["time"]
            duracion = t["info"]["duration"]
            operador = t["name"]
            directo = t["numescalas"] == "0"
        except (KeyError, TypeError, ValueError):
            continue  # trayecto con datos incompletos

        if precio >= 9_999_999:
            continue  # agotado

        resultados.append({
            "origen": ORIGEN_NOMBRE,
            "destino": nombre,
            "fecha": fecha_str,
            "precio": precio,
            "hora_salida": hora_salida,
            "hora_llegada": hora_llegada,
            "duracion": duracion,
            "operador": operador,
            "directo": directo,
        })

    print(f"Buscando {ORIGEN_NOMBRE} -> {nombre}... OK {len(resultados)} trenes encontrados")
    return resultados


def guardar_csv(resultados: list[dict], fecha: date) -> Path:
    columnas = [
        "origen", "destino", "fecha", "precio",
        "hora_salida", "hora_llegada", "duracion", "operador", "directo",
    ]
    fichero = Path(__file__).parent / f"resultados_{fecha.isoformat()}.csv"

    with open(fichero, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columnas)
        writer.writeheader()
        writer.writerows(resultados)

    return fichero


def ejecutar_scraping() -> Path:
    sabado = proximo_sabado()
    fecha_str = sabado.strftime("%d/%m/%Y")

    print(f"Fecha de busqueda: {fecha_str} (proximo sabado)\n")

    session = iniciar_session()

    todos_resultados = []
    destinos_con_error = []

    for i, destino in enumerate(DESTINOS):
        resultado = buscar_destino(session, destino, fecha_str)

        if resultado is _ERROR:
            destinos_con_error.append(destino["nombre"])
        else:
            todos_resultados.extend(resultado)

        if i < len(DESTINOS) - 1:
            time.sleep(1)

    todos_resultados.sort(key=lambda x: x["precio"])

    fichero = guardar_csv(todos_resultados, sabado)

    num_destinos_ok = len({r["destino"] for r in todos_resultados})
    print(
        f"\nScraping completado. {len(todos_resultados)} trenes encontrados "
        f"en {num_destinos_ok} destinos. "
        f"Fichero guardado: {fichero.name}"
    )

    if destinos_con_error:
        print(f"[AVISO] Destinos con error: {', '.join(destinos_con_error)}")

    return fichero


if __name__ == "__main__":
    ejecutar_scraping()
