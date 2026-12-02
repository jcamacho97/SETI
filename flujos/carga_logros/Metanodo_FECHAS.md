# Metanodo FECHAS — rama AGENCIAS (#106)

Documentación de los dos niveles del metanodo que calcula el período de medición. Es el único
punto del flujo con parámetro configurable y de él salen `START_DATE__C`, `END_DATE__C` y
`LAST_REPORT_DATE__C`.

**Fuentes:** `metanodos/CARGA_LOGROS_BI_meta_nodo_fecha.knwf` y sus SVG.

| Nivel | Nodo | SVG |
|---|---|---|
| 1 — `FECHAS` | **#106** (BANCA MAS: #341) | `metanodo_mes_anterior_fecha_pre.svg` |
| 2 — `Mes Anterior` | **#32**, dentro de #106 | `metanodo_mes_anterior_fecha.svg` |

En el lienzo principal, #106 se ve etiquetado **`Cambiar fecha medicion`**, no como "106" ni como
"FECHAS". Los nodos internos se numeran con **dos** almohadillas (`##27`) en el resto de la
documentación.

---

## Nivel 1 — `FECHAS` #106

Cuatro nodos. Recibe la base de productividad y le agrega tres columnas constantes de tipo texto,
tomando los valores de las variables de flujo que produce `Mes Anterior`.

```
entrada ─┬─→ ##32 Mes Anterior ──┐  (variables de flujo)
         └─────────────→ ##99 ←──┘
                          ##99 FECHA_FIN → ##100 FECHA_CORTE → ##101 FECHA_INICIO → salida
```

| Nodo | Tipo | Columna que crea | Variable que usa |
|---|---|---|---|
| `##32` | Mes Anterior (metanodo) | — | produce las tres |
| `##99` | Constant Value Column | `FECHA_FIN` | `FECHA_FIN` |
| `##100` | Constant Value Column | `FECHA_CORTE` | `FECHA_CORTE` |
| `##101` | Constant Value Column | `FECHA_INICIO` | `FECHA_INICIO` |

Las tres se crean como `STRING` con `date-format = dd.MM.yyyy` en el diálogo, pero el valor real
llega de la variable y sale en formato `yyyy-MM-dd HH:mm:ss`.

Aguas abajo, el `Column Renamer #412` las traduce a los nombres de Salesforce:

| Columna | Campo de salida |
|---|---|
| `FECHA_CORTE` | `LAST_REPORT_DATE__C` |
| `FECHA_FIN` | `END_DATE__C` |
| `FECHA_INICIO` | `START_DATE__C` |

---

## Nivel 2 — `Mes Anterior` #32

18 nodos. Toma un parámetro de fecha y deriva las otras dos por dos caminos paralelos.

```
##23 parámetro ─→ ##26 ─┬─→ ##30 → ##29 (−9 días) → ##27 (día "31") → ##32 → ##38 → ##31 ─┐
                        │                                                                 ├─→ ##70
                        └─→ ##35 → ##34 (0 meses)  → ##33 (día "01") → ##36 → ##37 → ##39 ─┘
                                                                                            ↓
                                              salida ←── ##74 ←── ##73 (+ " 00:00:00") ←── ##71
                                                                   (las tres fechas)
```

### El parámetro

| Nodo | Tipo | Configuración |
|---|---|---|
| `##23` | Date&Time Configuration | `parameterName = FECHA_CORTE` · `label = LAST_REPORT_DATE__C` · `date_time_type = LOCAL_DATE` · **`use_default_exec_time = true`** |

`use_default_exec_time = true` es lo que hace que por defecto tome **la fecha de ejecución**. El
valor `2024-01-24` que guarda el diálogo es solo el que quedó grabado; no se usa. Al ser
`LOCAL_DATE` no tiene componente horario.

### Rama de `FECHA_FIN`

| Nodo | Tipo | Qué hace |
|---|---|---|
| `##30` | String to Date&Time | Parsea con `yyyy-MM-dd`, locale `es-HN`, `cancel_on_fail = true` |
| `##29` | Date&Time Shift | **−9 días** |
| `##27` | String Manipulation | `join(substr($FECHA_CORTE$,0,8),"31")` → fuerza el día **31** |
| `##32` | String to Date&Time | Vuelve a parsear con `yyyy-MM-dd` y `cancel_on_fail = true` |
| `##38` | Column Renamer | `FECHA_CORTE` → `FECHA_FIN` |
| `##31` | Table Row to Variable | La convierte en variable de flujo |

### Rama de `FECHA_INICIO`

| Nodo | Tipo | Qué hace |
|---|---|---|
| `##35` | String to Date&Time | Igual que `##30` |
| `##34` | Date&Time Shift | **0 meses** — no hace nada |
| `##33` | String Manipulation | `join(substr($FECHA_CORTE$,0,8),"01")` → fuerza el día **01** |
| `##36` | String to Date&Time | Vuelve a parsear |
| `##37` | Column Renamer | `FECHA_CORTE` → `FECHA_INICIO` |
| `##39` | Table Row to Variable | La convierte en variable de flujo |

### Cierre

| Nodo | Tipo | Qué hace |
|---|---|---|
| `##70` | Merge Variables | Junta las dos ramas |
| `##71` | Variable to Table Row | Pasa a tabla **las tres** variables: `FECHA_FIN`, `FECHA_CORTE`, `FECHA_INICIO` (lista de inclusión explícita) |
| `##73` | String Manipulation (Multi Column) | `join($$CURRENTCOLUMN$$, " ", "00:00:00")` sobre **las tres** columnas |
| `##74` | Table Row to Variable | Las devuelve como variables al metanodo padre |

`FECHA_CORTE` no se queda fuera del cierre: `##71` y `##73` la incluyen explícitamente en su lista
de columnas, y por eso sale con el sufijo horario igual que las otras dos.

---

## Ejemplo con la corrida real

`Insumos/2026.08.11 CARGA_LOGROS_BI PRD.xlsx`, ejecutado el **2026-08-11**:

| Paso | Valor |
|---|---|
| `FECHA_CORTE` = fecha de ejecución | `2026-08-11` |
| `−9 días` (`##29`) | `2026-08-02` |
| Día forzado a 31 (`##27`) | `2026-08-31` |
| Día forzado a 01 (`##33`) | `2026-08-01` |
| Sufijo horario (`##73`) | `... 00:00:00` |

Y en la salida real:

```
START_DATE__C        2026-08-01 00:00:00
END_DATE__C          2026-08-31 00:00:00
LAST_REPORT_DATE__C  2026-08-11 00:00:00
```

Coincide exacto. La implementación del notebook reproduce esto en tres líneas, sin recrear los
18 nodos.

---

## Lo que hay que preguntar

Las dos primeras son las preguntas bloqueantes 1 y 2 de
[preguntasfuncionales.md](preguntasfuncionales.md).

**El día 31 es literal.** `##27` concatena el texto `"31"`, no calcula el último día del mes. En
abril, junio, septiembre, noviembre y febrero produce una fecha inexistente, y `##32` tiene
`cancel_on_fail = true`, así que debería fallar. La corrida de referencia es de agosto, un mes de
31 días, por eso nunca se vio.

**El desplazamiento de −9 días solo se aplica a `FECHA_FIN`.** Y hay un detalle que refuerza la
sospecha: `##34`, en la rama de `FECHA_INICIO`, **es un Date&Time Shift configurado en 0 meses**.
Es un nodo que existe para desplazar y está puesto en cero. Alguien lo colocó ahí con una
intención y quedó neutralizado. Si `FECHA_INICIO` debía moverse al mes anterior, ese es el nodo
que hay que corregir.

**Dos nodos están deprecados en KNIME**, según muestran los SVG: `Date&Time Shift (deprecated)` y
`Constant Value Column (deprecated)`. No afecta el resultado hoy, pero es un argumento más para
migrar: en una versión futura de KNIME este metanodo puede dejar de abrir.

---

## Sobre BANCA MAS

`FECHAS #341` y su `Mes Anterior` son **idénticos** a los de AGENCIAS: mismos 18 nodos, misma
configuración, mismos valores. Los SVG `_bca_mas` y `_pre_banca_mas` lo confirman. Cuando se
migre esa rama, esta parte se reutiliza sin cambios.
