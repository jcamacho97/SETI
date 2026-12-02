# CARGA_LOGROS_BI — Rama AGENCIAS

Documentación nodo por nodo de la rama **AGENCIAS** del workflow KNIME `CARGA_LOGROS_BI`.

Fuente autoritativa: `CARGA_LOGROS_BI (1).knwf` (`workflow.knime` + los `settings.xml` de cada
nodo). El SVG se usó solo como apoyo visual; no aporta reglas y no contiene anotaciones por nodo.

---

## 1. Qué hace el flujo

Toma la base mensual de productividad de agencias, la enriquece con el maestro de colaboradores
y el catálogo de productos de Salesforce, y produce el archivo de **carga de logros** con el
esquema de 16 campos que espera Salesforce.

El workflow completo tiene **314 nodos** repartidos en dos ramas paralelas e independientes:

| Rama | Nodos | Anotación en el lienzo |
|---|---|---|
| AGENCIAS | 154 | `AGENCIAS` (y ≈ 480) |
| BANCA MAS | 158 | `BANCA MAS` (y ≈ 3040) |

Las dos ramas **leen exactamente los mismos 9 archivos** y solo se juntan al final, en el
`Concatenate #457` que alimenta al único `Excel Writer #230`. Lo que las separa no es la fuente
sino un filtro por `PUESTO` (ver §4).

**Salida:** `C:\Users\hn17842\Desktop\Salesforce Greenfield\Salidas\Salesforce Grreenfield.xlsx`

---

## 2. Fuentes de datos

Las 9 fuentes de esta rama (todas bajo `C:\Users\HN17842\Desktop\Salesforce Greenfield\Entradas\`):

| Nodo | Tipo | Archivo | Hoja |
|---|---|---|---|
| #61 | File Reader | `Salesforce - Para Carga de Logros.csv` | — |
| #1 | File Reader | `Base de productividad Leydi.csv` | — |
| #385 | File Reader | `Salesforce - PAF Originación AGN.csv` | — |
| #426 | Excel Reader | `MAESTRO CONSOLIDADO.xlsx` | `MAESTRO` |
| #427 | Excel Reader | `MAESTRO CONSOLIDADO.xlsx` | `PESO PUESTO` |
| #107 | Excel Reader | `familia de productos.xlsx` | `Hoja1` |
| #28 | CSV Reader | `PRD - Export - Product2.csv` | — |
| #139 | CSV Reader | `Salesforce - SC - ENTREGAS TC.csv` | — |
| #226 | File Reader | `PRD - Export - User.csv` | — |

`Base de productividad Leydi.csv` (#1) es la tabla base sobre la que se construye todo.

---

## 3. Fase 1 — Fechas del período y base de productividad

### 3.1 Metanodo `FECHAS #106`

Recibe la base de productividad (#1) y le agrega tres columnas constantes de tipo STRING, cuyos
valores vienen de variables de flujo producidas por el componente interno `Mes Anterior #32`:

| Nodo interno | Columna que crea |
|---|---|
| `Constant Value Column ##99` | `FECHA_FIN` |
| `Constant Value Column ##100` | `FECHA_CORTE` |
| `Constant Value Column ##101` | `FECHA_INICIO` |

### 3.2 Componente `Mes Anterior #32` — cómo se calculan las fechas

Parte de un `Date&Time Configuration ##23` cuyo parámetro es `FECHA_CORTE`, con
`use_default_exec_time = true`: **por defecto toma la fecha de ejecución**, y es el único
parámetro configurable del flujo (etiqueta en el diálogo: `LAST_REPORT_DATE__C`).

De ahí salen dos caminos paralelos:

**FECHA_FIN** — `##30` parsea a fecha → `##29` desplaza **−9 días** → `##27` aplica
`join(substr($FECHA_CORTE$,0,8),"31")` → `##32` re-parsea → `##38` renombra a `FECHA_FIN`.
Es decir: **día 31 del mes de (fecha de corte − 9 días)**.

**FECHA_INICIO** — `##35` parsea → `##34` desplaza **0 meses** (no-op) → `##33` aplica
`join(substr($FECHA_CORTE$,0,8),"01")` → `##36` re-parsea → `##37` renombra a `FECHA_INICIO`.
Es decir: **día 01 del mes de la fecha de corte**.

Ambas se unen en `##70 Merge Variables`, y `##73 String Manipulation (Multi Column)` les
concatena `" 00:00:00"` con `join($$CURRENTCOLUMN$$, " ", "00:00:00")`.

> Ver §11 sobre dos riesgos concretos de este cálculo (el día `31` literal y el desfase de −9 días
> aplicado solo a `FECHA_FIN`).

### 3.3 PAF Originación y etapa de gestión

- **#385 → #386**: `replace($Gestión: Número de Gestión$,"GESTION-","")` — quita el prefijo.
- **#387 Joiner**: LEFT JOIN de la base con fechas (izq) contra PAF Originación (der).
  - Llave: `COD_PRODUCTO` = `Gestión: Número de Gestión`
  - `includeLeftUnmatchedInOutput = true`, `includeRightUnmatchedInOutput = false`
  - Del lado derecho solo entra `Etapa de Gestión: Nombre de Etapa de Gestión`.
- **#389**: agrega `EG` = si `SUBPRODUCTO = "PAF"` entonces `Etapa de Gestión: Nombre de Etapa de Gestión`.
- **#410**: agrega `Etapa de Gestión` = `""` cuando `PRODUCTO > ""`.
- **#390**: reemplaza `Etapa de Gestión` = si `EG >= ""` entonces `EG`, si no `Etapa de Gestión`.
- **#391 Column Filter**: descarta `Etapa de Gestión: Nombre de Etapa de Gestión` y `EG`.
- **#398**: reemplaza `SUBPRODUCTO2` = si `SUBPRODUCTO = "PAF"` entonces `"PAF"`, si no `SUBPRODUCTO2`.

### 3.4 Limpieza y normalización

- **#86 String Cleaner**: sobre las 11 columnas de importes
  (`MONTO_ORIGINAL`, `MONTO LPS`, `Valor_Considerar_VCP`, `Valor_Considerar_Apertura_Core`,
  `Saldo_Lps_Core_Anterior`, `Saldo_Lps_Core_Actual`, `Crecimiento_Lps_Core`,
  `Saldo_CDS_Lps_Anterior`, `Saldo_CDS_Lps_Actual`, `Saldo_Total_Lps_Anterior`,
  `Saldo_Total_Lps_Actual`) elimina los caracteres `-` y `,`, recorta espacios al inicio y al
  final, y colapsa espacios duplicados.
- **#87 String to Number**: convierte esas columnas a numérico.
- **#84 Rule Engine** — normaliza `MONEDA`:

  | Valor de entrada | Resultado |
  |---|---|
  | `DOLARES`, `DOLARES U.S.A.`, `USD` | `USD` |
  | `EUR`, `EUROS` | `EUR` |
  | `Lempira`, `LEMPIRAS`, `HNL` | `HNL` |

- **#108 Rule-based Row Filter**: **descarta** las filas con `FECHA_APERTURA` vacía.
- **#110**: `strip($SUBPRODUCTO2$)`.

### 3.5 Campos de logro

- **#146**: agrega `ATTAINMENT_QUANTITY__C = 1` si `PRODUCTO IN ("Tarjeta Adicional","Tarjeta de Crédito","Debito Automatico")`.
- **#147**: agrega `ATTAINMENT_QUANTITY_PARTIAL__C = 1` con la misma condición.
- **#382**: renombra `CODIGODELJEFEINMEDIATO` → `CODIGO DEL JEFE INMEDIATO`.
- **#148**: agrega `CURRENCYISOCODE = "HNL"` para toda fila con `FECHA_APERTURA > ""`.
- **#149**: agrega `ATTAINMENT_AMOUNT__C = Valor_Considerar_VCP` para
  `CDs / Plazos Fijos`, `Cuentas Cheques / Corriente`, `Extrafinanciamiento`, `Pensiones`,
  `Pil Turbo`, `Préstamos`, `Prestamos Emprendedor`, `SEGUROS`, `Penalizacion Seguros`.
- **#150**: agrega `MONTO_LOGRO_PARCIAL__C` con exactamente la misma regla.
- **#241**: `string(join("00000",string($Numero cuenta$)))` — antepone `00000` al número de cuenta.
- **#408 Rule-based Row Filter**: **descarta** las filas con `Estrategia_TC = "RRVAL"`.
- **#412 Column Renamer**: `FECHA_CORTE → LAST_REPORT_DATE__C`, `FECHA_FIN → END_DATE__C`,
  `FECHA_INICIO → START_DATE__C`.

---

## 4. Fase 2 — Maestro consolidado y jefe de agencia

- **#426** lee la hoja `MAESTRO`; **#458 / #459** hacen un round-trip Number→String→Number.
- **#431**: marca `CATEGORIA = "Excluir"` cuando `COMENTARIO LIKE "*Vacaciones*"`.
- **#432**: **descarta** las filas marcadas como `Excluir` (colaboradores de vacaciones).
- **#427** lee la hoja `PESO PUESTO`.
- **#428 Joiner**: INNER JOIN por `PUESTO`; del lado derecho solo entra `PESO`.
  (`includeLeftUnmatchedInOutput = false`, `includeRightUnmatchedInOutput = false`)
- **#429 Sorter**: ordena por `PESO` ascendente, luego `CODIGOAGENCIAT24` ascendente.
- **#430 GroupBy**: agrupa por **`CODIGOAGENCIAT24`**, con agregación `First` sobre todas las
  columnas del maestro y `Mean` sobre `CODIGODELJEFEINMEDIATO`.
  Como viene ordenado por `PESO` ascendente, `First` se queda con el colaborador de **menor
  PESO** de cada agencia: ese es el jefe de agencia.
- **#96**: renombra `CODIGOEMPLEADO` → `CODIGO_JEFE_AGN`.
- **#97 Column Filter**: deja solo `CODIGO_JEFE_AGN` y `CODIGOAGENCIAT24`.
- **#95 Joiner**: LEFT JOIN de la base (izq) contra ese par, por
  `COD_AGENCIA` = `CODIGOAGENCIAT24`; del lado derecho solo entra `CODIGO_JEFE_AGN`.

---

## 5. Fase 3 — `Filtros Temp #236`: el discriminador de la rama

Este metanodo es **lo único que distingue AGENCIAS de BANCA MAS**. Tres filtros encadenados:

| Nodo interno | Regla | Efecto |
|---|---|---|
| `##233` | `$PUESTO$ IN ("EJECUTIVO DE NEGOCIO BANCA MAS ATENCION A COLABORADORES", "EJECUTIVO DE NEGOCIOS BANCA MAS")` | **DESCARTA** las filas que cumplen |
| `##234` | `MISSING $COD_EMPLEADO$` | **DESCARTA** las filas que cumplen |
| `##235` | `$PRODUCTO$ IN ("Cliente Digital","Cliente Nuevo Bca +","Cuenta Referida")` | **DESCARTA** las filas que cumplen |

En AGENCIAS `##233` **excluye** los dos puestos de Banca Más. En la rama BANCA MAS el mismo nodo
está configurado al revés (`include = true`), es decir se queda **solo** con esos dos puestos.
Los otros dos filtros son idénticos en ambas ramas.

Después: **#19 / #20 / #21** aplican `strip(upperCase(...))` a `PRODUCTO`, `SUBPRODUCTO` y
`SUBPRODUCTO2` respectivamente.

---

## 6. Fase 4 — Familia de productos

- **#107** lee `familia de productos.xlsx`; **#109 / #16 / #17 / #18** normalizan con
  `strip(upperCase(...))` sobre `SUBPRODUCTO2`, `SUBPRODUCTO` y `PRODUCTO` para que las llaves
  del join coincidan con las ya normalizadas en #19–#21.
- **#6 Joiner**: LEFT JOIN por la terna **`PRODUCTO` + `SUBPRODUCTO` + `SUBPRODUCTO2`**;
  del lado derecho entran `Family` y `Tipo`.
- Cuatro Rule Engine rellenan los huecos que el catálogo no cubre:

| Nodo | Regla |
|---|---|
| #111 | `MISSING Family AND PRODUCTO = "TARJETA DE CRÉDITO"` → `Family = "Tarjetas de Crédito"` |
| #238 | `MISSING Family AND PRODUCTO = "SEGUROS"` → `Family = "Seguros"` |
| #237 | `MISSING Tipo AND PRODUCTO = "SEGUROS"` → `Tipo = "Monto"` |
| #112 | `MISSING Tipo AND PRODUCTO = "TARJETA DE CRÉDITO"` → `Tipo = "Cantidad"` |

**#112 es el punto de bifurcación**: de él salen las 8 sub-ramas por familia (y además
`#231 GroupBy`, un contador de control que no alimenta la salida).

---

## 7. Fase 5 — Las 8 sub-ramas por familia

Todas comparten el mismo patrón de cierre, descrito en §8. El catálogo de productos
(`PRD - Export - Product2.csv`, #28) pasa antes por **#39**, que **mantiene** solo
`IsActive = "true"`.

### 7.1 Seguros — filtro #215
`#215` (Family = "Seguros") → `#243` (si `SUBPRODUCTO = "PAF"` entonces `SUBPRODUCTO2 = "PLAN ALERTA FICOHSA"`)
→ `#219` LEFT JOIN por `Family` + `SUBPRODUCTO2` = `Family` + `Description`
→ `#232` (si `PRODUCTO = "PENALIZACION SEGUROS"` entonces `Family = "PENALIZACION SEGUROS"`)
→ `#400` `replace($Etapa de Gestión$,"EG-","")`
→ `#401` (`COD_PRODUCTO` = `Etapa de Gestión` si viene informada)
→ `#216` → `#217` → `#214` → `#213` → `#218` → **#220** → Concatenate

### 7.2 Fondos de Pensión — filtro #202
`#202` (`Family LIKE "Fondos de Pensión"`) → `#208` LEFT JOIN por `Family` + `SUBPRODUCTO2` = `Family` + `Description`
→ `#224` (si `MISSING Name` entonces `Name = SUBPRODUCTO2`)
→ `#212` → `#203` → `#210` → `#211` → `#205` → **#209** → Concatenate

### 7.3 Préstamos — filtro #198
`#198` (`Family LIKE "Préstamos*"`) → `#200 Cell Splitter` sobre **`COD_PRODUCTO`**, delimitador `-`,
6 columnas, sin eliminar la original → `#201` (descarta `COD_PRODUCTO_Arr[0]` y `[2]`, se queda con `[1]`)
→ `#190 Number to String` → `#191` LEFT JOIN por `Family` + `COD_PRODUCTO_Arr[1]` = `Family` + `ExternalId`
→ `#195` → `#197` → `#193` → `#196` → `#199` → **#194** → Concatenate

### 7.4 Certificados de Depósito y Cuentas de Ahorro/Cheques — filtro #185
`#185` (`Family IN ("Certificados de Depósito","Cuentas de Ahorro y Cheques")`) → `#187 Number to String`
→ `#186` **INNER JOIN** por `Family` + `Codigo_Categoria` = `Family` + `ExternalId`
(único join de familia con `includeLeftUnmatchedInOutput = false`)
→ `#189` **MANTIENE** solo `Validacion Minimo Requerido = "Cumple Minimo Requerido" AND Valor_Considerar_VCP > ""`
→ `#180` → `#182` → `#188` → `#183` → `#184` → `#181`
→ `#242` **DESCARTA** las filas con `ATTAINMENT_AMOUNT__C` y `MONTO_LOGRO_PARCIAL__C` ambos vacíos
→ Concatenate

> Este filtro `#189` es **la única diferencia de reglas** entre AGENCIAS y BANCA MAS aparte del
> `Filtros Temp`. Ver §10.

### 7.5 Financiamientos — filtro #172
`#172` (`Family = "Financiamientos"`) → `#173` INNER JOIN contra `Salesforce - Para Carga de Logros.csv`
(#61 → #60 → #65, que quitan los prefijos `GESTION-` y `340-`) por `COD_PRODUCTO` = `Gestión: Número de Gestión`
→ `#174` LEFT JOIN contra el catálogo por `Family` + `SUBPRODUCTO2` = `Family` + `Name`
→ `#229` (si `Producto = "131-Extrafin Balcon"` entonces `Name = "EXTRAFINANCIAMIENTO"`)
→ `#176` → `#178` → `#177` → `#179` → **#175** → Concatenate

### 7.6 Débitos Automáticos — filtro #68
`#68` (`Family = "Débitos Automáticos"`) → `#170` LEFT JOIN contra #65 por `COD_PRODUCTO` = `Gestión: Número de Gestión`
→ `#171` **INNER JOIN** contra el catálogo por `Family` + `SUBPRODUCTO2` = `Family` + `Name`
→ `#167` → `#169` → `#166` → `#168` → **#165** → Concatenate

### 7.7 Tarjetas de Crédito — filtro #23
`#23` (`Family = "Tarjetas de Crédito"`) → `#24` `substr($Grupo Afinidad$,0,3)` → columna `LOGO`
→ `#36` LEFT JOIN contra el catálogo por `Family` + `LOGO` = `Family` + `ProductCode`
→ `#141` LEFT JOIN contra ENTREGAS TC por `COD_PRODUCTO` = `Caso: Número de Gestión`
→ `#225` (si `MISSING Name` entonces `Name = LOGO`)
→ `#144` → `#151` → `#145` → `#152` → **#153** → Concatenate

Preparación de ENTREGAS TC (#139): `#140` quita el prefijo `GESTION-` de `Caso: Número de Gestión`;
`#143` **descarta** las filas sin ese campo; `#142` **mantiene** solo `Novedad: Nombre / Valor = "ALTA NUEVA"`.

### 7.8 Tarjetas de Crédito Adicional — filtro #154
`#154` (`Family = "Tarjetas de Crédito Adicional"`) → `#164` `replace($Grupo Afinidad$,"340 - ","")`
→ `#156` `substr($Grupo Afinidad$,0,3)` → `LOGO`
→ `#159` LEFT JOIN contra el catálogo (pasado por `#38`, que hace `replace($ExternalId$,"TAD","")`)
por `Family` + `LOGO` = `Family` + `ExternalId`
→ `#161` LEFT JOIN contra ENTREGAS TC deduplicado por `COD_PRODUCTO` = `Caso: Número de Gestión`
→ `#239` `replace($Etapa de Gestión$,"EG-","")` → `#240` antepone `00000` a `Numero cuenta`
→ `#160` → `#163` → `#158` → `#162` → **#155** → Concatenate

Rama de entregas para adicionales: `#235 GroupBy` deduplica ENTREGAS TC agrupando por 15 columnas
(`Id Gestion 360: Número de Gestión`, `Caso: Número de Gestión`, `# Orden de Empaque`, `Cuenta`,
`Doc. ID Destinatario`, `Producto Logo: Valor`, `Novedad: Nombre / Valor`, `Resolución`,
`Item de Entrega: Nombre / Valor`, …); `#157` **mantiene** solo `Novedad: Nombre / Valor = "ALTA ADICIONAL"`.

---

## 8. Patrón común de cierre de cada sub-rama

Salvo las variantes indicadas, las 8 sub-ramas terminan con la misma secuencia:

1. **Column Filter** — reduce a las columnas de trabajo.
2. **Rule Engine `ROLLUP_TO__C`** — presente en las 8:
   ```
   $COD_AGENCIA$ = $COD_AGENCIA_MAESTRO$ => $CODIGO DEL JEFE INMEDIATO$
   TRUE                                  => $CODIGO_JEFE_AGN$
   ```
   Si la agencia del movimiento coincide con la del maestro, sube al jefe inmediato; si no, al
   jefe de agencia calculado en §4.
3. **Rule Engine `REQUEST_NUMBER__C`** — `$COD_PRODUCTO$ > "" => ""` (en las sub-ramas que no lo
   toman de otra columna).
4. **Column Renamer** — mapeo a nombres Salesforce:

   | Origen | Destino |
   |---|---|
   | `COD_PRODUCTO` | `CUSTOMER_ID__C` |
   | `Family` | `FAMILIA_PRODUCTO_C` |
   | `COD_AGENCIA` | `BRANCH_UNIT_CODE__C` |
   | `COD_EMPLEADO` | `BRANCH_UNIT_BUSINESS_MEMBER__C` |
   | `PERFIL` | `ACCOUNT_NUMBER__C` |
   | `Name` | `PRODUCTO` |

   Variantes: en **Financiamientos** y **Débitos Automáticos** el `CUSTOMER_ID__C` sale de
   `Info_Cuenta` y el `REQUEST_NUMBER__C` de `Gestión: Número de Gestión`. En **Tarjetas de
   Crédito** salen de `Numero cuenta` y `COD_PRODUCTO`. En **Tarjetas de Crédito Adicional**,
   de `Numero cuenta` y `Etapa de Gestión`.
5. **Column Resorter** → **Column Filter final** con los 16 campos de salida.

---

## 9. Fase 6 — Cierre de la rama y salida

```
#222 Concatenate  ← #153, #155, #165, #175, #194, #209, #220, #242   (las 8 sub-ramas)
  ↓
#227 Number to String
  ↓
#377 Rule-based Row Filter  — DESCARTA las filas con ACCOUNT_NUMBER__C vacío
  ↓
#416 Joiner  — LEFT JOIN contra PRD - Export - User.csv (#226 → #452, que MANTIENE IsActive="true")
               por BRANCH_UNIT_BUSINESS_MEMBER__C = Codigo_Empleado__c; trae solo Username
  ↓
#417 Rule-based Row Filter  — DESCARTA las filas sin Username (empleado sin usuario Salesforce activo)
  ↓
#418 Column Filter  — vuelve a los 16 campos, descarta Username
  ↓
#455 Rule-based Row Filter  — DESCARTA las filas con ATTAINMENT_AMOUNT__C y ATTAINMENT_QUANTITY__C ambos vacíos
  ↓
#457 Concatenate  ← se une aquí con la rama BANCA MAS (#456)
  ↓
#230 Excel Writer → Salidas\Salesforce Grreenfield.xlsx
```

### Esquema de salida (16 campos)

`ACCOUNT_NUMBER__C`, `CUSTOMER_ID__C`, `ATTAINMENT_AMOUNT__C`, `ATTAINMENT_QUANTITY__C`,
`ATTAINMENT_QUANTITY_PARTIAL__C`, `BRANCH_UNIT_BUSINESS_MEMBER__C`, `CURRENCYISOCODE`,
`END_DATE__C`, `LAST_REPORT_DATE__C`, `MONTO_LOGRO_PARCIAL__C`, `FAMILIA_PRODUCTO_C`,
`PRODUCTO`, `START_DATE__C`, `REQUEST_NUMBER__C`, `BRANCH_UNIT_CODE__C`, `ROLLUP_TO__C`

---

## 10. Diferencias contra la rama BANCA MAS

Las dos ramas son estructuralmente idénticas: de los 154 nodos de AGENCIAS y los 158 de
BANCA MAS, **153 coinciden** en tipo y configuración. Las diferencias reales son cuatro:

| # | Diferencia | AGENCIAS | BANCA MAS |
|---|---|---|---|
| 1 | `Filtros Temp` `##233` | **Excluye** los dos puestos de Banca Más | **Se queda solo** con esos dos puestos |
| 2 | Filtro de mínimo requerido | `#189`: `Cumple Minimo Requerido` **AND `Valor_Considerar_VCP > ""`** | `#322`: solo `Cumple Minimo Requerido` |
| 3 | Tope de `MONTO_LOGRO_PARCIAL__C` | no existe | `#404`: `NOT $TARGET$ IN (13,14) => ""` |
| 4 | Tope de `ATTAINMENT_QUANTITY_PARTIAL__C` | no existe | `#405`: `NOT $TARGET$ IN (7,13,14) => ""` |

Además BANCA MAS tiene dos `String to Number` extra (`#406`, `#407`) al cierre de las sub-ramas
de Certificados/Cuentas y Tarjetas de Crédito.

---

## 11. Observaciones y puntos a confirmar

Siguiendo la convención del proyecto, estas dudas **no se resuelven aquí**; quedan listadas para
llevarlas a `preguntasfuncionales.md` (negocio) y `pendientestecnicos.md` (técnico).

**Funcionales**

1. **`FECHA_FIN` fuerza el día `31` literal.** `join(substr($FECHA_CORTE$,0,8),"31")` produce
   fechas como `2024-02-31` en meses de 30 días o en febrero. El `String to Date_Time ##32` que
   viene después tiene `cancel_on_fail = true`, así que en esos meses el nodo debería fallar.
   Hay que confirmar cuál es el último día que se espera del período.
2. **El desfase de −9 días se aplica solo a `FECHA_FIN`, no a `FECHA_INICIO`.** Si el flujo se
   corre dentro de los primeros 9 días de un mes, `FECHA_FIN` cae en el mes anterior y
   `FECHA_INICIO` en el mes en curso, quedando el fin antes del inicio. Confirmar si la intención
   es que ambas fechas sigan el mismo mes de referencia.
3. **`CURRENCYISOCODE` se fija en `"HNL"`** para toda fila con `FECHA_APERTURA` informada (#148),
   ignorando la normalización de `MONEDA` que se hizo justo antes en #84 (que sí distingue USD y
   EUR). Confirmar si los logros se reportan siempre en lempiras.
4. **`ATTAINMENT_AMOUNT__C` y `MONTO_LOGRO_PARCIAL__C` se calculan con la regla idéntica**
   (#149 y #150, ambos `Valor_Considerar_VCP` sobre la misma lista de productos). Confirmar si el
   parcial debería tener un cálculo propio.
5. **Interpretación de `PESO`**: se asume que menor `PESO` = mayor jerarquía, porque #429 ordena
   ascendente y #430 toma `First` como jefe de agencia. Confirmar con negocio.
6. **`CODIGODELJEFEINMEDIATO` se agrega con `Mean`** en el GroupBy #430. Promediar un código de
   empleado no tiene sentido de negocio; si dentro de una agencia hay más de un jefe inmediato, el
   resultado es un código inexistente. Confirmar el criterio esperado.

**Técnicos**

7. **Rutas locales de escritorio.** Las 9 entradas y la salida apuntan a
   `C:\Users\HN17842\Desktop\...` (con `HN17842` y `hn17842` mezclados según el nodo). Hay que
   definir el origen real de cada tabla en el destino de la migración.
8. **El archivo de salida se llama `Salesforce Grreenfield.xlsx`** — doble `r`. Confirmar si el
   nombre es intencional antes de replicarlo.
9. **`#231` (AGENCIAS) y `#294` (BANCA MAS) son `GroupBy` terminales** que no alimentan la salida:
   cuentan `FECHA_APERTURA`. Son nodos de control manual; decidir si se replican como validación.
10. **El `Cell Splitter #200` genera 6 columnas** de `COD_PRODUCTO` pero solo se usa `[1]`;
    `[0]` y `[2]` se descartan explícitamente y `[3]`–`[5]` quedan sin referencia. Confirmar el
    formato real del código antes de fijar el split.
