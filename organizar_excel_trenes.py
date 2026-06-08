"""
Organiza el Excel generado por crear_excel_trenes_filtros.py en carpetas
estructuradas por año, mes y semana (fecha del sábado).

Estructura de carpetas creada:
    informes_trenes/
    └── 2026/
        └── 05_Mayo/
            └── 2026-05-30/
                └── informe_trenes_datos_2026-05-30.xlsx

Uso (dos modos):

  1) Pasar el CSV directamente — genera el Excel Y lo organiza:
       python organizar_excel_trenes.py resultados_2026-05-30.csv

  2) Pasar un Excel ya generado — solo lo organiza:
       python organizar_excel_trenes.py informe_trenes_datos_2026-05-30.xlsx

  3) Sin argumentos — busca automáticamente el CSV más reciente
     en la carpeta del script, genera el Excel y lo organiza:
       python organizar_excel_trenes.py

Dependencias: pandas openpyxl  (ya requeridas por los scripts anteriores)
"""

import sys
import re
import shutil
from pathlib import Path
from datetime import date, datetime

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# ---------------------------------------------------------------------------
# Nombres de meses en español
# ---------------------------------------------------------------------------
MESES_ES = {
    1: "Enero", 2: "Febrero", 3: "Marzo", 4: "Abril",
    5: "Mayo", 6: "Junio", 7: "Julio", 8: "Agosto",
    9: "Septiembre", 10: "Octubre", 11: "Noviembre", 12: "Diciembre",
}

# Carpeta raíz donde se creará toda la estructura (junto a este script)
CARPETA_RAIZ = Path(__file__).parent / "informes_trenes"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def ruta_destino(fecha: date) -> Path:
    """
    Devuelve la ruta completa de la carpeta donde debe ir el Excel:
        informes_trenes/<año>/<MM_Mes>/<YYYY-MM-DD>/
    La crea si no existe.
    """
    anio = str(fecha.year)
    mes = f"{fecha.month:02d}_{MESES_ES[fecha.month]}"
    semana = fecha.isoformat()  # ej: 2026-05-30

    carpeta = CARPETA_RAIZ / anio / mes / semana
    carpeta.mkdir(parents=True, exist_ok=True)
    return carpeta


def extraer_fecha_de_nombre(ruta: Path) -> date | None:
    """
    Intenta extraer una fecha YYYY-MM-DD del nombre del fichero.
    Funciona tanto para CSVs  (resultados_2026-05-30.csv)
    como para Excels          (informe_trenes_datos_2026-05-30.xlsx).
    """
    match = re.search(r"(\d{4}-\d{2}-\d{2})", ruta.name)
    if match:
        try:
            return date.fromisoformat(match.group(1))
        except ValueError:
            pass
    return None


def csv_mas_reciente(carpeta: Path) -> Path | None:
    """Devuelve el CSV con 'resultados_' más reciente de la carpeta."""
    candidatos = sorted(
        carpeta.glob("resultados_*.csv"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    return candidatos[0] if candidatos else None


# ---------------------------------------------------------------------------
# Núcleo
# ---------------------------------------------------------------------------

def generar_excel_desde_csv(ruta_csv: Path) -> Path:
    """
    Delega en crear_excel_trenes_filtros.py para generar el Excel.
    Importa la función crear_excel directamente si el módulo está disponible
    junto a este script; si no, lo llama como subproceso.
    """
    directorio = Path(__file__).parent
    modulo = directorio / "crear_excel_trenes_filtros.py"

    if modulo.exists():
        # Importación dinámica para no obligar a tener el módulo instalado
        import importlib.util
        spec = importlib.util.spec_from_file_location("crear_excel_trenes_filtros", modulo)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.crear_excel(ruta_csv)
    else:
        # Fallback: subproceso
        import subprocess
        resultado = subprocess.run(
            [sys.executable, str(modulo), str(ruta_csv)],
            capture_output=True, text=True,
        )
        if resultado.returncode != 0:
            raise RuntimeError(
                f"Error al generar el Excel:\n{resultado.stderr}"
            )
        # El script imprime la ruta en la última línea con "Excel generado"
        for linea in reversed(resultado.stdout.splitlines()):
            if linea.strip():
                posible = Path(linea.strip().split(":")[-1].strip())
                if posible.exists():
                    return posible
        raise RuntimeError("No se pudo determinar la ruta del Excel generado.")


def mover_excel(ruta_excel: Path, fecha: date) -> Path:
    """Mueve (o copia si está en otro disco) el Excel a la carpeta destino."""
    carpeta = ruta_destino(fecha)
    destino = carpeta / ruta_excel.name

    if destino.resolve() == ruta_excel.resolve():
        print(f"El Excel ya está en la carpeta correcta: {destino}")
        return destino

    shutil.move(str(ruta_excel), str(destino))
    return destino


def procesar(argumento: str | None = None) -> None:
    directorio_script = Path(__file__).parent

    # ── Determinar qué fichero se nos pasa (o buscar automáticamente) ──────
    if argumento is None:
        ruta_csv = csv_mas_reciente(directorio_script)
        if ruta_csv is None:
            print("No se encontró ningún CSV 'resultados_*.csv' en la carpeta del script.")
            print("Uso: python organizar_excel_trenes.py [archivo.csv | archivo.xlsx]")
            sys.exit(1)
        print(f"CSV detectado automáticamente: {ruta_csv.name}")
        ruta_entrada = ruta_csv
    else:
        ruta_entrada = Path(argumento).resolve()
        if not ruta_entrada.exists():
            print(f"Fichero no encontrado: {ruta_entrada}")
            sys.exit(1)

    extension = ruta_entrada.suffix.lower()

    # ── Generar Excel si hace falta ─────────────────────────────────────────
    if extension == ".csv":
        print(f"Generando Excel desde CSV: {ruta_entrada.name} ...")
        ruta_excel = generar_excel_desde_csv(ruta_entrada)
        print(f"Excel generado: {ruta_excel.name}")
    elif extension in (".xlsx", ".xlsm"):
        ruta_excel = ruta_entrada
    else:
        print(f"Extensión no reconocida: '{extension}'. Pasa un .csv o un .xlsx.")
        sys.exit(1)

    # ── Extraer fecha del nombre del fichero ────────────────────────────────
    fecha = extraer_fecha_de_nombre(ruta_excel)
    if fecha is None:
        # Último recurso: fecha de hoy
        fecha = date.today()
        print(
            f"[AVISO] No se pudo extraer la fecha del nombre '{ruta_excel.name}'. "
            f"Se usará la fecha de hoy: {fecha.isoformat()}"
        )

    # ── Mover Excel a la estructura de carpetas ─────────────────────────────
    destino = mover_excel(ruta_excel, fecha)

    print()
    print("✓ Excel organizado correctamente.")
    print(f"  Ruta: {destino}")
    print()
    print("Estructura creada:")
    # Mostrar árbol desde la carpeta raíz
    _mostrar_arbol(CARPETA_RAIZ, prefijo="  ")

    # Enviar informe por email
    try:
        import pandas as pd
        from email_informe import enviar_informe
        if extension == ".csv":
            df_email = pd.read_csv(ruta_entrada, encoding="utf-8")
        else:
            df_email = pd.read_excel(destino, sheet_name="Datos")
        print()
        enviar_informe(df_email, fecha, destino)
    except Exception as e:
        print(f"\n[AVISO] No se pudo enviar el informe por email: {e}")


def _mostrar_arbol(carpeta: Path, prefijo: str = "") -> None:
    """Muestra un árbol sencillo de la carpeta raíz informes_trenes."""
    if not carpeta.exists():
        return
    print(f"{prefijo}📁 {carpeta.name}/")
    elementos = sorted(carpeta.iterdir())
    for i, elem in enumerate(elementos):
        conector = "└── " if i == len(elementos) - 1 else "├── "
        if elem.is_dir():
            print(f"{prefijo}    {conector}📁 {elem.name}/")
            _mostrar_arbol_nivel(elem, prefijo + "    " + ("    " if i == len(elementos) - 1 else "│   "))
        else:
            icono = "📄" if elem.suffix in (".xlsx", ".xlsm") else "📋"
            print(f"{prefijo}    {conector}{icono} {elem.name}")


def _mostrar_arbol_nivel(carpeta: Path, prefijo: str) -> None:
    elementos = sorted(carpeta.iterdir())
    for i, elem in enumerate(elementos):
        conector = "└── " if i == len(elementos) - 1 else "├── "
        if elem.is_dir():
            print(f"{prefijo}{conector}📁 {elem.name}/")
            _mostrar_arbol_nivel(elem, prefijo + ("    " if i == len(elementos) - 1 else "│   "))
        else:
            icono = "📄" if elem.suffix in (".xlsx", ".xlsm") else "📋"
            print(f"{prefijo}{conector}{icono} {elem.name}")


# ---------------------------------------------------------------------------
# Punto de entrada
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else None
    procesar(arg)
