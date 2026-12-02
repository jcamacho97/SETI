# Documentación profunda y legible - Workflow KNIME: Refinanciamiento

Nivel: lógica completa por nodo, reglas, joins, filtros, transformaciones y pseudocódigo funcional.
Fuentes analizadas: `Refinanciamiento (1).knwf`, `Refinanciamiento.svg` y
`Documentacion_Profunda_Legible_KNIME_Refinanciamiento_LOGICA_COMPLETA.pdf`.

Cuando el PDF y el `settings.xml` del `.knwf` difieren, manda el `.knwf`: todo lo que está
aquí se leyó directamente del XML de cada nodo.

| Atributo | Valor |
|---|---|
| Autor original | lflores |
| Fecha creación | 2023-06-19 08:47:20 -0600 |
| Última edición | HN18757 - 2026-07-13 09:16:36 -0600 |
| Nodos | 69 |
| Conexiones | 82 |
| Tipos principales | Rule-based Row Filter (17), Joiner (12), Column Rename (6), Column Filter (5), GroupBy (5), Value Counter (4), Concatenate (4), RowID (4), Rule Engine (4), Math Formula (3), File Reader (3), CSV Writer (1) |

---

## 1. Resumen ejecutivo del workflow

El workflow `Refinanciamiento` cruza los desembolsos de préstamos del mes contra el detalle
de liquidaciones, para calcular cuánto de cada desembolso se fue a pagar deuda existente
con Ficohsa y cuánto quedó como **fondos nuevos** para el cliente.

La mecánica es: se depuran los desembolsos por canal y tipo de préstamo, se acota el detalle
de liquidaciones a esos préstamos, y ese detalle se abre en seis ramas — una por
`CODIGO_TIPO_PAGO` — que se vuelven a pegar a la tabla de desembolsos como seis columnas de
monto. Como un préstamo puede tener varias liquidaciones del mismo tipo, cada enganche va
seguido de un patrón de detección y consolidación de duplicados (Value Counter + RowID +
Joiner + GroupBy con Sum). Al final se colapsa a un registro por préstamo, se rellenan
faltantes con `0.00`, se suma `Pagos Ficohsa`, se resta contra `Monto Lps` para obtener
`Fondos Nuevos Neto` (con piso en cero) y se exporta a CSV.

---

## 2. Fuentes y salidas detectadas

| Nodo | Ruta original en KNIME | Fuente equivalente en `fuentes/` | Cols | Ejecución |
|---:|---|---|---:|---|
| #27 | `C:\Users\lflores\Desktop\Varios\Nuevos Reportes\Reporte Desembolsos\2026\Desembolsos Knime\Base Desembolsos Agencias.csv` | `desembolsos_mes.csv` | 35 | 919 filas |
| #1583 | `C:\Users\lflores\Desktop\Rutas\Refinanciamientos\Base Descripcion Liquidacion Desembolsos.csv` | `base_Liq_desembolsos.csv` | 7 | 55 929 filas |
| #1568 | `C:\Users\lflores\Desktop\Rutas\Refinanciamientos\Matriz Codigos Liquidacion.csv` | `matriz_codigos.csv` | 2 | 17 filas |
| #1594 | `C:\Users\lflores\Desktop\Rutas\Refinanciamientos\Salida Refinanciamientos 2.csv` | (salida) | 33 | 619 filas |

Los tres File Reader usan `,` como delimitador, comillas `"` y `'`, encabezado en la
primera fila, patrón de faltante `?`, separador decimal `.` y `acceptShortLines=true`.

---

## 3. Reglas de negocio y filtros críticos extraídos

### Filtros de depuración de desembolsos

**Nodo #25 - Rule-based Row Filter** (Include = true)

```
$Canal$ IN ("Agencias","Banca Mas","Fico Auto","Proyecto Indura","Banca Privada","CAT") => TRUE
```

**Nodo #26 - Rule-based Row Filter** (Include = **false** → descarta las filas que cumplen)

```
$Tipo Prestamo I$ IN ("Garantias Bancarias") => TRUE
```

**Nodo #42 - Rule-based Row Filter** (Include = **false** → descarta las filas que cumplen)

```
MISSING $Canal$ => TRUE
```

Como `Canal` viene del lado derecho del join #41, descartar los faltantes equivale a dejar
solo las liquidaciones que cruzaron contra un desembolso del mes.

### Filtros por tipo de pago (Include = true en los seis)

| Nodo | Regla |
|---:|---|
| #43 | `$CODIGO_TIPO_PAGO$ = 8 => TRUE` |
| #44 | `$CODIGO_TIPO_PAGO$ = 158 => TRUE` |
| #45 | `$CODIGO_TIPO_PAGO$ = 9 => TRUE` |
| #47 | `$CODIGO_TIPO_PAGO$ = 3 => TRUE` |
| #48 | `$CODIGO_TIPO_PAGO$ = 202 => TRUE` |
| #52 | `$CODIGO_TIPO_PAGO$ = 170 => TRUE` |

### Filtros de duplicados

Ocho nodos con la misma regla `$count$=1=>TRUE`, lo que cambia es el flag `Include`:

| Nodo | Include | Se queda con |
|---:|---|---|
| #1570 | true | filas únicas |
| #61 | false | filas repetidas |
| #1590 | true | filas únicas |
| #1595 | false | filas repetidas |
| #81 | true | filas únicas |
| #78 | false | filas repetidas |
| #1575 | true | filas únicas |
| #90 | false | filas repetidas |

### Rule Engine

**Nodo #1572** - reemplaza `VALOR_PAGO_TC_FICOHSA`

```
MISSING $VALOR_PAGO_TC_FICOHSA$ => 0.00
TRUE => $VALOR_PAGO_TC_FICOHSA$
```

**Nodo #1567** - reemplaza `PAGO_PTAMO_LPS`

```
MISSING $PAGO_PTAMO_LPS$ => 0.00
TRUE => $PAGO_PTAMO_LPS$
```

**Nodo #1581** - reemplaza `Pago Ptmo Dolares Lps`

```
MISSING $Pago Ptmo Dolares Lps$ => 0.00
TRUE => $Pago Ptmo Dolares Lps$
```

**Nodo #2372** - reemplaza `Fondos Nuevos Neto`

```
$Fondos Nuevos Neto$ < 0 => 0.00
TRUE => $Fondos Nuevos Neto$
```

### Math Formula

| Nodo | Columna resultante | Expresión |
|---:|---|---|
| #95 | `Pago Ptmo Dolares Lps` | `$PAGO_PTAMO_USD$ * 26.4491` |
| #1599 | `Pagos Ficohsa` | `$PAGO_PTAMO_LPS$ + $Pago Ptmo Dolares Lps$ + $VALOR_PAGO_TC_FICOHSA$` |
| #100 | `Fondos Nuevos Neto` | `$Monto Lps$ - $Pagos Ficohsa$` |

Los tres tienen `append_column = false` y `convert_to_int = false`. El campo
`replaced_column` del nodo #100 quedó guardado como `" Fondos Nuevos Neto"` con un espacio
al inicio; el conteo de columnas (45 antes y después del nodo #2372) confirma que KNIME lo
resolvió como `Fondos Nuevos Neto`, que es el nombre que aparece en el Column Filter #102.

### Conversión de fecha

**Nodo #40 - String to Date/Time (legacy)**

```
selected-column     = FECHA_APERTURA
new-column-name     = FECHA_APERTURA_time
replace-time-column = false
date-format         = yyyyy-MM-dd
cancel-on-fail      = true
max-fail-number     = 100
```

`FECHA_APERTURA_time` solo se usa como columna de agrupación intermedia; el Column Filter
final la descarta.

---

## 4. Detalle nodo por nodo

### 4.1. Lectura de fuentes

**#27 File Reader → `desembolsos_mes`** (35 columnas)

| Columna | Tipo KNIME |
|---|---|
| AGENCIA | String |
| CODIGO_AGENCIA | Int |
| CODIGO_SUB_APLICACION | Int |
| PRESTAMO | Int |
| Numero Prestamo | String |
| DESC_MONEDA | String |
| Tipo Prestamo I | String |
| Tipo de Prestamo II | String |
| NOMBRE_CLIENTE | String |
| FECHA_APERTURA | String |
| VENCIMIENTO | String |
| TASA_TOTAL | Double |
| MONTO_INICIAL | Double |
| Monto Lps | Double |
| CODIGO_EJECUTIVO | String |
| OFICIAL_CREDITO | String |
| Canal | String |
| AGENCIA_ORIGEN_PRESTAMO | Int |
| NOMBRE_AGENCIA | String |
| CODIGO_TIPO_CREDITO | Int |
| NOMBRE_TIPO_CREDITO | String |
| CODIGO_TIPO_GARANTIA | Int |
| NOMBRE_GARANTIA | String |
| Cod. Opi | Int |
| Nombre Empresa Opi | String |
| CODIGO_TIPO_PRESTAMO | Int |
| Descripcion Tipo Prestamo | String |
| Sub - Zona | String |
| CODIGO_CLIENTE | Int |
| SEGMENTO | String |
| IDENTIDAD | String |
| Genero | String |
| Target | Int |
| Cod. Agn- T24 | Double |
| Cod. Empleado | Int |

> `Numero Prestamo` es **String** (formato `agencia-subaplicacion-prestamo`, ej. `1-403-462501`)
> y es la llave de todo el flujo. `IDENTIDAD` también es String.

**#1583 File Reader → `base_Liq_desembolsos`** (7 columnas)

| Columna | Tipo KNIME |
|---|---|
| FECHA_VALIDA (llega con BOM: `%%65279FECHA_VALIDA`) | String |
| COD_AGE | Int |
| COD_SUB | Int |
| NUM_PRE | Int |
| CODIGO_LLAVE_PRESTAMO | String |
| CODIGO_TIPO_PAGO | Int |
| VALOR_PAGO | Double |

**#1568 File Reader → `matriz_codigos`** (2 columnas: `Codigo` Int, `DESCRIPCION` String)

Contenido completo de la matriz:

| Codigo | DESCRIPCION | ¿Usado por el flujo? |
|---:|---|---|
| 8 | DES. CH. CAJA PAGO T/C FICOHSA | sí → `VALOR_PAGO_TC_FICOHSA` |
| 158 | DESEMB CH DE CAJA A TERCEROS | sí → `CHEQUE_CAJA_TERCEROS` |
| 77 | DESEMB EN DOLARES CH. EN DOLAR | no |
| 9 | DESEMBOLSO MANUAL BCC/BCA | sí → `CREDITO_CUENTA_LPS` |
| 202 | DESEMBOLSO MANUAL BCC/BCA $ | sí → `CREDITO_CUENTA_USD` |
| 3 | DESEMBOLSO INTERNO PAGO PR, DD | sí → `PAGO_PTAMO_LPS` |
| 170 | DESEMBOLSO INTERNO PAGO PR, DD $ | sí → `PAGO_PTAMO_USD` |
| 104 | DES. COMPRA ACTIVO EVENTUAL L | no |
| 164 | DES. COMPRA ACTIVO EVENTUAL $ | no |
| 86 | DES. REVERSION DEUDORES VARI L | no |
| 165 | DES. REVERSION DEUDORES VARI $ | no |
| 112 | DES. POR COBRO GTOS LEGALES L | no |
| 167 | DES. POR COBRO GTOS LEGALES $ | no |
| 144 | DESEMBOLSO CON TRANSF A BCH L | no |
| 147 | DESEMBOLSO CON TRANSF A BCH $ | no |
| 66 | DESEMBOLSO PTMO FIDEICOMISO L | no |
| 230 | DESEMBOLSO PTMO FIDEICOMISO $ | no |

### 4.2. Joins

Los doce Joiner son `LeftOuterJoin`, `compositionMode = MatchAll`,
`duplicateHandling = AppendSuffixAutomatic` con sufijo `(*)`, `rmLeftJoinCols = false` y
`rmRightJoinCols = true` (la llave del lado derecho se elimina del resultado).

| Nodo | Tabla izquierda | Llave izq. | Tabla derecha | Llave der. | Columnas que trae del lado derecho |
|---:|---|---|---|---|---|
| #1593 | #1583 liquidaciones | `CODIGO_TIPO_PAGO` | #1568 matriz | `Codigo` | `DESCRIPCION` (ver nota) |
| #41 | #1593 | `CODIGO_LLAVE_PRESTAMO` | #40 desembolsos | `Numero Prestamo` | todas (`rightIncludeAll=true`) |
| #1592 | #40 desembolsos | `Numero Prestamo` | #46 | `CODIGO_LLAVE_PRESTAMO` | `VALOR_PAGO_TC_FICOHSA` |
| #1598 | #1592 | `Numero Prestamo` | #1597 | `Repetidos` | `count` |
| #56 | #66 | `Numero Prestamo` | #49 | `CODIGO_LLAVE_PRESTAMO` | `CHEQUE_CAJA_TERCEROS` |
| #1580 | #56 | `Numero Prestamo` | #1578 | `Repetidos` | `count` |
| #1596 | #1571 | `Numero Prestamo` | #50 | `CODIGO_LLAVE_PRESTAMO` | `CREDITO_CUENTA_LPS` |
| #1589 | #1596 | `Numero Prestamo` | #1586 | `Repetidos` | `count` |
| #1576 | #1584 | `Numero Prestamo` | #51 | `CODIGO_LLAVE_PRESTAMO` | `PAGO_PTAMO_LPS` |
| #1569 | #1576 | `Numero Prestamo` | #1573 | `CODIGO_LLAVE_PRESTAMO` | `CREDITO_CUENTA_USD` |
| #88 | #1569 | `Numero Prestamo` | #1588 | `Repetidos` | `count` |
| #94 | #1574 | `Numero Prestamo` | #54 | `CODIGO_LLAVE_PRESTAMO` | `PAGO_PTAMO_USD` |

> **Nota sobre `DESCRIPCION` y la matriz de códigos.** `DESCRIPCION` solo existe en tres
> nodos: #1568 (la lee), #1593 (la pega) y #41 (la arrastra). Las seis ramas de tipo de pago
> pasan a la cadena principal únicamente `CODIGO_LLAVE_PRESTAMO` y la columna de monto
> renombrada, así que `DESCRIPCION` muere en el nodo #42 y no está entre las 33 columnas de
> salida. **La matriz de códigos no influye en ningún número del reporte**; lo que decide qué
> se captura son los seis filtros con el código escrito a mano (#43, #44, #45, #47, #48, #52).

### 4.3. Column Rename

Los seis renombran la misma columna `VALOR_PAGO`, sin cambiar el tipo (`new_column_type = 0`):

| Nodo | Nuevo nombre |
|---:|---|
| #46 | `VALOR_PAGO_TC_FICOHSA` |
| #49 | `CHEQUE_CAJA_TERCEROS` |
| #50 | `CREDITO_CUENTA_LPS` |
| #51 | `PAGO_PTAMO_LPS` |
| #1573 | `CREDITO_CUENTA_USD` |
| #54 | `PAGO_PTAMO_USD` |

### 4.4. Value Counter + RowID

Los cuatro Value Counter (#57, #87, #1577, #1587) cuentan sobre `columnName = Numero Prestamo`.
Producen una tabla de una sola columna `count`, con el valor contado como RowID.

Los cuatro RowID (#1578, #1586, #1588, #1597) tienen la misma configuración:

```
replaceRowKey             = true
appendRowKeyCol           = true
newColumnName4RowKeyValues = Repetidos
removeRowKeyCol           = false
ensureUniqueness          = false
```

Es decir, materializan el RowID (el valor de `Numero Prestamo`) en una columna llamada
`Repetidos`, para poder volver a unirla con el flujo principal.

### 4.5. GroupBy de consolidación

Cuatro GroupBy con `columnNamePolicy = Keep original name(s)`, `retainOrder = false`,
`inclMissingVals = false` y método `Sum_V2.5.2`. Agrupan por **todas** las columnas del
flujo excepto la columna de monto que suman (`count` incluida en el agrupamiento).

| Nodo | Columna que suma | Agrupa por | Filas de entrada → salida |
|---:|---|---:|---|
| #1579 | `VALOR_PAGO_TC_FICOHSA` | 34 columnas | 2 → 1 |
| #1582 | `CHEQUE_CAJA_TERCEROS` | 35 columnas | 23 → 8 |
| #1585 | `CREDITO_CUENTA_LPS` | 36 columnas | 228 → 96 |
| #93 | `CREDITO_CUENTA_USD` | 38 columnas | 7 → 7 |

### 4.6. GroupBy final #2049

```
grouByColumns = [ Numero Prestamo ]
```

Las 41 columnas restantes se agregan con `First` e `inclMissingVals = true` (es decir, se
toma el valor de la primera fila del grupo, aunque sea nulo), **salvo**
`FECHA_APERTURA_time`, que usa `Mean date` con `inclMissingVals = false`.

`columnNamePolicy = Keep original name(s)`, `retainOrder = false`.

Entra con 623 filas y sale con 619: colapsa los cuatro duplicados que dejó el nodo #1576.

### 4.7. Concatenate

Los cuatro (#92, #1591, #1600, #1601) con la misma configuración:

```
fail_on_duplicates      = false
append_suffix           = true   (suffix = _dup)
intersection_of_columns = false
```

Orden de entrada: puerto 1 = rama de repetidos consolidados, puerto 2 = rama de únicos.

### 4.8. Column Filter

Los cinco están en modo `EnforceExclusion`, así que lo que manda es la lista de exclusión.

| Nodo | Excluye |
|---:|---|
| #66 | `count`, `Sum(VALOR_PAGO_TC_FICOHSA)` |
| #1571 | `count`, `Sum(VALOR_PAGO_TC_FICOHSA)` |
| #1584 | `count`, `Sum(VALOR_PAGO_TC_FICOHSA)` |
| #1574 | `count`, `Sum(VALOR_PAGO_TC_FICOHSA)` |
| #102 | `Tipo Prestamo I`, `Cod. Opi`, `Nombre Empresa Opi`, `CODIGO_TIPO_PRESTAMO`, `Descripcion Tipo Prestamo`, `SEGMENTO`, `IDENTIDAD`, `Genero`, `FECHA_APERTURA_time`, `Target`, `Cod. Agn- T24`, `Cod. Empleado` |

`Sum(VALOR_PAGO_TC_FICOHSA)` es un residuo de una configuración anterior del GroupBy
(cuando la política de nombres no era "Keep original"); hoy esa columna ya no existe y la
exclusión no tiene efecto. La exclusión que sí importa en los cuatro primeros es `count`.

### 4.9. CSV Writer #1594

```
filename            = C:\Users\lflores\Desktop\Rutas\Refinanciamientos\Salida Refinanciamientos 2.csv
colSeparator        = ,
quoteBegin/quoteEnd = "
quoteMode           = STRINGS
writeColHeader      = true
writeRowHeader      = false
decimalSeparator    = .
fileOverwritePolicy = Overwrite
gzip                = false
```

---

## 5. Pseudocódigo funcional de punta a punta

```text
desembolsos = leer(desembolsos_mes)                                   # 919
desembolsos = desembolsos[ Canal in CANALES_INCLUIDOS ]               # 621   (#25)
desembolsos = desembolsos[ Tipo Prestamo I != "Garantias Bancarias" ] # 619   (#26)
desembolsos["FECHA_APERTURA_time"] = a_fecha(FECHA_APERTURA)          #       (#40)

liq = leer(base_Liq_desembolsos)                                      # 55929
liq = left_join(liq, matriz_codigos, CODIGO_TIPO_PAGO = Codigo)[+DESCRIPCION]  # (#1593)

liq = left_join(liq, desembolsos, CODIGO_LLAVE_PRESTAMO = Numero Prestamo)     # (#41)
liq = liq[ Canal is not null ]                                        # 1186  (#42)

para (codigo, nombre_columna) en [
        (8,   VALOR_PAGO_TC_FICOHSA),
        (158, CHEQUE_CAJA_TERCEROS),
        (9,   CREDITO_CUENTA_LPS),
        (3,   PAGO_PTAMO_LPS),
        (202, CREDITO_CUENTA_USD),
        (170, PAGO_PTAMO_USD) ]:
    rama[nombre_columna] = liq[ CODIGO_TIPO_PAGO == codigo ]
                              .renombrar(VALOR_PAGO -> nombre_columna)

df = desembolsos
df = enganchar(df, rama[VALOR_PAGO_TC_FICOHSA]) ; df = consolidar(df, VALOR_PAGO_TC_FICOHSA)
df = enganchar(df, rama[CHEQUE_CAJA_TERCEROS])  ; df = consolidar(df, CHEQUE_CAJA_TERCEROS)
df = enganchar(df, rama[CREDITO_CUENTA_LPS])    ; df = consolidar(df, CREDITO_CUENTA_LPS)
df = enganchar(df, rama[PAGO_PTAMO_LPS])        # sin consolidar
df = enganchar(df, rama[CREDITO_CUENTA_USD])    ; df = consolidar(df, CREDITO_CUENTA_USD)
df = enganchar(df, rama[PAGO_PTAMO_USD])        # sin consolidar

df = df.agrupar_por(Numero Prestamo).primero(resto de columnas)       # 619   (#2049)

df["Pago Ptmo Dolares Lps"] = PAGO_PTAMO_USD * 26.4491                #       (#95)
df["VALOR_PAGO_TC_FICOHSA"] = coalesce(VALOR_PAGO_TC_FICOHSA, 0.00)   #       (#1572)
df["PAGO_PTAMO_LPS"]        = coalesce(PAGO_PTAMO_LPS, 0.00)          #       (#1567)
df["Pago Ptmo Dolares Lps"] = coalesce(Pago Ptmo Dolares Lps, 0.00)   #       (#1581)
df["Pagos Ficohsa"]         = PAGO_PTAMO_LPS + Pago Ptmo Dolares Lps
                              + VALOR_PAGO_TC_FICOHSA                 #       (#1599)
df["Fondos Nuevos Neto"]    = Monto Lps - Pagos Ficohsa               #       (#100)
df["Fondos Nuevos Neto"]    = max(Fondos Nuevos Neto, 0.00)           #       (#2372)

df = df[ 33 columnas finales ]                                        #       (#102)
escribir_csv(df)                                                      #       (#1594)

donde:
  enganchar(df, rama) =
      left_join(df, rama[[CODIGO_LLAVE_PRESTAMO, monto]],
                df.Numero Prestamo = rama.CODIGO_LLAVE_PRESTAMO)

  consolidar(df, monto) =
      conteo   = contar filas por Numero Prestamo
      unicos   = df[ conteo == 1 ]
      repetidos= df[ conteo != 1 ].agrupar_por(todas menos monto).sumar(monto)
      concatenar(repetidos, unicos)
```

---

## 6. Nodos huérfanos

La carpeta `Rule_based Row Filter (#2266)` existe dentro del `.knwf`, pero solo contiene
`port_1/data.zip`: no tiene `settings.xml` ni aparece en `workflow.knime`. Es la caché de
datos que dejó un nodo borrado. No forma parte del flujo.

Los 69 nodos que sí forman el flujo están todos declarados en `workflow.knime`, unidos por
82 conexiones, y todos tienen su `settings.xml`.
