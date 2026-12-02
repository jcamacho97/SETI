# `PR_CRM_LOGROS_VALIDACIONES` — qué se necesita para reconstruirlo en Fabric

Análisis de `SP.sql` — `[HN_CRM_HO_OPE_F].[PR_CRM_LOGROS_VALIDACIONES]`.

| | |
|---|---|
| Versión 1.0 | 2025-06-10 — zvasquez — creación |
| Versión 2.0 | 2025-08-04 — zvasquez — ajustes para monto |
| Líneas | 654 (≈120 comentadas) |

---

## Dónde encaja con lo que ya migramos

El SP **empieza donde termina el KNIME**. Su tabla de entrada,
`CRM_CARGA_LOGROS_EMPLOYEE_SALES_TARGET`, tiene exactamente las **16 columnas** que produce el
`Concatenate #457` — las mismas de `FINAL_SCHEMA_ORDER`:

```
ACCOUNT_NUMBER__C · CUSTOMER_ID__C · ATTAINMENT_AMOUNT__C · ATTAINMENT_QUANTITY__C
ATTAINMENT_QUANTITY_PARTIAL__C · BRANCH_UNIT_BUSINESS_MEMBER__C · CURRENCYISOCODE
END_DATE__C · LAST_REPORT_DATE__C · MONTO_LOGRO_PARCIAL__C · FAMILIA_PRODUCTO_C
PRODUCTO · START_DATE__C · REQUEST_NUMBER__C · BRANCH_UNIT_CODE__C · ROLLUP_TO__C
```

```
nb_union_carga_logros  →  salida_carga_logros  ≡  CRM_CARGA_LOGROS_EMPLOYEE_SALES_TARGET
                                                            │
                                                            └──→  este SP
```

En Fabric el SP debería leer directamente `salida_carga_logros` y el paso intermedio del Excel
desaparece.

---

## Qué hace, en una frase

Compara la carga de hoy contra la última carga histórica y genera **solo los deltas** que hay que
mandar a Salesforce: registros nuevos, ajustes (la diferencia, no el total), penalizaciones en
negativo y cancelaciones en negativo.

---

## Tablas de entrada

### Las que ya tenemos migradas

| Tabla del SP | Equivalente en Fabric | Nodo KNIME |
|--------------|----------------------|------------|
| `HN_CRM_HO_OPE_T.CRM_CARGA_LOGROS_EMPLOYEE_SALES_TARGET` | `ARCHIVOS_CARGA_LOGROS.salida_carga_logros` | salida del `#457` |
| `HN_CRM_HO_OPE_F.SAFC_PRODUCT` | `ARCHIVOS_CARGA_LOGROS.product_sf` | `#28` / `#367` |
| `HN_CRM_HO_OPE_F.SAFC_USER` | `ARCHIVOS_CARGA_LOGROS.user_sf` | `#226` / `#446` |

**Ojo con `SAFC_PRODUCT`:** el SP usa `ID`, `NAME`, `PRODUCTCODE`, `FAMILY`, `IsActive` y
`ExternalID`. Nuestra `product_sf` hoy carga `Description`, `ExternalId`, `Family`, `IsActive`,
`Name`, `ProductCode` — **falta `ID`**. Hay que agregarla a `nb_ingesta_fuentes`.

**Ojo con `SAFC_USER`:** el SP solo usa `CODIGO_EMPLEADO__C`. Nuestra `user_sf` carga
`Codigo_Empleado__c`, `IsActive` y `Username`. Alcanza.

### Las que faltan

| Tabla | Columnas que usa el SP | Para qué |
|-------|------------------------|----------|
| `HN_CRM_HO_OPE_F.CRM_CARGA_HISTORICO_DIARIO` | las 16 + `FECHA_CARGA` | **La pieza clave.** Es la foto de la última carga enviada; sin ella no hay con qué comparar |
| `HN_CRM_HO_OPE_F.SAFC_BRANCH_UNIT` | `Branch_Unit_Code__c` | Validar que la agencia exista en Salesforce |
| `HN_CRM_HO_OPE_F.SAFC_BRANCH_UNIT_BUSINESS_MEMBER` | `BranchUnitId`, `BusinessUnitMemberId`, `Id` | **Está comentada**, no se usa hoy |

`CRM_CARGA_HISTORICO_DIARIO` es la que hay que resolver primero: define el estado anterior. Hay
que decidir si se migra el histórico existente o si en Fabric se arranca de cero.

---

## Tablas de salida

| Tabla | Operación | Columnas | Qué contiene |
|-------|-----------|----------|--------------|
| `HN_CRM_HO_OPE_T.CRM_CARGA_LOGROS_BI` | `TRUNCATE` + 2 `INSERT` | 16 | La carga del día ya neteada de penalizaciones y validada contra Salesforce |
| `HN_CRM_HO_OPE_T.CRM_CARGA_LOGROS_VALIDACIONES` | `TRUNCATE` + 3 `INSERT` | 18 | **El entregable**: solo los deltas a enviar |
| `HN_CRM_HO_OPE_F.CRM_CARGA_LOGROS_EMPLOYEE_SALES_TARGET_DV` | `UPDATE` + `INSERT` | 21 | Histórico versionado tipo SCD2 |

### `CRM_CARGA_LOGROS_VALIDACIONES` — las 18 columnas

```
ID (siempre '')            BRANCH_UNIT_BUSINESS_MEMBER__C   PRODUCT__C
ACCOUNT_NUMBER__C          CUSTOMER_ID__C                   ATTAINMENT_AMOUNT__C
ATTAINMENT_QUANTITY__C     ATTAINMENT_QUANTITY_PARTIAL__C   MONTO_LOGRO_PARCIAL__C
CURRENCYISOCODE            END_DATE__C                      LAST_REPORT_DATE__C
PRODUCTO                   START_DATE__C                    REQUEST_NUMBER__C
BRANCH_UNIT_CODE__C        ROLLUP_TO_COD_EMPLEADO__c        IS_ADJUSTMENT__C
```

Dos cambios de nombre respecto a la entrada: `ROLLUP_TO__C` → `ROLLUP_TO_COD_EMPLEADO__c`, y
aparece `PRODUCT__C` (el `PRODUCTCODE` de Salesforce).

### `..._DV` — las 3 columnas extra del SCD2

`ESTATUS` (`A`/`I`) · `FECHA_INICIO` · `FECHA_FIN`

---

## La llave de negocio

Se repite **seis veces** en el SP. Es lo primero que hay que factorizar:

```sql
ACCOUNT_NUMBER__C
PRODUCTO
START_DATE__C
END_DATE__C
ISNULL(NULLIF(CUSTOMER_ID__C,''),'NA')
ISNULL(NULLIF(REQUEST_NUMBER__C,''),'NA')
```

El `ISNULL(NULLIF(x,''),'NA')` normaliza NULL y cadena vacía al mismo valor `'NA'` para que el
join no se pierda. En Spark:

```python
def norm(c):
    return F.coalesce(F.nullif(F.col(c), F.lit("")), F.lit("NA"))
```

---

## Los parámetros de fecha

| Variable | Cálculo | Uso |
|----------|---------|-----|
| `@ULTIMA_FECHA_CARGA` | `MAX(FECHA_CARGA)` del histórico | Define contra qué carga se compara |
| `@FECHA_HOY` / `@DIA_HOY` | `GETDATE()` / `DAY()` | Elige la ventana de cancelaciones |
| `@FECHA_INICIO_MES_ANTERIOR` | día 1 del mes anterior | Ventana si hoy es antes del día 6 |
| `@FECHA_INICIO_MES_ACTUAL` | día 1 del mes actual | Ventana si hoy es día 6 o más |
| `@FECHA_FIN_ANTERIOR` | día **4** del mes actual | Cierre de la ventana anterior |
| `@FECHA_FIN_MES_ACTUAL` | `EOMONTH(hoy)` | Cierre de la ventana actual |

La regla del día 6: **antes del día 6 el proceso sigue cerrando el mes anterior**; del 6 en
adelante trabaja el mes en curso. Solo aplica al bloque de cancelaciones.

---

## Las guardas de seguridad

Antes de procesar cancelaciones el SP verifica que la carga nueva sea creíble:

```sql
@HISTORICO_CONTEO       = filas del histórico en @ULTIMA_FECHA_CARGA
@ACTUAL_CONTEO          = filas de la carga nueva
@COINCIDENCIA           = filas nuevas que existen en el histórico (por la llave de negocio)
@PORCENTAJE_COINCIDENCIA = @COINCIDENCIA / @ACTUAL_CONTEO
```

```sql
IF (@ACTUAL_CONTEO < @HISTORICO_CONTEO * 0.8
    OR @ACTUAL_CONTEO = 0
    OR @PORCENTAJE_COINCIDENCIA < 0.2)
   → PRINT 'SE TRUNCÓ LA TABLA DE BI'   -- y NO genera cancelaciones
```

**Esto hay que conservarlo.** Sin la guarda, una carga incompleta haría que el SP mande a
cancelar medio Salesforce. Los umbrales son 80 % del volumen y 20 % de coincidencia.

---

## El algoritmo, paso a paso

### 1. `#PRODUCTS_TABLE` — catálogo de productos

```sql
FROM SAFC_PRODUCT
WHERE IsActive = 'True' AND ExternalID IS NOT NULL
GROUP BY NAME, FAMILY   →  MIN(ID), MAX(PRODUCTCODE)
```

Deduplica por `NAME` + `FAMILY`. Se usa tres veces como `INNER JOIN`.

### 2. `#PENALIZACIONES` y `#LOGROS_ACTUALES`

Parte la carga nueva en dos por `FAMILIA_PRODUCTO_C LIKE '%penalizacion%'`, y en cada mitad
**agrupa por las 12 columnas descriptivas y suma los 4 numéricos**
(`ATTAINMENT_AMOUNT__C`, `ATTAINMENT_QUANTITY__C`, `ATTAINMENT_QUANTITY_PARTIAL__C`,
`MONTO_LOGRO_PARCIAL__C`).

Esto conecta con el nodo `#232` del KNIME, que pone `Family = "PENALIZACION SEGUROS"`.

### 3. `CRM_CARGA_LOGROS_BI` — netear penalizaciones

```
logro_final = logro_actual − penalización   (si existe la penalización por la llave)
```

Dos `INSERT`:
- Los logros actuales, restando la penalización que les corresponda.
- Las penalizaciones **huérfanas** (sin logro al cual aplicarse), tal cual.

En ambos se reemplaza:
- `BRANCH_UNIT_CODE__C` ← `ISNULL(SAFC_BRANCH_UNIT.Branch_Unit_Code__c,'')`
- `ROLLUP_TO__C` ← `ISNULL(SAFC_USER.CODIGO_EMPLEADO__C,'')`

### 4. `#DIFERENCIAS` → `#CARGA_LOGROS`

Lo que hay en `CRM_CARGA_LOGROS_BI` y **no existe idéntico** en el histórico. La comparación
suma a la llave de negocio: los 4 montos, `BRANCH_UNIT_CODE__C`,
`BRANCH_UNIT_BUSINESS_MEMBER__C` y `ROLLUP_TO__C`.

### 5. `#DATOS_CONVERTIDOS` — nuevo contra original

Cruza cada diferencia con su registro histórico y deja las 8 medidas lado a lado:

| Nuevo | Original |
|-------|----------|
| `MONTO_NUEVO` | `MONTO_ORIGINAL` |
| `MONTO_NUEVO_PARCIAL` | `MONTO_ORIGINAL_PARCIAL` |
| `CANTIDAD_NUEVA` | `CANTIDAD_ORIGINAL` |
| `CANTIDAD_NUEVA_PARCIAL` | `CANTIDAD_ORIGINAL_PARCIAL` |

Y marca `ES_PENALIZACION` (1/0).

### 6. `CRM_CARGA_LOGROS_VALIDACIONES` — tres inserts

**a) No penalizaciones** (`ES_PENALIZACION = 0`)

```
IS_ADJUSTMENT__C = 'TRUE'  si cambió cualquiera de las 4 medidas
                   'FALSE' si es registro nuevo
```

Y el valor que se manda:

| Caso | Valor |
|------|-------|
| Es ajuste y la medida cambió | `nuevo − original` (la diferencia) |
| Es ajuste y la medida no cambió | `0` |
| No es ajuste | `nuevo` (el total) |

**b) Penalizaciones** (`ES_PENALIZACION = 1`): las 4 medidas **en negativo**,
`IS_ADJUSTMENT__C = 'FALSE'`.

**c) Cancelados** (solo si pasan las guardas): lo que estaba en el histórico y ya no está en la
carga nueva, **en negativo**, `IS_ADJUSTMENT__C = 'TRUE'`, filtrado por la ventana de fechas del
día 6.

### 7. `..._DV` — el histórico versionado

```sql
UPDATE ... SET ESTATUS='I', FECHA_FIN=hoy  WHERE ESTATUS='A'
INSERT ... SELECT *, 'A', hoy, NULL FROM CRM_CARGA_LOGROS_VALIDACIONES
```

SCD tipo 2 clásico. En Fabric es un `MERGE` de Delta o dos sentencias sobre la tabla Delta.

---

## Traducción SQL Server → Spark

| SQL Server | Spark / Delta |
|------------|---------------|
| `#tabla` temporal | DataFrame o `createOrReplaceTempView` |
| `TRUNCATE` + `INSERT` | `.write.mode("overwrite")` |
| `UPDATE ... SET` | `UPDATE` de Spark SQL sobre Delta, o `MERGE` |
| `TRY_CONVERT(FLOAT, x)` | `F.col(x).cast("double")` — también da NULL si falla |
| `ISNULL(NULLIF(x,''),'NA')` | `F.coalesce(F.nullif(F.col(x), F.lit("")), F.lit("NA"))` |
| `ISNULL(x,'')` | `F.coalesce(F.col(x), F.lit(""))` |
| `EOMONTH(d)` | `F.last_day(d)` |
| `DATEFROMPARTS(y,m,1)` | `F.trunc(d, "MM")` |
| `DATEADD(MONTH,-1,d)` | `F.add_months(d, -1)` |
| `DATEADD(DAY,3,d)` | `F.date_add(d, 3)` |
| `CHARINDEX('x', col) > 0` | `F.col(c).contains("x")` |
| `NOT EXISTS (...)` | `left_anti` join |
| `EXISTS (...)` | `left_semi` join |
| `COLLATE Latin1_General_CI_AI` | **no tiene equivalente** — ver abajo |

### El `COLLATE Latin1_General_CI_AI`

Aparece 5 veces y significa **comparar ignorando mayúsculas y acentos**. Spark no tiene
collations así, hay que normalizar a mano:

```python
def sin_acentos_minuscula(c):
    return F.lower(F.translate(F.col(c), "ÁÉÍÓÚÜÑáéíóúüñ", "AEIOUUNaeiouun"))
```

Donde se usa:
- `FAMILIA_PRODUCTO_C LIKE '%penalizacion%'` (dos veces, para partir la carga)
- `REPLACE(FAMILIA_PRODUCTO_C,'penalizacion','')` (dos veces, en el join a productos)
- `CHARINDEX('penalizacion', FAMILIA_PRODUCTO_C)` (una vez, para `ES_PENALIZACION`)

Si esto no se replica bien, `PENALIZACIÓN SEGUROS` no matchearía con `penalizacion` y las
penalizaciones se irían por la rama equivocada.

---

## Cosas que encontré y conviene revisar antes de migrar

### 1. Un `WHERE` que no filtra nada

En el insert de no-penalizaciones (línea 394):

```sql
WHERE (AA.ID = '' OR (AA.ID IS NOT NULL AND ( ...montos distintos... )))
      AND ES_PENALIZACION = 0
```

`ID` se asigna como literal `''` en `#DATOS_CONVERTIDOS`, así que `AA.ID = ''` es **siempre
verdadero** y el `OR` corta ahí. Toda la condición de montos es inalcanzable.

**El filtro efectivo es solo `ES_PENALIZACION = 0`.** Habría que confirmar si eso es lo
deseado o si la condición debía aplicar.

### 2. El join a productos es inconsistente entre bloques

| Bloque | Condición de `FAMILY` |
|--------|----------------------|
| `CRM_CARGA_LOGROS_BI` (x2) | `T4.FAMILY = LTRIM(RTRIM(REPLACE(FAMILIA_PRODUCTO_C,'penalizacion','')))` |
| `#DATOS_CONVERTIDOS` | igual, con `REPLACE` |
| **Cancelados** (línea 623) | `CC.FAMILY = BB.FAMILIA_PRODUCTO_C` — **sin `REPLACE`** |

En el bloque de cancelados una penalización nunca va a matchear el producto. Como ahí el join es
`LEFT`, `PRODUCT__C` sale NULL en vez de fallar — silencioso.

### 3. Tres puntos donde se pierden filas sin aviso

| Dónde | Qué pasa |
|-------|----------|
| `INNER JOIN #PRODUCTS_TABLE` | Si el producto no existe activo en Salesforce, **la fila se descarta** |
| `LEFT JOIN SAFC_USER` | Si el empleado no existe, `ROLLUP_TO__C` queda en `''` |
| `LEFT JOIN SAFC_BRANCH_UNIT` | Si la agencia no existe, `BRANCH_UNIT_CODE__C` queda en `''` |

En Fabric conviene contar y reportar estos tres casos en vez de dejarlos pasar.

### 4. Comparaciones con NULL

`MONTO_ORIGINAL <> MONTO_NUEVO` con `MONTO_ORIGINAL` en NULL da NULL, no TRUE — así que un
registro nuevo (sin histórico) cae en `IS_ADJUSTMENT__C = 'FALSE'`. Spark se comporta igual, así
que la traducción directa funciona. **Pero conviene dejarlo explícito**, porque es fácil
"corregirlo" sin querer con un `coalesce` y cambiar el resultado.

### 5. Bloques comentados

Están comentados y sin uso — hay que preguntar si se descartaron o si quedaron pendientes:

- **Validaciones de ejecutivo, agencia y jefatura** (líneas 439-474): anularía el registro
  anterior en negativo cuando cambia de ejecutivo, jefe o agencia.
- **`SAFC_BRANCH_UNIT_BUSINESS_MEMBER`** (líneas 175, 206): validaría que el miembro pertenezca
  a esa agencia.
- **La ventana de fechas** en el insert de no-penalizaciones (líneas 400-403): hoy solo aplica a
  cancelados.
- **El truncado de `CRM_CARGA_LOGROS_BI`** cuando no hay diferencias (líneas 289-293).

---

## Lo que hay que resolver para arrancar

1. **`CRM_CARGA_HISTORICO_DIARIO`** — de dónde sale, si se migra el histórico y quién la
   alimenta. Sin esto el SP no tiene contra qué comparar.
2. **`SAFC_BRANCH_UNIT`** — hay que agregarla a la ingesta.
3. **`ID` en `product_sf`** — falta esa columna en `nb_ingesta_fuentes`.
4. **Quién consume `CRM_CARGA_LOGROS_VALIDACIONES`** — define si en Fabric es tabla Delta,
   archivo, o carga directa a Salesforce.
5. **Los cuatro bloques comentados** — si son descarte definitivo o deuda pendiente.
6. **El `WHERE` inalcanzable del punto 1** de los hallazgos.
