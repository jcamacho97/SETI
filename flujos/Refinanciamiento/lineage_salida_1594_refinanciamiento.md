# Lineage / orden de nodos para construir la salida de Refinanciamiento

Archivos fuente analizados: `Refinanciamiento (1).knwf` (settings.xml de cada nodo) y `Refinanciamiento.svg`.

> A diferencia del lineage de Seguros, este orden **no** se extrajo visualmente: se leyó
> `workflow.knime` (69 nodos, 82 conexiones) y el `settings.xml` de cada nodo dentro del `.knwf`,
> así que las llaves de join, reglas y fórmulas de abajo son las reales del workflow.
> Los conteos de filas/columnas son los de la última ejecución guardada (HN18757, 2026-07-13).

## Salida objetivo

| Salida | Nodo | Tipo / función visible | Detalle |
|---|---:|---|---|
| Archivo final | 1594 | CSV Writer (deprecated) | `C:\Users\lflores\Desktop\Rutas\Refinanciamientos\Salida Refinanciamientos 2.csv`, separador `,`, con encabezado, Overwrite |

Salida = **619 filas x 33 columnas**.

## Fuentes

| Nodo | Archivo original en KNIME | Fuente en `fuentes/` | Filas x Cols |
|---:|---|---|---|
| 27 | `Base Desembolsos Agencias.csv` | `desembolsos_mes.csv` | 919 x 35 |
| 1583 | `Base Descripcion Liquidacion Desembolsos.csv` | `base_Liq_desembolsos.csv` | 55 929 x 7 |
| 1568 | `Matriz Codigos Liquidacion.csv` | `matriz_codigos.csv` | 17 x 2 |

## Rama A - depuración de desembolsos (tabla principal)

| Orden | Nodo | Tipo | Qué hace | Salida |
|---:|---:|---|---|---|
| A1 | 27 | File Reader | Lee `desembolsos_mes` | 919 x 35 |
| A2 | 25 | Rule-based Row Filter (include) | `$Canal$ IN ("Agencias","Banca Mas","Fico Auto","Proyecto Indura","Banca Privada","CAT") => TRUE` | 621 x 35 |
| A3 | 26 | Rule-based Row Filter (exclude) | `$Tipo Prestamo I$ IN ("Garantias Bancarias") => TRUE`, con Include=false → descarta esas filas | 619 x 35 |
| A4 | 40 | String to Date/Time (legacy) | `FECHA_APERTURA` → nueva columna `FECHA_APERTURA_time`, formato declarado `yyyyy-MM-dd`, cancel-on-fail=true | 619 x 36 |

`#40` alimenta dos ramas: `#41` (puerto 2) y `#1592` (puerto 1, cadena principal).

## Rama B - liquidaciones con descripción

| Orden | Nodo | Tipo | Qué hace | Salida |
|---:|---:|---|---|---|
| B1 | 1583 | File Reader | Lee `base_Liq_desembolsos` | 55 929 x 7 |
| B2 | 1568 | File Reader | Lee `matriz_codigos` | 17 x 2 |
| B3 | 1593 | Joiner LeftOuter | `base_Liq.CODIGO_TIPO_PAGO = matriz.Codigo`, trae solo `DESCRIPCION`, elimina la llave derecha | 55 929 x 8 |

> `DESCRIPCION` es informativa: vive solo hasta el nodo 42 y no llega a la salida. **La matriz
> de códigos no afecta ningún número del reporte** — lo que decide qué se captura son los seis
> filtros de la rama D, con el código escrito a mano.

## Rama C - liquidaciones acotadas a los desembolsos del mes

| Orden | Nodo | Tipo | Qué hace | Salida |
|---:|---:|---|---|---|
| C1 | 41 | Joiner LeftOuter | Izq = `#1593` por `CODIGO_LLAVE_PRESTAMO`; der = `#40` por `Numero Prestamo`. Trae todas las columnas de ambos lados y elimina la llave derecha | 55 929 x 43 |
| C2 | 42 | Rule-based Row Filter (exclude) | `MISSING $Canal$ => TRUE` con Include=false → deja solo liquidaciones que cruzaron contra un desembolso | 1 186 x 43 |

`#42` se abre en **6 ramas paralelas**, una por código de tipo de pago.

## Rama D - una rama por tipo de pago (filtro + rename de `VALOR_PAGO`)

| Nodo filtro | Regla | Filas | Nodo rename | `VALOR_PAGO` pasa a llamarse | Etiqueta en el diagrama | Descripción del código |
|---:|---|---:|---:|---|---|---|
| 43 | `$CODIGO_TIPO_PAGO$ = 8` | 10 | 46 | `VALOR_PAGO_TC_FICOHSA` | **Pago TC Ficohsa** | DES. CH. CAJA PAGO T/C FICOHSA |
| 44 | `$CODIGO_TIPO_PAGO$ = 158` | 38 | 49 | `CHEQUE_CAJA_TERCEROS` | **CK Caja a Terceros** | DESEMB CH DE CAJA A TERCEROS |
| 45 | `$CODIGO_TIPO_PAGO$ = 9` | 688 | 50 | `CREDITO_CUENTA_LPS` | **Credito Cuenta Lps** | DESEMBOLSO MANUAL BCC/BCA |
| 47 | `$CODIGO_TIPO_PAGO$ = 3` | 192 | 51 | `PAGO_PTAMO_LPS` | **Pago Prestamo** | DESEMBOLSO INTERNO PAGO PR, DD |
| 48 | `$CODIGO_TIPO_PAGO$ = 202` | 1 | 1573 | `CREDITO_CUENTA_USD` | **Credito_Cuenta_USD** | DESEMBOLSO MANUAL BCC/BCA $ |
| 52 | `$CODIGO_TIPO_PAGO$ = 170` | 0 | 54 | `PAGO_PTAMO_USD` | **Pago Ptamo $** | DESEMBOLSO INTERNO PAGO PR, DD $ |

> Las etiquetas en negrita son las anotaciones que el autor original escribió sobre el
> diagrama (`Refinanciamiento.svg`); no están en el `.knwf`. Son la única nomenclatura de
> negocio que existe para estas seis ramas, y respaldan la lectura de la pregunta funcional 2:
> las tres que entran a `Pagos Ficohsa` se llaman **pago**, las tres que quedan fuera son
> entregas al cliente (cheque a terceros, crédito a cuenta).

## Rama E - cadena principal: 6 enganches secuenciales sobre `#40`

Cada enganche pega una columna de monto a la tabla de desembolsos por
`Numero Prestamo = CODIGO_LLAVE_PRESTAMO` (LeftOuterJoin, trayendo **solo** esa columna).
Como un préstamo puede tener varias liquidaciones del mismo tipo, el join duplica filas, y
por eso 4 de los 6 enganches vienen seguidos del patrón de consolidación descrito abajo.

### Patrón de consolidación de duplicados (se repite 4 veces)

```text
Joiner (agrega columna de monto)
   ├─> Value Counter sobre "Numero Prestamo"    -> tabla (RowID = valor, count)
   │       └─> RowID (appendRowKeyCol, nombre "Repetidos")
   │               └─> Joiner LeftOuter: Numero Prestamo = Repetidos, trae "count"
   ├─> Rule-based Row Filter $count$=1, Include=true   -> filas únicas ────────┐
   └─> Rule-based Row Filter $count$=1, Include=false  -> filas repetidas      │
           └─> GroupBy: agrupa por TODAS las columnas menos la de monto,       │
               agrega Sum(columna de monto), columnNamePolicy=Keep original    │
                                                                              │
   Concatenate (repetidos consolidados + únicos) ──────────────────────────────┘
           └─> Column Filter: elimina "count"
```

| Enganche | Joiner | Columna que agrega | Filas tras join | Value Counter / RowID | Joiner count | Únicos (include) | Repetidos (exclude) | GroupBy suma | Concatenate | Column Filter | Filas resultantes |
|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1592 | `VALOR_PAGO_TC_FICOHSA` | 620 | 57 / 1597 | 1598 | 1570 (618) | 61 (2) | 1579 (1) | 1601 | 66 | 619 |
| 2 | 56 | `CHEQUE_CAJA_TERCEROS` | 634 | 1577 / 1578 | 1580 | 1590 (611) | 1595 (23) | 1582 (8) | 1600 | 1571 | 619 |
| 3 | 1596 | `CREDITO_CUENTA_LPS` | 751 | 1587 / 1586 | 1589 | 81 (523) | 78 (228) | 1585 (96) | 1591 | 1584 | 619 |
| 4 | 1576 | `PAGO_PTAMO_LPS` | 623 | — | — | — | — | — | — | — | **623** |
| 5 | 1569 | `CREDITO_CUENTA_USD` | 623 | 87 / 1588 | 88 | 1575 (616) | 90 (7) | 93 (7) | 92 | 1574 | 623 |
| 6 | 94 | `PAGO_PTAMO_USD` | 623 | — | — | — | — | — | — | — | 623 |

> El enganche 4 (`PAGO_PTAMO_LPS`, nodo 1576) **no** tiene consolidación: entra con 619 filas y
> sale con 623. Esas 4 filas extra sobreviven hasta el nodo 2049. Ver pregunta funcional 3.

## Rama F - colapso a un registro por préstamo y cálculo de fondos nuevos

| Orden | Nodo | Tipo | Qué hace | Salida |
|---:|---:|---|---|---|
| F1 | 2049 | GroupBy | Agrupa por `Numero Prestamo`; todas las demás 41 columnas con `First` (incluyendo faltantes), excepto `FECHA_APERTURA_time` que usa `Mean date` | 619 x 42 |
| F2 | 95 | Math Formula | `Pago Ptmo Dolares Lps = $PAGO_PTAMO_USD$ * 26.4491` | 619 x 43 |
| F3 | 1572 | Rule Engine | `MISSING $VALOR_PAGO_TC_FICOHSA$ => 0.00` / `TRUE => $VALOR_PAGO_TC_FICOHSA$` (reemplaza) | 619 x 43 |
| F4 | 1567 | Rule Engine | `MISSING $PAGO_PTAMO_LPS$ => 0.00` / `TRUE => $PAGO_PTAMO_LPS$` (reemplaza) | 619 x 43 |
| F5 | 1581 | Rule Engine | `MISSING $Pago Ptmo Dolares Lps$ => 0.00` / `TRUE => $Pago Ptmo Dolares Lps$` (reemplaza) | 619 x 43 |
| F6 | 1599 | Math Formula | `Pagos Ficohsa = $PAGO_PTAMO_LPS$ + $Pago Ptmo Dolares Lps$ + $VALOR_PAGO_TC_FICOHSA$` | 619 x 44 |
| F7 | 100 | Math Formula | `Fondos Nuevos Neto = $Monto Lps$ - $Pagos Ficohsa$` | 619 x 45 |
| F8 | 2372 | Rule Engine | `$Fondos Nuevos Neto$ < 0 => 0.00` / `TRUE => $Fondos Nuevos Neto$` (reemplaza) | 619 x 45 |
| F9 | 102 | Column Filter | Deja 33 columnas (ver abajo) | 619 x 33 |
| F10 | 1594 | CSV Writer | Escribe el CSV final | — |

### Columnas de la salida (nodo 102, en orden)

```
AGENCIA, CODIGO_AGENCIA, CODIGO_SUB_APLICACION, PRESTAMO, Numero Prestamo, DESC_MONEDA,
Tipo de Prestamo II, NOMBRE_CLIENTE, FECHA_APERTURA, VENCIMIENTO, TASA_TOTAL, MONTO_INICIAL,
Monto Lps, CODIGO_EJECUTIVO, OFICIAL_CREDITO, Canal, AGENCIA_ORIGEN_PRESTAMO, NOMBRE_AGENCIA,
CODIGO_TIPO_CREDITO, NOMBRE_TIPO_CREDITO, CODIGO_TIPO_GARANTIA, NOMBRE_GARANTIA, Sub - Zona,
CODIGO_CLIENTE, VALOR_PAGO_TC_FICOHSA, CHEQUE_CAJA_TERCEROS, CREDITO_CUENTA_LPS,
PAGO_PTAMO_LPS, CREDITO_CUENTA_USD, PAGO_PTAMO_USD, Pago Ptmo Dolares Lps, Pagos Ficohsa,
Fondos Nuevos Neto
```

Columnas descartadas (el filtro está en modo `EnforceExclusion`):
`Tipo Prestamo I`, `Cod. Opi`, `Nombre Empresa Opi`, `CODIGO_TIPO_PRESTAMO`,
`Descripcion Tipo Prestamo`, `SEGMENTO`, `IDENTIDAD`, `Genero`, `FECHA_APERTURA_time`,
`Target`, `Cod. Agn- T24`, `Cod. Empleado`.

## Diagrama textual simplificado

```text
File Reader 1583 (base_Liq_desembolsos)
        \
         -> Joiner 1593 (CODIGO_TIPO_PAGO = Codigo, trae DESCRIPCION)
        /
File Reader 1568 (matriz_codigos)
                                    \
File Reader 27 (desembolsos_mes)     \
  -> Filter 25 (Canal IN ...)         \
  -> Filter 26 (excluye Garantias)     -> Joiner 41 -> Filter 42 (Canal no nulo)
  -> String2Date 40 -----+                                  |
                         |          +-----------------------+-----------------------+
                         |          |        |        |        |        |          |
                         |        43/46    44/49    45/50    47/51    48/1573    52/54
                         |         (8)     (158)     (9)      (3)     (202)      (170)
                         |          |        |        |        |        |          |
                         +-> 1592 <-+        |        |        |        |          |
                              -> [57/1597/1598/61/1570/1579/1601] -> 66            |
                              -> 56 <--------+        |        |        |          |
                              -> [1577/1578/1580/1595/1590/1582/1600] -> 1571      |
                              -> 1596 <---------------+        |        |          |
                              -> [1587/1586/1589/78/81/1585/1591] -> 1584          |
                              -> 1576 <------------------------+        |          |
                              -> 1569 <--------------------------------+           |
                              -> [87/1588/88/90/1575/93/92] -> 1574                |
                              -> 94 <----------------------------------------------+
                              -> GroupBy 2049 (First por Numero Prestamo)
                              -> 95  Pago Ptmo Dolares Lps = PAGO_PTAMO_USD * 26.4491
                              -> 1572 / 1567 / 1581 (rellenan faltantes con 0.00)
                              -> 1599 Pagos Ficohsa
                              -> 100  Fondos Nuevos Neto = Monto Lps - Pagos Ficohsa
                              -> 2372 piso en 0.00
                              -> 102  Column Filter (33 columnas)
                              -> 1594 CSV Writer
```

## Observaciones críticas para el desarrollo

1. **`Pagos Ficohsa` solo suma 3 de los 6 tipos de pago.** Entran `PAGO_PTAMO_LPS`,
   `Pago Ptmo Dolares Lps` (derivado de `PAGO_PTAMO_USD`) y `VALOR_PAGO_TC_FICOHSA`.
   Quedan fuera `CHEQUE_CAJA_TERCEROS`, `CREDITO_CUENTA_LPS` y `CREDITO_CUENTA_USD`, que
   igual viajan a la salida como columnas informativas. Ver pregunta funcional 2.
2. **Tasa de cambio fija 26.4491** embebida en el nodo 95.
3. **El enganche de `PAGO_PTAMO_LPS` no consolida duplicados**, y el GroupBy 2049 los
   resuelve con `First`, no con suma. Ver pregunta funcional 3.
4. **El relleno con 0.00 solo se aplica a 3 columnas** (nodos 1572/1567/1581). Las otras
   tres llegan al CSV con valores faltantes.
5. **`First` de KNIME depende del orden físico de la tabla**, que en Spark no está
   garantizado. El notebook fija un orden explícito antes del nodo 2049.
6. **El formato de fecha del nodo 40 (`yyyyy-MM-dd`) no coincide con el csv de `fuentes/`**,
   que trae `dd-MM-yyyy`. La columna se descarta en el nodo 102, pero el nodo tiene
   cancel-on-fail=true. Ver pendientes técnicos.
7. **Destino de la salida.** El nodo 1594 escribía a una ruta local de un equipo personal.
   Falta definir tabla/ruta en Fabric. Ver pregunta funcional 1.
