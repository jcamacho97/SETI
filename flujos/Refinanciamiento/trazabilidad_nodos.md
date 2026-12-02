# Trazabilidad nodo por nodo

Verificación estática: cada uno de los 69 nodos contra `nb_refinanciamiento.ipynb`. No se
ejecuta nada — se compara la configuración leída del `.knwf` contra el código del notebook.

**Resultado: 69 de 69 nodos con su regla implementada. Ninguno sin rastrear.**

---

## Fuentes (3 nodos)

| Nodo | Configuración | Dónde en el notebook |
|---:|---|---|
| 27 | lee 35 columnas | `spark.read.table(TABLA_DESEMBOLSOS)` + `COLS_DESEMBOLSOS` |
| 1583 | lee 7 columnas | `spark.read.table(TABLA_LIQUIDACION)` + `COLS_LIQUIDACION` |
| 1568 | lee 2 columnas | `spark.read.table(TABLA_MATRIZ)` + `COLS_MATRIZ` |

Las 44 columnas declaradas aparecen una por una en el notebook.

## Filtros de depuración (3 nodos)

| Nodo | Regla | Dónde |
|---:|---|---|
| 25 | `$Canal$ IN ("Agencias","Banca Mas","Fico Auto","Proyecto Indura","Banca Privada","CAT")` | `c("Canal").isin(CANALES_INCLUIDOS)` |
| 26 | `$Tipo Prestamo I$ IN ("Garantias Bancarias")` (excluye) | `~c("Tipo Prestamo I").isin(TIPOS_PRESTAMO_EXCLUIDOS)` |
| 42 | `MISSING $Canal$` (excluye) | `c("Canal").isNotNull()` |

## Fecha (1 nodo)

| Nodo | Configuración | Dónde |
|---:|---|---|
| 40 | `FECHA_APERTURA` → `FECHA_APERTURA_time`, formato `yyyyy-MM-dd` | `to_date` con `FORMATOS_FECHA_APERTURA` |

Se prueban dos formatos porque el declarado no coincide con el del csv. Ver `pendientestecnicos.md`.

## Ramas por tipo de pago (6 filtros + 6 renombres)

| Nodo filtro | Regla | Nodo rename | Nuevo nombre |
|---:|---|---:|---|
| 43 | `$CODIGO_TIPO_PAGO$ = 8` | 46 | `VALOR_PAGO_TC_FICOHSA` |
| 44 | `= 158` | 49 | `CHEQUE_CAJA_TERCEROS` |
| 45 | `= 9` | 50 | `CREDITO_CUENTA_LPS` |
| 47 | `= 3` | 51 | `PAGO_PTAMO_LPS` |
| 48 | `= 202` | 1573 | `CREDITO_CUENTA_USD` |
| 52 | `= 170` | 54 | `PAGO_PTAMO_USD` |

Los doce están en la lista `TIPOS_PAGO` y en `rama_tipo_pago()`.

## Joins de enriquecimiento (8 nodos)

| Nodo | Llaves | Dónde |
|---:|---|---|
| 1593 | `CODIGO_TIPO_PAGO = Codigo` | `join(..., on="CODIGO_TIPO_PAGO")` |
| 41 | `CODIGO_LLAVE_PRESTAMO = Numero Prestamo` | `join(..., on="CODIGO_LLAVE_PRESTAMO")` |
| 1592 | `Numero Prestamo = CODIGO_LLAVE_PRESTAMO` | `enganchar(df_40, ...)` |
| 56 | idem | `enganchar(df_66, ...)` |
| 1596 | idem | `enganchar(df_1571, ...)` |
| 1576 | idem | `enganchar(df_1584, ...)` |
| 1569 | idem | `enganchar(df_1576, ...)` |
| 94 | idem | `enganchar(df_1574, ...)` |

Los ocho son `LeftOuterJoin`.

## Patrón de consolidación de duplicados (32 nodos)

Estos 32 nodos son el mismo bloque repetido cuatro veces. En el notebook son la función
`consolidar()`, llamada cuatro veces.

| Nodos | Qué hacen | Línea equivalente |
|---|---|---|
| 57, 87, 1577, 1587 | cuentan filas por `Numero Prestamo` | `groupBy(c(LLAVE)).agg(count(lit(1)).alias("count"))` |
| 1578, 1586, 1588, 1597 | materializan el RowID como columna `Repetidos` | *(sin equivalente — ver nota)* |
| 1598, 1580, 1589, 88 | pegan el `count` de vuelta al flujo | `df.join(conteo, on=LLAVE, how="left")` |
| 1570, 1590, 81, 1575 | `$count$ = 1` → se quedan con los únicos | `filter(c("count") == 1)` |
| 61, 1595, 78, 90 | `$count$ = 1` → se quedan con los repetidos | `filter(c("count") != 1)` |
| 1579, 1582, 1585, 93 | suman la columna de monto agrupando por el resto | `groupBy(...).agg(_sum(c(columna)))` |
| 1601, 1600, 1591, 92 | unen repetidos + únicos | `unionByName(unicos)` |
| 66, 1571, 1584, 1574 | eliminan la columna `count` | `.drop("count")` |

> **Nota sobre los cuatro nodos RowID.** Son los únicos sin equivalente directo en el código,
> y es correcto que no lo tengan: existen solo porque el Value Counter deja el valor contado
> como identificador de fila, y para poder cruzarlo hay que convertirlo en columna. En Spark
> el conteo ya sale como columna y el join usa la llave directo. No se pierde ninguna regla —
> no tienen ninguna.

## Cálculos finales (7 nodos)

| Nodo | Regla / fórmula | Dónde |
|---:|---|---|
| 95 | `$PAGO_PTAMO_USD$ * 26.4491` | `c("PAGO_PTAMO_USD") * lit(TASA_USD_LPS)` |
| 1572 | `MISSING $VALOR_PAGO_TC_FICOHSA$ => 0.00` | `coalesce(c("VALOR_PAGO_TC_FICOHSA"), lit(0.00))` |
| 1567 | `MISSING $PAGO_PTAMO_LPS$ => 0.00` | `coalesce(c("PAGO_PTAMO_LPS"), lit(0.00))` |
| 1581 | `MISSING $Pago Ptmo Dolares Lps$ => 0.00` | `coalesce(c("Pago Ptmo Dolares Lps"), lit(0.00))` |
| 1599 | `$PAGO_PTAMO_LPS$+$Pago Ptmo Dolares Lps$+$VALOR_PAGO_TC_FICOHSA$` | misma suma |
| 100 | `$Monto Lps$-$Pagos Ficohsa$` | misma resta |
| 2372 | `$Fondos Nuevos Neto$ < 0 => 0.00` | `when(c("Fondos Nuevos Neto") < 0, lit(0.00))` |

## Cierre (3 nodos)

| Nodo | Configuración | Dónde |
|---:|---|---|
| 2049 | `First` por `Numero Prestamo` (41 columnas) | `row_number()` sobre ventana con `COLUMNAS_DESEMPATE` |
| 102 | 33 columnas de salida | `COLUMNAS_SALIDA` (las 33, en orden) |
| 1594 | escribe la salida | `saveAsTable` / `MERGE` sobre `TABLA_SALIDA` |

---

## Resumen

| | Nodos |
|---|---:|
| Con regla implementada y verificada | 65 |
| Sin regla que implementar (los RowID) | 4 |
| **Total** | **69** |

## Diferencias deliberadas respecto a lo documentado

Tres, todas documentadas y con su justificación:

1. **Nodo 40** — se prueban dos formatos de fecha en vez del único declarado, porque el
   declarado no parsea el csv real. Ver `pendientestecnicos.md`.
2. **Nodo 2049** — el desempate es un orden canónico por las columnas de monto, no el orden
   físico de la tabla, que Spark no puede reproducir. Ver `pendientestecnicos.md`.
3. **Nodo 1594** — se persiste como tabla Delta con upsert en vez de sobrescribir un csv, para
   seguir el patrón de los otros flujos. Ver `preguntasfuncionales.md` #1.

## Lo que esta verificación no cubre

Es una comprobación de que **el código contiene cada regla**. No verifica que el resultado
numérico sea correcto ni que el notebook corra sin error — eso está en
`laboratorio_refinanciamiento.md`.

Tampoco cubre las dos reglas que **faltan en el proceso original**: los nodos 1576 y 94 no
tienen consolidación de duplicados. No hay nada que implementar ahí; hay algo que decidir.
Ver `preguntasfuncionales.md` #3, 3b y 3c.
