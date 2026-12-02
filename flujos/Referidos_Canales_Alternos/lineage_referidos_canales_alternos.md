# Lineage / orden de nodos — Referidos Canales Alternos

Archivos fuente analizados: `Referidos_Canales_Alternos\Referidos_Canales_Alternos.knwf` (grafo `workflow.knime` + `settings.xml` de cada nodo).

> Nota metodológica: a diferencia del lineage de Seguros (extraído solo del SVG visual), aquí **sí se pudo abrir el `.knwf`** — es un zip con el proyecto KNIME completo — y leer la configuración real de cada nodo (reglas, joins, renombres, fórmulas). El `Referidos_Canales_Alternos.svg` no aportó nada porque el texto de las etiquetas está vectorizado (paths), no como `<text>` extraíble.
>
> Aviso: las rutas de archivo (`DataURL`/`filename`) que trae el workflow apuntan a `C:\Users\lflores\Desktop\Rutas2020\...`, que no existen en este equipo. Habrá que remapearlas a los insumos reales antes de ejecutar. Además, los archivos `Usuarios Interbanca.csv`, `Base Resumen Nota Migracion Canales Alternos Julio 2026.xlsx`, `Migraciones Canales Alternos 08 Julio 2026.xlsx` y `Listado de agencias - INXU.xlsx` que están en la carpeta **no aparecen referenciados por ningún nodo** de este snapshot del flujo — parecen insumos de una fase posterior (validación/migraciones) aún no integrada al `.knwf`, o para cruces manuales fuera de KNIME. Confirmar con el negocio antes de asumir que ya están conectados.

## Salidas objetivo

| Salida | Nodo | Archivo de salida | Contenido |
|---|---:|---|---|
| Migración Canales Alternos (deduplicada) | 2424 | `Salida Migracion Canales Alernos.csv` | Base de referidos por canal alterno, ya limpia y con agencia T24 completada. |
| Migración Canales Alternos (pre-dedup) | 2523 | `Salida Migracion Canales Alternos antes de eliminar duplicados.csv` | Mismo insumo pero antes de agrupar por `Concatenate` (para auditar duplicados). |
| Mix Retiros ATM vs Ventanilla | 2457 | `Salida Mix Retiros ATM Vrs Ventanilla.csv` | Comparativo de transacciones por agencia: cajero automático vs. ventanilla. |

---

## Rama A — Migración Canales Alternos (salidas 2424 y 2523)

### Fuentes

| Nodo | Tipo | Insumo | Anotación en KNIME |
|---:|---|---|---|
| 2417 | File Reader | `Base Referidos canales alternos.csv` | "Base Canales Alternos" |
| 2590 | XLS Reader (deprecated) | `Maestro Consolidado.xlsx` (hoja "Maestro Consolidado BI 1.0 Marz") | "Maestro Empleados" |

### Camino principal

| Orden | Nodo | Tipo | Detalle de configuración |
|---:|---:|---|---|
| 1 | 2417 | File Reader — Base Canales Alternos | Insumo principal (columnas: Fecha, TICKET, CLIENTE, ID, COD_AGENCIA, AGENCIA, SERVICIO, AREA, USUARIO, EDECAN, Cantidad_Interbanca, Cantidad_sara, Cantidad_Gesiones_en_Linea, SUMATORIA, VALIDACION). |
| 2 | 2590 | XLS Reader (deprecated) — Maestro Empleados | Lee `Maestro Consolidado.xlsx` (CODIGOEMPLEADO, USUARIORED, ..., CODIGOAGENCIAT24, etc.). |
| 3 | 2422 | String Manipulation | `lowerCase($USUARIORED$)`, reemplaza la columna `USUARIORED` (normaliza el usuario del maestro antes de cruzar). |
| 4 | 2419 | Joiner (deprecated) | Left outer join: izquierda = 2417 (`USUARIO`), derecha = 2422 (`USUARIORED` en minúsculas). Agrega del maestro solo `CODIGOEMPLEADO` y `CODIGOAGENCIAT24`. |
| 5 | 2517 | Column Aggregator | Concatena `Fecha` + `CLIENTE` en una columna nueva `Concatenate` (llave de deduplicación). |
| 6 | 2518 | GroupBy | Agrupa por `Concatenate` → colapsa duplicados (mismo cliente + misma fecha). |
| 7 | 2433 | Rule Engine | `MISSING $COD_AGENCIA$ => $CODIGOAGENCIAT24$` ; `TRUE => $COD_AGENCIA$`. Reemplaza `COD_AGENCIA`: si viene vacío, lo rellena con el código de agencia T24 traído del maestro. |
| 8 | 2434 | Column Filter | Enforce Exclusion: descarta `Concatenate` y `CODIGOAGENCIAT24` (ya cumplieron su función de dedupe/relleno). |
| 9 | 2420 | Column Resorter | Orden final: Fecha, TICKET, CLIENTE, ID, AGENCIA, SERVICIO, AREA, USUARIO, EDECAN, CODIGOEMPLEADO, Cantidad_Interbanca, Cantidad_sara, Cantidad_Gesiones_en_Linea, SUMATORIA, COD_AGENCIA, VALIDACION. |
| 10 | 2424 | CSV Writer | Escribe `Salida Migracion Canales Alernos.csv`. |

### Salida alterna (pre-deduplicación)

| Orden | Nodo | Tipo | Detalle |
|---:|---:|---|---|
| 5b | 2517 → 2523 | CSV Writer | El mismo resultado del Column Aggregator (2517), **antes** de pasar por GroupBy/Rule Engine/Filter/Resorter, se escribe directo a `Salida Migracion Canales Alternos antes de eliminar duplicados.csv`. Sirve para comparar qué filas se colapsaron en el dedupe. |

---

## Rama B — Mix Retiros ATM vs Ventanilla (salida 2457)

Esta rama junta dos sub-flujos (transacciones de ATM por terminal, y retiros de ventanilla por agencia) y los cruza por código de agencia T24.

### Sub-rama B1: transacciones de ATM mapeadas a agencia T24

| Orden | Nodo | Tipo | Detalle de configuración |
|---:|---:|---|---|
| B1-1 | 2442 | File Reader — Trnx ATM | Lee `Base Transacciones ATM.csv`. |
| B1-2 | 2444 | String Manipulation | `strip($acc_termid$)`, reemplaza `Acc_termid` (limpia espacios del identificador de terminal). |
| B1-3 | 2441 | File Reader — Listado Agn ATM | Lee `Listado de agencias - ATM.csv` (contiene `acc_termid`, "Nombre maestro canales...", "Código T24"). |
| B1-4 | 2443 | Joiner (deprecated) | Left outer join: izquierda = 2444 (`Acc_termid`), derecha = 2441 (`acc_termid`). Agrega "Nombre maestro canales (nombre que debe estar en el reporte" y "Código T24". |
| B1-5 | 2445 | Rule-based Row Filter | `MISSING $Código T24$ => TRUE` (con `include=false`) → descarta las filas de terminales que no lograron mapearse a un código de agencia T24. |
| B1-6 | 2446 | GroupBy | Agrupa por `Código T24` (colapsa todas las transacciones de los terminales de una misma agencia; `registros` = conteo de transacciones). |
| B1-7 | 2450 | Column Filter | Conserva: `Código T24`, `acc_termid`, `terminal_location`, `registros`, `Nombre Agencia`. |
| B1-8 | 2452 | Column Rename | `Código T24→COD_AGENCIA_ATM`, `registros→Cantidad_Trnx_ATM`, `acc_termid→COD_ATM`, `terminal_location→Nombre_Cajero`, `Nombre maestro canales...→Nombre_Agencia`. |

### Sub-rama B2: retiros de ventanilla por agencia

| Orden | Nodo | Tipo | Detalle de configuración |
|---:|---:|---|---|
| B2-1 | 2447 | File Reader — Retiros Agencia | Lee `Base Retiros Agencias.csv`. |
| B2-2 | 2448 | GroupBy | Agrupa por `CODIGO_AGENCIA` (colapsa los retiros de cada agencia). |
| B2-3 | 2449 | Column Filter | Conserva: `CODIGO_AGENCIA`, `ACCOUNT_1` (conteo/monto de retiros). |
| B2-4 | 2451 | Column Rename | `CODIGO_AGENCIA→COD_AGENCIA_CAJA`, `ACCOUNT_1→Cantidad_Trnx_Caja`. |

### Cruce y cálculo final

| Orden | Nodo | Tipo | Detalle de configuración |
|---:|---:|---|---|
| C1 | 2453 | Joiner (deprecated) | Left outer join: izquierda = 2452 (`COD_AGENCIA_ATM`), derecha = 2451 (`COD_AGENCIA_CAJA`). Trae `Numero_Trnx_Caja`→(ver renombre previo `Cantidad_Trnx_Caja`); conserva todas las columnas de ambos lados. |
| C2 | 2454 | Math Formula | `Total_Trnx = $Cantidad_Trnx_ATM$ + $Cantidad_Trnx_Caja$`. |
| C3 | 2455 | Math Formula | `Porcentaje_Trnx ATM = $Cantidad_Trnx_ATM$ / $Total_Trnx$`. |
| C4 | 2456 | Column Resorter | Orden final: COD_ATM, Nombre_Cajero, COD_AGENCIA_ATM, Nombre_Agencia, Cantidad_Trnx_ATM, Cantidad_Trnx_Caja, Total_Trnx, Porcentaje_Trnx ATM. |
| C5 | 2457 | CSV Writer | Escribe `Salida Mix Retiros ATM Vrs Ventanilla.csv`. |

---

## Diagrama textual simplificado

```text
RAMA A — Migración Canales Alternos
File Reader Base Canales Alternos (2417)
        \
         -> Joiner 2419 (USUARIO = usuariored en minúsculas)
        /                                      \
XLS Reader Maestro Empleados (2590)             -> Column Aggregator 2517 (Fecha+CLIENTE -> Concatenate)
 -> String Manipulation 2422 (lowerCase)/                    |                        \
                                                              v                         v
                                                     GroupBy 2518 (dedupe)      CSV Writer 2523
                                                              |                  (antes de eliminar duplicados)
                                                              v
                                                     Rule Engine 2433 (rellena COD_AGENCIA)
                                                              v
                                                     Column Filter 2434 (quita Concatenate/CODIGOAGENCIAT24)
                                                              v
                                                     Column Resorter 2420
                                                              v
                                                     CSV Writer 2424 (Salida Migracion Canales Alernos)


RAMA B — Mix Retiros ATM vs Ventanilla
File Reader Trnx ATM (2442)
 -> String Manipulation 2444 (strip acc_termid)
        \
         -> Joiner 2443 (Acc_termid = acc_termid)
        /                                    -> Rule-based Row Filter 2445 (descarta sin Código T24)
File Reader Listado Agn ATM (2441)                    -> GroupBy 2446 (agrupa por Código T24)
                                                       -> Column Filter 2450
                                                       -> Column Rename 2452 (-> COD_AGENCIA_ATM, Cantidad_Trnx_ATM, ...)
                                                                  \
                                                                   -> Joiner 2453 (COD_AGENCIA_ATM = COD_AGENCIA_CAJA)
                                                                  /                 -> Math Formula 2454 (Total_Trnx)
File Reader Retiros Agencia (2447)                                                 -> Math Formula 2455 (Porcentaje_Trnx ATM)
 -> GroupBy 2448 (agrupa por CODIGO_AGENCIA)                                       -> Column Resorter 2456
 -> Column Filter 2449                                                             -> CSV Writer 2457 (Salida Mix Retiros ATM Vrs Ventanilla)
 -> Column Rename 2451 (-> COD_AGENCIA_CAJA, Cantidad_Trnx_Caja) --/
```

## Observaciones críticas para el desarrollo

- Las rutas `DataURL`/`filename` embebidas en el workflow apuntan al equipo de `lflores` (`Rutas2020\Entradas` / `Rutas2020\Salidas`); hay que remapearlas a las rutas reales del ambiente donde se construya la réplica (probablemente dentro de `Referidos_Canales_Alternos\datos\` siguiendo el patrón de la carpeta `Seguros`).
- El `Rule Engine` 2433 depende de que el join 2419 haya traído `CODIGOAGENCIAT24` del maestro de empleados — si ese join falla o cambia de llave, el relleno de `COD_AGENCIA` se rompe silenciosamente (la regla solo actúa `MISSING`, no valida consistencia).
- El `Rule-based Row Filter` 2445 descarta silenciosamente los terminales ATM sin código T24 mapeado — antes de replicar, confirmar con negocio si esas filas deben excluirse o reportarse aparte (podrían ser cajeros nuevos sin dar de alta en el listado de agencias).
- El join 2453 es `LeftOuterJoin` con la rama ATM como izquierda: agencias con retiros de ventanilla pero sin transacciones ATM **no aparecerán** en la salida final. Si el reporte requiere universo completo de agencias, evaluar cambiar a Full Outer Join.
- Todos los nodos son versiones *(deprecated)* de KNIME (Joiner, Column Rename, XLS Reader). Al reconstruir en un entorno más nuevo, conviene migrarlos a sus versiones actuales (Joiner moderno, Column Rename (Regex/Manual), Excel Reader) validando que el comportamiento de columnas/llaves se mantenga igual.
- Confirmar el propósito real de `Usuarios Interbanca.csv`, `Listado de agencias - INXU.xlsx`, y los dos Excel de "Migraciones/Resumen" de julio 2026: no están conectados en este `.knwf`, por lo que probablemente correspondan a un cruce adicional (agencias INXU / usuarios Interbanca) que aún falta modelar como nodos nuevos.
