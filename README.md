# Automatización Trenes — Paso 1: Scraper

Pipeline de automatización semanal que busca trenes baratos desde Madrid al próximo fin de semana. Este repositorio contiene el **Paso 1 de 4**: scraping y generación del CSV limpio que consume el siguiente script.

## Qué hace

Cada lunes a las 8:00 (ejecutado por `schedule` desde el orquestador):

1. Calcula automáticamente la fecha del próximo sábado.
2. Para cada uno de los 9 destinos fijos, consulta la web de trenes.com.
3. Extrae todos los trenes disponibles con precio, horarios, duración, operador y si es directo.
4. Guarda un CSV ordenado por precio en la misma carpeta del script.

## Requisitos

- Python 3.10 o superior
- Paquete `requests`

```bash
pip install requests
```

## Ejecución manual

```bash
python scraper_trenes.py
```

Salida esperada en consola:

```
Fecha de busqueda: 30/05/2026 (proximo sabado)

Buscando Madrid -> Sevilla... OK 26 trenes encontrados
Buscando Madrid -> Valencia... OK 21 trenes encontrados
...

Scraping completado. 193 trenes encontrados en 9 destinos. Fichero guardado: resultados_2026-05-30.csv
```

## Output: CSV generado

Nombre del fichero: `resultados_YYYY-MM-DD.csv` (fecha = próximo sábado).

Columnas en orden:

| Columna | Ejemplo |
|---|---|
| origen | Madrid |
| destino | Sevilla |
| fecha | 30/05/2026 |
| precio | 25.0 |
| hora_salida | 17:05 |
| hora_llegada | 19:57 |
| duracion | 2h 52m |
| operador | Tren Avlo |
| directo | True |

Ordenado por `precio` ascendente.

## Uso desde otro script (Paso 2)

El módulo se puede importar sin que se ejecute automáticamente:

```python
from scraper_trenes import ejecutar_scraping

fichero_csv = ejecutar_scraping()  # devuelve un Path al CSV generado
```

## Destinos cubiertos

Madrid Atocha → Sevilla, Valencia, Barcelona, Málaga, A Coruña, Alicante, Zaragoza, Córdoba, Murcia.

## Manejo de errores

- Si un destino falla (timeout, error HTTP, JSON inesperado) se imprime un aviso y se continúa con el siguiente.
- Al final se lista el resumen de destinos con error si los hay.
- Si no se puede conectar con trenes.com al iniciar, el script lanza una excepción y se detiene.
