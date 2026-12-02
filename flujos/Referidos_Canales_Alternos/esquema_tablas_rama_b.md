# Esquema de tablas para Fabric — Rama B (Mix Retiros ATM vs Ventanilla)

Fuentes analizadas (carpeta `Referidos_Canales_Alternos\fuentes\`):

- `Listado de agencias - ATM.csv` → nodo 2441 (`File Reader — Listado Agn ATM`).
- `Base Transacciones ATM.csv` → nodo 2442 (`File Reader — Trnx ATM`).
- `Retiros Agencias.csv` → nodo 2447 (`File Reader — Retiros Agencia`).

Misma metodología que en `esquema_tablas_rama_a.md`: tipos y longitudes calculados
leyendo el csv completo, no una muestra.

## 1) `Listado de agencias - ATM.csv` → `ARCHIVOS_KNIME.listado_agencias_atm`

Delimitador: `,` — Encoding: Windows-1252, sin BOM (se mantiene igual tras la
actualización del csv; ya casi no quedan acentos en el archivo, pero por seguridad se
sigue leyendo con `encoding=windows-1252`). Filas: 125 (mismos datos que antes, solo
cambiaron los encabezados).

> **Actualización 20/07**: el csv fuente llegó con encabezados renombrados (más cortos,
> ya en minúsculas/snake_case donde aplica). Los datos y los conteos no cambiaron —
> solo el nombre de columna limpio que produce `carga_listado_agencias_atm.py`. Ya se
> actualizó el notebook (nodos 2443/2445/2446/2452) para usar los nombres nuevos.

| Columna original (antes) | Columna original (ahora) | Columna limpia | Tipo sugerido | Longitud máx. | Notas |
|---|---|---|---|---:|---|
| `acc_termid` | `acc_termid` | `acc_termid` | `string` | 8 | Código de terminal ATM, ej. `SHN00002`. Sin duplicados (125 códigos únicos para 125 filas). |
| `Nombre maestro canales (nombre que debe estar en el reporte` | `Nombre maestro_canales` | `Nombre_maestro_canales` | `string` | 35 | Nombre de agencia a mostrar en el reporte final. |
| `Código T24` | `codigo_t24` | `codigo_t24` | `bigint` (rango 110,000,000,000–149,200,000,000, no cabe en Int32) | 12 | Código de agencia en T24, mismo formato que `COD_AGENCIA`/`CODIGOAGENCIAT24` de la Rama A. |
| `terminal_location (Nombre según canal ATM)` | `terminal_location` | `terminal_location` | `string` | 27 | No se usa en el flujo (no aparece en ningún join/regla de los nodos reales). |

## 2) `Base Transacciones ATM.csv` → `ARCHIVOS_KNIME.base_transacciones_atm`

Delimitador: `,` — Encoding: UTF-8 con BOM. Filas: 581 (una por terminal ATM).

| Columna original | Columna limpia | Tipo sugerido | Longitud máx. | Notas |
|---|---|---|---:|---|
| `acc_termid` | `acc_termid` | `string` | 16 | **El 100% de las filas traen espacios de relleno pegados** (ej. `"SHN00058        "`, 16 caracteres en vez de 8) — es un export de ancho fijo. Por eso el flujo real tiene un nodo de `strip()` (2444) antes de cualquier cruce. |
| `terminal_location` | `terminal_location` | `string` | 25 | Mismo relleno con espacios. No se limpia en ningún nodo del flujo real — llega con el padding intacto hasta la salida. |
| `acc_ident` | `acc_ident` | `string` | 22 | Mismo relleno. Se descarta antes de la salida final (Column Filter 2450). |
| `terminal_city` | `terminal_city` | `string` | 13 | Mismo relleno. Se descarta antes de la salida final. |
| `registros` | `registros` | `int` (rango 21–3690) | 4 | Cantidad de transacciones de ese terminal en el periodo. Sin vacíos. |

## 3) `Retiros Agencias.csv` → `ARCHIVOS_KNIME.retiros_agencias`

Delimitador: `,` — Encoding: UTF-8 con BOM. Filas: 87,843 (con volumen real, a diferencia
de las otras dos fuentes de esta rama). 35 columnas en total, pero **el flujo real solo
usa 2** (`CODIGO_AGENCIA` y `ACCOUNT_1`); las otras 33 se descartan en el Column Filter
2449 y no se documentan aquí en detalle.

| Columna original | Columna limpia | Tipo sugerido | Longitud máx. | Notas |
|---|---|---|---:|---|
| `CODIGO_AGENCIA` | `CODIGO_AGENCIA` | `bigint` (rango 110,000,000,000–149,700,000,000, no cabe en Int32) | 12 | 198 agencias distintas en el archivo. Sin `NULL` literal. |
| `ACCOUNT_1` | `ACCOUNT_1` | `string` | 12 | **No es numérica** — es un número de cuenta con prefijo de moneda (ej. `HNL100005396`), no un monto ni un conteo. El nodo GroupBy 2448 la agrega con el método `Count` (cuenta cuántas filas trae cada agencia, no suma el valor de la cuenta), así que el tipo string no es un problema: se usa `count()`, no `sum()`. |

Las otras 33 columnas (`DATE_TIME`, `ANIO`, `MES`, `AMOUNT_LOCAL_1`, `NOMBRE_AGENCIA`,
etc.) se leen igual con `inferSchema` pero no entran a ningún nodo de la Rama B — se
descartan justo después de leer la fuente.

## Avisos críticos antes de cargar a Fabric

1. **Tres encodings distintos entre las fuentes de esta rama y las de la Rama A.**
   `Listado de agencias - ATM.csv` es Windows-1252 sin BOM; `Base Transacciones ATM.csv`
   y `Retiros Agencias.csv` son UTF-8 con BOM (igual que las fuentes de la Rama A). No se
   puede reusar un solo script de carga con las mismas opciones para las tres — el de
   Listado necesita `.option("encoding", "windows-1252")` en vez de `"UTF-8"`.
2. **Padding de espacios en `Base Transacciones ATM.csv`.** No es solo `acc_termid`
   (que sí se limpia en el nodo 2444) — `terminal_location`, `acc_ident` y
   `terminal_city` también traen el mismo relleno y **nunca se limpian** en ningún nodo
   del flujo real. Si alguno de esos tres campos llega a usarse en un reporte visible,
   probablemente haga falta agregarle un `trim()` que hoy no existe en KNIME.
3. **`ACCOUNT_1` no es un monto ni un conteo por sí sola** — es un número de cuenta con
   prefijo de moneda. Cualquier intento de sumarla o promediarla directamente daría un
   resultado sin sentido de negocio; el flujo real solo la usa para contar filas.
4. **`CODIGO_AGENCIA` (Retiros) y `codigo_t24` (Listado ATM) no caben en `Int32`** —
   igual que `COD_AGENCIA`/`CODIGOAGENCIAT24` en la Rama A, deben tipearse `bigint`.
