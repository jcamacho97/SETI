# Esquema de tablas para Fabric — Rama A (Migración Canales Alternos)

Fuentes analizadas (carpeta `Referidos_Canales_Alternos\fuentes\`):

- `Base_Canales_Alternos.csv` → alimenta el nodo 2417 (`File Reader — Base Canales Alternos`).
- `Maestro_Consolidado.csv` → alimenta el nodo 2590 (`XLS Reader — Maestro Empleados`).

> Metodología: los tipos y longitudes se calcularon leyendo el CSV completo (todas las filas, no solo una muestra) e inspeccionando cada columna: si todos los valores no vacíos parsean como entero/decimal/fecha se marca ese tipo; si no, queda como string. La "longitud" es el máximo de caracteres observado en esa columna en todo el archivo. Para `Maestro_Consolidado` además se cruzó contra el esquema **ya confirmado en Fabric real** (`ARCHIVOS_KNIME.maestro_consolidado`, documentado en `Seguros/esquemas.md`), porque esa tabla ya existe — la usa el flujo de Seguros — y no hay que volver a inferirla desde cero.

---

## 1) `Base_Canales_Alternos.csv` → destino sugerido `ARCHIVOS_KNIME.base_canales_alternos`

Delimitador: `,` — Encoding: UTF-8 **con BOM** (el primer nombre de columna trae `﻿` pegado: `﻿Fecha`). Filas de datos: 2,995.

| Columna original | Columna limpia (tras `limpiar_columna`) | Tipo sugerido (Spark/Delta) | Longitud máx. observada | Notas |
|---|---|---|---:|---|
| `﻿Fecha` | `Fecha` | `date` / `timestamp` | 10 | Formato `2026-07-01` (ISO). Con `inferSchema=true` y sin especificar el schema, Spark probablemente la infiera como `timestamp`, no `string`. Si se quiere igual que el resto de fechas del proyecto (que quedaron como `string`, ver `FECHA` de maestro_consolidado), conviene forzarla a `string` para consistencia. |
| `TICKET` | `TICKET` | `string` | 4 | Código corto tipo `C003`, `D600`, `S126`. Nunca vacío. |
| `CLIENTE` | `CLIENTE` | `string` | 166 | Texto libre `"Nombre: ... / VipLevel: N"`. **811 filas (27%) traen el texto literal `NULL`**, no vacío real. |
| `ID` | `ID` | `int` (cabe en Int32; máx. observado 7,407,981) | 7 | **824 filas (28%) traen el texto literal `NULL`**. Ver aviso crítico abajo: con `inferSchema` normal esta columna probablemente quede como `string`, no `int`. |
| `COD_AGENCIA` | `COD_AGENCIA` | `bigint` (rango 110,000,000,000–148,300,000,000, **no cabe en Int32**) | 12 | **1,793 filas (60%) traen el texto literal `NULL`**. Mismo aviso que `ID`. |
| `AGENCIA` | `AGENCIA` | `string` | 31 | Nunca vacío. |
| `SERVICIO` | `SERVICIO` | `string` | 37 | Solo 2 valores distintos (`Remitido a canal alterno / digital` / `Y. Remitido a canal alterno / digital` — noten la inconsistencia con/sin "Y." al inicio, posible dato sucio). |
| `AREA` | `AREA` | `string` | 50 | 12 valores distintos (categorías de área/servicio). |
| `USUARIO` | `USUARIO` | `string` | 11 | Formato `hn37996` (usuario de red en minúsculas) — esta es la columna que el nodo 2419 cruza contra `USUARIORED` (en minúsculas) del maestro. |
| `EDECAN` | `EDECAN` | `string` | 36 | Nombre completo de la persona que atendió. |
| `Cantidad_Interbanca` | `Cantidad_Interbanca` | `int` | 2 | Rango 0–19. Nunca vacío. |
| `Cantidad_sara` | `Cantidad_sara` | `int` | 2 | Rango 0–36. Nunca vacío. |
| `Cantidad_Gesiones_en_Linea` | `Cantidad_Gesiones_en_Linea` | `int` | 1 | Rango 0–5. Nunca vacío. |
| `SUMATORIA` | `SUMATORIA` | `int` | 2 | Rango 0–43. Nunca vacío. |
| `VALIDACION` | `VALIDACION` | `string` | 9 | Solo 2 valores: `Si Aplica` / `No Aplica`. |
| `Cantidad_Cambio_de_Pin` | `Cantidad_Cambio_de_Pin` | `int` | 1 | Rango 0–1 (parece booleano 0/1). Nunca vacío. |

---

## 2) `Maestro_Consolidado.csv` → ya existe en Fabric como `ARCHIVOS_KNIME.maestro_consolidado`

Delimitador: `;` (**distinto** al de `Base_Canales_Alternos.csv**, que usa `,`) — Encoding: UTF-8 con BOM. Filas de datos: 1,542. El header trae un `;` sobrante al final (`...CATEGORIA;`) que no genera columna extra si se lee bien.

Como esta tabla **ya está cargada y confirmada en Fabric** (la usa el flujo de Seguros — ver `Seguros/esquemas.md` y el aviso en `Seguros/datos_prueba_fabric.py`), lo correcto es reusar el esquema real en vez de re-inferirlo del CSV. Comparé ambos y coinciden, con una excepción importante:

| Columna original (CSV) | Columna real en Fabric | Tipo real confirmado en Fabric | Longitud máx. observada en este CSV | Notas |
|---|---|---|---|---|
| `CODIGOEMPLEADO` | `CODIGOEMPLEADO` | `int` | 5 | Rango 313–38,170. 93 filas vacías. |
| `USUARIORED` | `USUARIORED` | `string` | 12 | 149 vacías. |
| `USUARIOABANKS` | `USUARIOABANKS` | `string` | 7 | 172 vacías. |
| `USUARIOABANKSSEGUROS` | `USUARIOABANKSSEGUROS` | `string` | 7 | 177 vacías. |
| `USUARIORED_2` | `USUARIORED_2` | `string` | 12 | 149 vacías. |
| `USUARIOT24` | `USUARIOT24` | `string` | 8 | 93 vacías. |
| `NOMBRE COMPLETO` | `NOMBRE_COMPLETO` | `string` | 41 | El espacio se vuelve `_` al limpiar el nombre de columna. |
| `PUESTO` | `PUESTO` | `string` | 55 | |
| `CODIGODELJEFEINMEDIATO` | `CODIGODELJEFEINMEDIATO` | `int` | 5 | Rango 1–38,036. |
| `CODIGOAGENCIAABANKS` | `CODIGOAGENCIAABANKS` | `int` | 3 | Rango 0–423. |
| `CODIGOAGENCIAT24` | `CODIGOAGENCIAT24` | **`bigint`** | 12 | Rango 110,000,000,000–149,200,000,000 (**no cabe en Int32**). Es la columna que el nodo 2419/2433 usa para completar `COD_AGENCIA`. |
| `NOMBRE AGENCIA` | `NOMBRE_AGENCIA` | `string` | 35 | Espacio → `_`. |
| `ZONA` | `ZONA` | `string` | 15 | |
| `CORREOELECTRONICO INDIVIDUAL` | `CORREOELECTRONICO_INDIVIDUAL` | `string` | 43 | Espacio → `_`. |
| `CODIGO_ASESOR_VASA` | `CODIGO_ASESOR_VASA` | **`string`** ⚠️ | 1 | **En este CSV todos los valores no vacíos son `0`**, por lo que si se infiere solo de este archivo parecería `int`. El esquema real de Fabric ya lo tiene como `string` — probablemente porque en algún momento la data completa trajo códigos alfanuméricos. No la tipear como entera aunque la muestra actual solo tenga ceros. |
| `USUARIO OMNICANAL` | `USUARIO_OMNICANAL` | `string` | 40 | Espacio → `_`; 1,241 vacías (80%). |
| `CANAL` | `CANAL` | `string` | 13 | 4 valores: `AGENCIA`, `BANCA PRIVADA`, `EMPRENDEDOR`, `VENTANILLA`. |
| `FECHA` | `FECHA` | `string` | 10 | Formato `01-05-2026` (`DD-MM-YYYY`), por eso Spark no la infiere como fecha y queda como `string` (a diferencia de la `Fecha` de `Base_Canales_Alternos.csv`, que sí viene en formato ISO). |
| `COMENTARIO` | `COMENTARIO` | `string` | 26 | |
| `CATEGORIA` | `CATEGORIA` | `string` | 2 | 6 valores: `0`, `A`, `B`, `C`, `OP`, `VS`. |

---

## Avisos críticos antes de cargar a Fabric

1. **`NULL` como texto literal, no como vacío real.** En `Base_Canales_Alternos.csv`, las columnas `ID` (824 filas) y `COD_AGENCIA` (1,793 filas) — y también `CLIENTE` (811 filas) — no dejan la celda vacía cuando no hay dato: escriben la palabra `NULL`. Si se carga con el mismo patrón de `codigodecarga.py` (`inferSchema=true` sin más opciones), Spark **no** va a reconocer `"NULL"` como nulo (el `nullValue` por defecto es cadena vacía `""`), así que **`ID` y `COD_AGENCIA` van a quedar como `string`, no como `int`/`bigint`**, rompiendo cualquier comparación numérica o join posterior. Hay que agregar `.option("nullValue", "NULL")` al `spark.read.csv(...)` antes de inferir el schema (o limpiar el CSV primero).
2. **Delimitador distinto entre las dos fuentes.** `Base_Canales_Alternos.csv` usa coma (`,`) y `Maestro_Consolidado.csv` usa punto y coma (`;`). Si se reusa el mismo notebook de carga para ambos, hay que ajustar `.option("sep", ...)` por archivo — no es un solo patrón para toda la rama.
3. **BOM al inicio de ambos archivos.** El primer nombre de columna de cada archivo trae `﻿` pegado (`﻿Fecha` y `﻿CODIGOEMPLEADO`). Esto es exactamente el mismo fenómeno que ya se ve dentro del propio `.knwf` en nodos de otra rama (columnas como `%%65279acc_termid`, donde `65279` es el código decimal del BOM). Hay que pasar el nombre de columna por la misma función `limpiar_columna` de `codigodecarga.py` (que ya lo quita) para no terminar con un nombre de columna "invisible" en Fabric.
4. **`COD_AGENCIA` y `CODIGOAGENCIAT24` no caben en `int` (Int32).** Ambas superan los 2,147,483,647 del rango de Int32 (llegan a ~148,300,000,000), así que deben tipearse como `bigint`/`long` explícitamente si se define el schema a mano — no asumir `int` solo porque "parece un código".
5. **Inconsistencia de texto en `SERVICIO`.** Aparece tanto `"Remitido a canal alterno / digital"` como `"Y. Remitido a canal alterno / digital"` (con el prefijo `"Y. "` de más en algunas filas) — mismo significado, dos representaciones. Si se va a usar esta columna para filtrar/agrupar, conviene normalizarla en el flujo (no en el schema de la tabla).
6. **`Maestro_Consolidado` ya existe en Fabric — no recrear el esquema a mano.** Es la misma tabla que usa el flujo de Seguros (`ARCHIVOS_KNIME.maestro_consolidado`). Antes de definir tipos para esta fuente, correr `dump_esquemas_fabric.py` (ya existe en `Seguros/`) para confirmar que el esquema real no cambió, en vez de inferirlo de nuevo solo con este CSV.
