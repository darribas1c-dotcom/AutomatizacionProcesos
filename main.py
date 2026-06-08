import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import importlib.util


def _cargar(nombre: str):
    ruta = Path(__file__).parent / f"{nombre}.py"
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


if __name__ == "__main__":
    print("=" * 60)
    print("PASO 1 — Scraping de precios")
    print("=" * 60)
    scraper = _cargar("scraper_trenes")
    ruta_csv = scraper.ejecutar_scraping()

    print()
    print("=" * 60)
    print("PASO 2 — Excel, carpetas y envío de email")
    print("=" * 60)
    organizador = _cargar("organizar_excel_trenes")
    organizador.procesar(str(ruta_csv))
