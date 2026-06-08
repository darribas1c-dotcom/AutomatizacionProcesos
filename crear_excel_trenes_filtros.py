"""
Crea un Excel SOLO con la hoja 'Datos' a partir del CSV generado por el scraper de trenes.
Versión corregida para que no aparezcan celdas con ######## en Excel.

Uso:
    pip install pandas openpyxl
    python crear_excel_trenes_solo_datos_v2.py resultados_2026-05-30.csv
"""

import sys
from pathlib import Path
from datetime import datetime

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.table import Table, TableStyleInfo

COLUMNAS_ESPERADAS = [
    "origen", "destino", "fecha", "precio", "hora_salida",
    "hora_llegada", "duracion", "operador", "directo"
]


def limpiar_datos(ruta_csv: Path) -> pd.DataFrame:
    df = pd.read_csv(ruta_csv, encoding="utf-8")
    df.columns = [c.strip().lower() for c in df.columns]

    faltan = [c for c in COLUMNAS_ESPERADAS if c not in df.columns]
    if faltan:
        raise ValueError(f"Faltan columnas en el CSV: {faltan}")

    df = df[COLUMNAS_ESPERADAS].copy()

    # MUY IMPORTANTE:
    # Dejamos fecha, horas y duración como texto para evitar que Excel las interprete
    # como fechas/horas internas y muestre ######## por ancho o formato.
    for col in ["fecha", "hora_salida", "hora_llegada", "duracion"]:
        df[col] = df[col].astype(str).str.strip()

    df["origen"] = df["origen"].astype(str).str.strip()
    df["destino"] = df["destino"].astype(str).str.strip()
    df["operador"] = df["operador"].astype(str).str.strip()

    df["precio"] = pd.to_numeric(df["precio"], errors="coerce")
    df = df.dropna(subset=["origen", "destino", "precio"])
    df = df.sort_values(["origen", "destino", "precio", "hora_salida"])

    df["directo"] = df["directo"].map({True: "Sí", False: "No", "True": "Sí", "False": "No"}).fillna(df["directo"].astype(str))

    # Columna útil para saber cuál es la opción más barata por ruta.
    df["ranking_precio"] = df.groupby(["origen", "destino"])["precio"].rank(method="first").astype(int)

    return df


def ajustar_columnas(ws):
    # Anchuras fijas y legibles para evitar ######## en Excel.
    anchos = {
        "A": 16,  # origen
        "B": 18,  # destino
        "C": 16,  # fecha
        "D": 14,  # precio
        "E": 16,  # hora_salida
        "F": 16,  # hora_llegada
        "G": 18,  # duracion
        "H": 18,  # operador
        "I": 12,  # directo
        "J": 16,  # ranking_precio
    }
    for letra, ancho in anchos.items():
        ws.column_dimensions[letra].width = ancho

    for row in ws.iter_rows():
        for cell in row:
            cell.alignment = Alignment(vertical="center")


def crear_excel(ruta_csv: Path) -> Path:
    df = limpiar_datos(ruta_csv)

    fecha_archivo = datetime.now().strftime("%Y-%m-%d")
    ruta_salida = ruta_csv.parent / f"informe_trenes_datos_{fecha_archivo}.xlsx"

    with pd.ExcelWriter(ruta_salida, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Datos", index=False)

    wb = load_workbook(ruta_salida)
    ws = wb["Datos"]

    ultima_fila = ws.max_row
    ultima_col = ws.max_column
    ultima_letra = ws.cell(row=1, column=ultima_col).column_letter
    rango_tabla = f"A1:{ultima_letra}{ultima_fila}"

    tabla = Table(displayName="TablaTrenes", ref=rango_tabla)
    tabla.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2",
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False,
    )
    ws.add_table(tabla)
    ws.auto_filter.ref = rango_tabla
    ws.freeze_panes = "A2"
    ws.sheet_view.showGridLines = False

    fill = PatternFill("solid", fgColor="1F4E78")
    font = Font(color="FFFFFF", bold=True)
    for cell in ws[1]:
        cell.fill = fill
        cell.font = font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    # Formatos seguros.
    headers = {cell.value: cell.column for cell in ws[1]}

    if "precio" in headers:
        col = headers["precio"]
        for row in range(2, ultima_fila + 1):
            ws.cell(row=row, column=col).number_format = '#,##0.00 "€"'

    # Forzar texto en fecha, horas y duración.
    for nombre_col in ["fecha", "hora_salida", "hora_llegada", "duracion"]:
        if nombre_col in headers:
            col = headers[nombre_col]
            for row in range(2, ultima_fila + 1):
                ws.cell(row=row, column=col).number_format = "@"

    ajustar_columnas(ws)
    wb.save(ruta_salida)
    return ruta_salida


def main():
    if len(sys.argv) < 2:
        print("Uso: python crear_excel_trenes_solo_datos_v2.py resultados_YYYY-MM-DD.csv")
        sys.exit(1)

    ruta_csv = Path(sys.argv[1]).resolve()
    if not ruta_csv.exists():
        print(f"No existe el CSV: {ruta_csv}")
        sys.exit(1)

    salida = crear_excel(ruta_csv)
    print(f"Excel generado correctamente: {salida}")
    print("El Excel solo tiene la hoja 'Datos', con filtros en las cabeceras y sin celdas ########.")


if __name__ == "__main__":
    main()
