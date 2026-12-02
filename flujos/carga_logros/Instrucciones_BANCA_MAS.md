# CARGA_LOGROS_BI — Rama BANCA MAS

Documentación nodo por nodo de la rama **BANCA MAS** del workflow KNIME `CARGA_LOGROS_BI`.

Fuente autoritativa: `CARGA_LOGROS_BI (1).knwf` (`workflow.knime` + los `settings.xml` de cada
nodo). El SVG se usó solo como apoyo visual; no aporta reglas y no contiene anotaciones por nodo.

---

## 1. Qué hace el flujo

Toma la base mensual de productividad, la acota a los ejecutivos de **Banca Más**, la enriquece
con el maestro de colaboradores y el catálogo de productos de Salesforce, y produce el archivo de
**carga de logros** con el esquema de 16 campos que espera Salesforce.

El workflow completo tiene **314 nodos** repartidos en dos ramas paralelas e independientes:

| Rama | Nodos | Anotación en el lienzo |
|---|---|---|
| AGENCIAS | 154 | `AGENCIAS` (y ≈ 480) |
| BANCA MAS | 158 | `BANCA MAS` (y ≈ 3040) |

Las dos ramas **leen exactamente los mismos 9 archivos** y solo se juntan al final, en el
`Concatenate #457` que alimenta al único `Excel Writer #230`. Lo que las separa no es la fuente
sino un filtro por `PUESTO` (ver §5).

**Salida:** `C:\Users\hn17842\Desktop\Salesforce Greenfield\Salidas\Salesforce Grreenfield.xlsx`

---

## 2. Fuentes de datos

Las 9 fuentes de esta rama (todas bajo `C:\Users\HN17842\Desktop\Salesforce Greenfield\Entradas\`)
son **los mismos archivos que lee la rama AGENCIAS**, con nodos lectores propios:

| Nodo | Tipo | Archivo | Hoja |
|---|---|---|---|
| #287 | File Reader | `Salesforce - Para Carga de Logros.csv` | — |
| #306 | File Reader | `Base de productividad Leydi.csv` | — |
| #392 | File Reader | `Salesforce - PAF Originación AGN.csv` | — |
| #436 | Excel Reader | `MAESTRO CONSOLIDADO.xlsx` | `MAESTRO` |
| #438 | Excel Reader | `MAESTRO CONSOLIDADO.xlsx` | `PESO PUESTO` |
| #338 | Excel Reader | `familia de productos.xlsx` | `Hoja1` |
| #367 | CSV Reader | `PRD - Export - Product2.csv` | — |
| #285 | CSV Reader | `Salesforce - SC - ENTREGAS TC.csv` | — |
| #446 | File Reader | `PRD - Export - User.csv` | — |

`Base de productividad Leydi.csv` (#306) es la tabla base sobre la que se construye todo.

---

## 3. Fase 1 — Fechas del período y base de productividad

### 3.1 Metanodo `FECHAS #341`

Recibe la base de productividad (#306) y le agrega tres columnas constantes de tipo STRING, cuyos
valores vienen de variables de flujo producidas por el componente interno `Mes Anterior #32`:

| Nodo interno | Columna que crea |
|---|---|
| `Constant Value Column ##99` | `FECHA_FIN` |
| `Constant Value Column ##100` | `FECHA_CORTE` |
| `Constant Value Column ##101` | `FECHA_INICIO` |

### 3.2 Componente `Mes Anterior #32` — cómo se calculan las fechas

Idéntico al de la rama AGENCIAS. Parte de un `Date&Time Configuration ##23` cuyo parámetro es
`FECHA_CORTE`, con `use_default_exec_time = true`: **por defecto toma la fecha de ejecución**, y es
el único parámetro configurable del flujo (etiqueta en el diálogo: `LAST_REPORT_DATE__C`).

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

- **#392**: lectura de PAF Originación (el `replace` del prefijo `GESTION-` se aplica en la
  preparación previa al join).
- **#393 Joiner**: LEFT JOIN de la base con fechas (izq) contra PAF Originación (der).
  - Llave: `COD_PRODUCTO` = `Gestión: Número de Gestión`
  - `includeLeftUnmatchedInOutput = true`, `includeRightUnmatchedInOutput = false`
- **#411**: agrega `Etapa de Gestión` = `""` cuando `PRODUCTO > ""`.
- **#395**: agrega `EG` = si `SUBPRODUCTO = "PAF"` entonces `Etapa de Gestión: Nombre de Etapa de Gestión`.
- **#396**: reemplaza `Etapa de Gestión` = si `EG >= ""` entonces `EG`, si no `Etapa de Gestión`.
- **#397 Column Filter**: descarta `Etapa de Gestión: Nombre de Etapa de Gestión` y `EG`.
- **#399**: reemplaza `SUBPRODUCTO2` = si `SUBPRODUCTO = "PAF"` entonces `"PAF"`, si no `SUBPRODUCTO2`.

> Nota: el orden de `#411` y `#395` está invertido respecto de AGENCIAS (allí es #389 → #410), pero
> el resultado tras `#396` es el mismo.

### 3.4 Limpieza y normalización

- **#316 String Cleaner**: sobre las 11 columnas de importes
  (`MONTO_ORIGINAL`, `MONTO LPS`, `Valor_Considerar_VCP`, `Valor_Considerar_Apertura_Core`,
  `Saldo_Lps_Core_Anterior`, `Saldo_Lps_Core_Actual`, `Crecimiento_Lps_Core`,
  `Saldo_CDS_Lps_Anterior`, `Saldo_CDS_Lps_Actual`, `Saldo_Total_Lps_Anterior`,
  `Saldo_Total_Lps_Actual`) elimina los caracteres `-` y `,`, recorta espacios al inicio y al
  final, y colapsa espacios duplicados.
- **#317 String to Number**: convierte esas columnas a numérico.
- **#315 Rule Engine** — normaliza `MONEDA`:

  | Valor de entrada | Resultado |
  |---|---|
  | `DOLARES`, `DOLARES U.S.A.`, `USD` | `USD` |
  | `EUR`, `EUROS` | `EUR` |
  | `Lempira`, `LEMPIRAS`, `HNL` | `HNL` |

- **#346 Rule-based Row Filter**: **descarta** las filas con `FECHA_APERTURA` vacía.
- **#293**: `strip($SUBPRODUCTO2$)`.

### 3.5 Campos de logro

- **#279**: agrega `ATTAINMENT_QUANTITY__C = 1` si `PRODUCTO IN ("Tarjeta Adicional","Tarjeta de Crédito","Debito Automatico")`.
- **#278**: agrega `ATTAINMENT_QUANTITY_PARTIAL__C = 1` con la misma condición.
- **#383**: renombra `CODIGODELJEFEINMEDIATO` → `CODIGO DEL JEFE INMEDIATO`.
- **#281**: agrega `CURRENCYISOCODE = "HNL"` para toda fila con `FECHA_APERTURA > ""`.
- **#280**: agrega `ATTAINMENT_AMOUNT__C = Valor_Considerar_VCP` para
  `CDs / Plazos Fijos`, `Cuentas Cheques / Corriente`, `Extrafinanciamiento`, `Pensiones`,
  `Pil Turbo`, `Préstamos`, `Prestamos Emprendedor`, `SEGUROS`, `Penalizacion Seguros`.
- **#271**: agrega `MONTO_LOGRO_PARCIAL__C` con exactamente la misma regla.
- **#290**: `string(join("00000",string($Numero cuenta$)))` — antepone `00000` al número de cuenta.
- **#409 Rule-based Row Filter**: **descarta** las filas con `Estrategia_TC = "RRVAL"`.
- **#413 Column Renamer**: `FECHA_CORTE → LAST_REPORT_DATE__C`, `FECHA_FIN → END_DATE__C`,
  `FECHA_INICIO → START_DATE__C`.

---

## 4. Fase 2 — Maestro consolidado y jefe de agencia

- **#436** lee la hoja `MAESTRO`; **#460 / #461** hacen un round-trip String→Number→String.
- **#433**: marca `CATEGORIA = "Excluir"` cuando `COMENTARIO LIKE "*Vacaciones*"`.
- **#435**: **descarta** las filas marcadas como `Excluir` (colaboradores de vacaciones).
- **#438** lee la hoja `PESO PUESTO`.
- **#437 Joiner**: INNER JOIN por `PUESTO`; del lado derecho solo entra `PESO`.
- **#441 Sorter**: ordena por `PESO` ascendente, luego `CODIGOAGENCIAT24` ascendente.
- **#434 GroupBy**: agrupa por **`CODIGOAGENCIAT24`**, con agregación `First` sobre todas las
  columnas del maestro y `Mean` sobre `CODIGODELJEFEINMEDIATO`.
  Como viene ordenado por `PESO` ascendente, `First` se queda con el colaborador de **menor
  PESO** de cada agencia: ese es el jefe de agencia.
- **#439**: renombra `CODIGOEMPLEADO` → `CODIGO_JEFE_AGN`.
- **#440 Column Filter**: deja solo `CODIGO_JEFE_AGN` y `CODIGOAGENCIAT24`.
- **#344 Joiner**: LEFT JOIN de la base (izq) contra ese par, por
  `COD_AGENCIA` = `CODIGOAGENCIAT24`; del lado derecho solo entra `CODIGO_JEFE_AGN`.

---

## 5. Fase 3 — `Filtros Temp #304`: el discriminador de la rama

Este metanodo es **lo único que distingue BANCA MAS de AGENCIAS**. Tres filtros encadenados:

| Nodo interno | Regla | Efecto |
|---|---|---|
| `##233` | `$PUESTO$ IN ("EJECUTIVO DE NEGOCIO BANCA MAS ATENCION A COLABORADORES", "EJECUTIVO DE NEGOCIOS BANCA MAS")` | **MANTIENE** solo las filas que cumplen |
| `##234` | `MISSING $COD_EMPLEADO$` | **DESCARTA** las filas que cumplen |
| `##235` | `$PRODUCTO$ IN ("Cliente Digital","Cliente Nuevo Bca +","Cuenta Referida")` | **DESCARTA** las filas que cumplen |

En BANCA MAS `##233` se queda **solo** con los dos puestos de Banca Más. En la rama AGENCIAS el
mismo nodo está configurado al revés (`include = false`), es decir los **excluye**. Los otros dos
filtros son idénticos en ambas ramas.

Después: **#337 / #372 / #373** aplican `strip(upperCase(...))` a `PRODUCTO`, `SUBPRODUCTO` y
`SUBPRODUCTO2` respectivamente.

---

## 6. Fase 4 — Familia de productos

- **#338** lee `familia de productos.xlsx`; **#342 / #334 / #335 / #336** normalizan con
  `strip(upperCase(...))` sobre `SUBPRODUCTO2`, `SUBPRODUCTO` y `PRODUCTO` para que las llaves
  del join coincidan con las ya normalizadas en #337–#373.
- **#312 Joiner**: LEFT JOIN por la terna **`PRODUCTO` + `SUBPRODUCTO` + `SUBPRODUCTO2`**;
  del lado derecho entran `Family` y `Tipo`.
- Cuatro Rule Engine rellenan los huecos que el catálogo no cubre:

| Nodo | Regla |
|---|---|
| #300 | `MISSING Family AND PRODUCTO = "TARJETA DE CRÉDITO"` → `Family = "Tarjetas de Crédito"` |
| #314 | `MISSING Family AND PRODUCTO = "SEGUROS"` → `Family = "Seguros"` |
| #303 | `MISSING Tipo AND PRODUCTO = "SEGUROS"` → `Tipo = "Monto"` |
| #298 | `MISSING Tipo AND PRODUCTO = "TARJETA DE CRÉDITO"` → `Tipo = "Cantidad"` |

**#298 es el punto de bifurcación**: de él salen las 8 sub-ramas por familia (y además
`#294 GroupBy`, un contador de control que no alimenta la salida).

---

## 7. Fase 5 — Las 8 sub-ramas por familia

Todas comparten el mismo patrón de cierre, descrito en §8. El catálogo de productos
(`PRD - Export - Product2.csv`, #367) pasa antes por **#260**, que **mantiene** solo
`IsActive = "true"`.

### 7.1 Seguros — filtro #358
`#358` (Family = "Seguros") → `#291` (si `SUBPRODUCTO = "PAF"` entonces `SUBPRODUCTO2 = "PLAN ALERTA FICOHSA"`)
→ `#370` LEFT JOIN por `Family` + `SUBPRODUCTO2` = `Family` + `Description`
→ `#299` (si `PRODUCTO = "PENALIZACION SEGUROS"` entonces `Family = "PENALIZACION SEGUROS"`)
→ `#402` `replace($Etapa de Gestión$,"EG-","")`
→ `#403` (`COD_PRODUCTO` = `Etapa de Gestión` si viene informada)
→ `#369` → `#368` → `#359` → `#355` → `#371` → **#318** → Concatenate

### 7.2 Fondos de Pensión — filtro #250
`#250` (`Family LIKE "Fondos de Pensión"`) → `#262` LEFT JOIN por `Family` + `SUBPRODUCTO2` = `Family` + `Description`
→ `#324` (si `MISSING Name` entonces `Name = SUBPRODUCTO2`)
→ `#356` → `#253` → `#353` → `#351` → `#261` → **#263** → Concatenate

### 7.3 Préstamos — filtro #295
`#295` (`Family LIKE "Préstamos*"`) → `#246 Cell Splitter` sobre **`COD_PRODUCTO`**, delimitador `-`,
6 columnas, sin eliminar la original → `#252` (descarta `COD_PRODUCTO_Arr[0]` y `[2]`, se queda con `[1]`)
→ `#305 Number to String` → `#307` LEFT JOIN por `Family` + `COD_PRODUCTO_Arr[1]` = `Family` + `ExternalId`
→ `#311` → `#296` → `#309` → `#310` → `#301` → **#308** → Concatenate

### 7.4 Certificados de Depósito y Cuentas de Ahorro/Cheques — filtro #332
`#332` (`Family IN ("Certificados de Depósito","Cuentas de Ahorro y Cheques")`) → `#319 Number to String`
→ `#320` **INNER JOIN** por `Family` + `Codigo_Categoria` = `Family` + `ExternalId`
→ `#322` **MANTIENE** solo `Validacion Minimo Requerido = "Cumple Minimo Requerido"`
→ **`#404`** — exclusivo de esta rama:
```
NOT $TARGET$ IN (13,14) => ""
TRUE                    => $MONTO_LOGRO_PARCIAL__C$
```
es decir, **anula `MONTO_LOGRO_PARCIAL__C` salvo para los TARGET 13 y 14**
→ `#329` → `#331` → `#323` → `#330` → `#333` → `#328`
→ `#289` **DESCARTA** las filas con `ATTAINMENT_AMOUNT__C` y `MONTO_LOGRO_PARCIAL__C` ambos vacíos
→ `#406 String to Number` → Concatenate

### 7.5 Financiamientos — filtro #361
`#361` (`Family = "Financiamientos"`) → `#364` INNER JOIN contra `Salesforce - Para Carga de Logros.csv`
(#287 → #286 → #288, que quitan los prefijos `GESTION-` y `340-`) por `COD_PRODUCTO` = `Gestión: Número de Gestión`
→ `#363` LEFT JOIN contra el catálogo por `Family` + `SUBPRODUCTO2` = `Family` + `Name`
→ `#345` (si `Producto = "131-Extrafin Balcon"` entonces `Name = "EXTRAFINANCIAMIENTO"`)
→ `#349` → `#352` → `#354` → `#357` → **#350** → Concatenate

### 7.6 Débitos Automáticos — filtro #284
`#284` (`Family = "Débitos Automáticos"`) → `#360` LEFT JOIN contra #288 por `COD_PRODUCTO` = `Gestión: Número de Gestión`
→ `#362` **INNER JOIN** contra el catálogo por `Family` + `SUBPRODUCTO2` = `Family` + `Name`
→ `#247` → `#249` → `#248` → `#251` → **#244** → Concatenate

### 7.7 Tarjetas de Crédito — filtro #365
`#365` (`Family = "Tarjetas de Crédito"`) → `#366` `substr($Grupo Afinidad$,0,3)` → columna `LOGO`
→ `#258` LEFT JOIN contra el catálogo por `Family` + `LOGO` = `Family` + `ProductCode`
→ **`#405`** — exclusivo de esta rama:
```
NOT $TARGET$ IN (7,13,14) => ""
TRUE                      => $ATTAINMENT_QUANTITY_PARTIAL__C$
```
es decir, **anula `ATTAINMENT_QUANTITY_PARTIAL__C` salvo para los TARGET 7, 13 y 14**
→ `#282` LEFT JOIN contra ENTREGAS TC por `COD_PRODUCTO` = `Caso: Número de Gestión`
→ `#327` (si `MISSING Name` entonces `Name = LOGO`)
→ `#277` → `#273` → `#276` → `#272` → `#265` → `#407 String to Number` → Concatenate

Preparación de ENTREGAS TC (#285): `#283` quita el prefijo `GESTION-` de `Caso: Número de Gestión`;
`#274` **descarta** las filas sin ese campo; `#275` **mantiene** solo `Novedad: Nombre / Valor = "ALTA NUEVA"`.

### 7.8 Tarjetas de Crédito Adicional — filtro #264
`#264` (`Family = "Tarjetas de Crédito Adicional"`) → `#245` `replace($Grupo Afinidad$,"340 - ","")`
→ `#266` `substr($Grupo Afinidad$,0,3)` → `LOGO`
→ `#270` LEFT JOIN contra el catálogo (pasado por `#259`, que hace `replace($ExternalId$,"TAD","")`)
por `Family` + `LOGO` = `Family` + `ExternalId`
→ `#254` LEFT JOIN contra ENTREGAS TC deduplicado por `COD_PRODUCTO` = `Caso: Número de Gestión`
→ `#313` `replace($Etapa de Gestión$,"EG-","")` → `#292` antepone `00000` a `Numero cuenta`
→ `#255` → `#256` → `#268` → `#257` → **#267** → Concatenate

Rama de entregas para adicionales: `#302 GroupBy` deduplica ENTREGAS TC agrupando por 15 columnas
(`Id Gestion 360: Número de Gestión`, `Caso: Número de Gestión`, `# Orden de Empaque`, `Cuenta`,
`Doc. ID Destinatario`, `Producto Logo: Valor`, `Novedad: Nombre / Valor`, `Resolución`,
`Item de Entrega: Nombre / Valor`, …); `#269` **mantiene** solo `Novedad: Nombre / Valor = "ALTA ADICIONAL"`.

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
#321 Concatenate  ← #244, #263, #267, #308, #318, #350, #406, #407   (las 8 sub-ramas)
  ↓
#340 Number to String
  ↓
#376 Rule-based Row Filter  — DESCARTA las filas con ACCOUNT_NUMBER__C vacío
  ↓
#445 Joiner  — LEFT JOIN contra PRD - Export - User.csv (#446 → #454, que MANTIENE IsActive="true")
               por BRANCH_UNIT_BUSINESS_MEMBER__C = Codigo_Empleado__c; trae solo Username
  ↓
#444 Rule-based Row Filter  — DESCARTA las filas sin Username (empleado sin usuario Salesforce activo)
  ↓
#443 Column Filter  — vuelve a los 16 campos, descarta Username
  ↓
#456 Rule-based Row Filter  — DESCARTA las filas con ATTAINMENT_AMOUNT__C y ATTAINMENT_QUANTITY__C ambos vacíos
  ↓
#457 Concatenate  ← se une aquí con la rama AGENCIAS (#455)
  ↓
#230 Excel Writer → Salidas\Salesforce Grreenfield.xlsx
```

### Esquema de salida (16 campos)

`ACCOUNT_NUMBER__C`, `CUSTOMER_ID__C`, `ATTAINMENT_AMOUNT__C`, `ATTAINMENT_QUANTITY__C`,
`ATTAINMENT_QUANTITY_PARTIAL__C`, `BRANCH_UNIT_BUSINESS_MEMBER__C`, `CURRENCYISOCODE`,
`END_DATE__C`, `LAST_REPORT_DATE__C`, `MONTO_LOGRO_PARCIAL__C`, `FAMILIA_PRODUCTO_C`,
`PRODUCTO`, `START_DATE__C`, `REQUEST_NUMBER__C`, `BRANCH_UNIT_CODE__C`, `ROLLUP_TO__C`

---

## 10. Diferencias contra la rama AGENCIAS

Las dos ramas son estructuralmente idénticas: de los 158 nodos de BANCA MAS y los 154 de
AGENCIAS, **153 coinciden** en tipo y configuración. Las diferencias reales son cuatro:

| # | Diferencia | BANCA MAS | AGENCIAS |
|---|---|---|---|
| 1 | `Filtros Temp` `##233` | **Se queda solo** con los dos puestos de Banca Más | **Excluye** esos dos puestos |
| 2 | Filtro de mínimo requerido | `#322`: solo `Cumple Minimo Requerido` | `#189`: `Cumple Minimo Requerido` **AND `Valor_Considerar_VCP > ""`** |
| 3 | Tope de `MONTO_LOGRO_PARCIAL__C` | `#404`: `NOT $TARGET$ IN (13,14) => ""` | no existe |
| 4 | Tope de `ATTAINMENT_QUANTITY_PARTIAL__C` | `#405`: `NOT $TARGET$ IN (7,13,14) => ""` | no existe |

Los dos `String to Number` extra (`#406`, `#407`) al cierre de las sub-ramas de
Certificados/Cuentas y Tarjetas de Crédito también son exclusivos de esta rama.

---

## 11. Observaciones y puntos a confirmar

Siguiendo la convención del proyecto, estas dudas **no se resuelven aquí**; quedan listadas para
llevarlas a `preguntasfuncionales.md` (negocio) y `pendientestecnicos.md` (técnico).

**Funcionales**

1. **Los `TARGET` están escritos a mano en dos reglas distintas y con listas distintas:**
   `#404` usa `(13,14)` para `MONTO_LOGRO_PARCIAL__C` y `#405` usa `(7,13,14)` para
   `ATTAINMENT_QUANTITY_PARTIAL__C`. Confirmar qué significan esos códigos, por qué el 7 aplica
   solo al de cantidad, y si la lista debería vivir en una tabla parametrizable.
2. **El filtro de mínimo requerido es más laxo que en AGENCIAS.** `#322` no exige
   `Valor_Considerar_VCP > ""`, así que aquí pasan filas sin valor a considerar que en AGENCIAS
   se descartarían. Confirmar si es intencional.
3. **`FECHA_FIN` fuerza el día `31` literal.** `join(substr($FECHA_CORTE$,0,8),"31")` produce
   fechas como `2024-02-31` en meses de 30 días o en febrero. El `String to Date_Time ##32` que
   viene después tiene `cancel_on_fail = true`, así que en esos meses el nodo debería fallar.
   Hay que confirmar cuál es el último día que se espera del período.
4. **El desfase de −9 días se aplica solo a `FECHA_FIN`, no a `FECHA_INICIO`.** Si el flujo se
   corre dentro de los primeros 9 días de un mes, `FECHA_FIN` cae en el mes anterior y
   `FECHA_INICIO` en el mes en curso, quedando el fin antes del inicio. Confirmar si la intención
   es que ambas fechas sigan el mismo mes de referencia.
5. **`CURRENCYISOCODE` se fija en `"HNL"`** para toda fila con `FECHA_APERTURA` informada (#281),
   ignorando la normalización de `MONEDA` que se hizo justo antes en #315 (que sí distingue USD y
   EUR). Confirmar si los logros se reportan siempre en lempiras.
6. **`ATTAINMENT_AMOUNT__C` y `MONTO_LOGRO_PARCIAL__C` se calculan con la regla idéntica**
   (#280 y #271, ambos `Valor_Considerar_VCP` sobre la misma lista de productos), y solo después
   `#404` diferencia el parcial. Confirmar si el parcial debería tener un cálculo propio.
7. **Interpretación de `PESO`**: se asume que menor `PESO` = mayor jerarquía, porque #441 ordena
   ascendente y #434 toma `First` como jefe de agencia. Confirmar con negocio.
8. **`CODIGODELJEFEINMEDIATO` se agrega con `Mean`** en el GroupBy #434. Promediar un código de
   empleado no tiene sentido de negocio; si dentro de una agencia hay más de un jefe inmediato, el
   resultado es un código inexistente. Confirmar el criterio esperado.
9. **La rama usa el maestro de agencias (`CODIGOAGENCIAT24`) para asignar el `ROLLUP_TO__C`**
   aunque se trate de ejecutivos de Banca Más. Confirmar si la jerarquía de Banca Más debe
   resolverse contra la agencia o contra una estructura propia.

**Técnicos**

10. **Rutas locales de escritorio.** Las 9 entradas y la salida apuntan a
    `C:\Users\HN17842\Desktop\...` (con `HN17842` y `hn17842` mezclados según el nodo). Hay que
    definir el origen real de cada tabla en el destino de la migración.
11. **El archivo de salida se llama `Salesforce Grreenfield.xlsx`** — doble `r`. Confirmar si el
    nombre es intencional antes de replicarlo.
12. **Ambas ramas leen los mismos 9 archivos por duplicado**, con 18 nodos lectores en total. En
    la migración conviene leer cada fuente una sola vez y derivar las dos ramas del mismo
    DataFrame.
13. **`#294` (BANCA MAS) y `#231` (AGENCIAS) son `GroupBy` terminales** que no alimentan la salida:
    cuentan `FECHA_APERTURA`. Son nodos de control manual; decidir si se replican como validación.
14. **El `Cell Splitter #246` genera 6 columnas** de `COD_PRODUCTO` pero solo se usa `[1]`;
    `[0]` y `[2]` se descartan explícitamente y `[3]`–`[5]` quedan sin referencia. Confirmar el
    formato real del código antes de fijar el split.
15. **El round-trip de tipos del maestro está invertido respecto de AGENCIAS**: aquí es
    `#460 String to Number` → `#461 Number to String`, allá es `Number to String` → `String to
    Number`. Verificar que ambas ramas terminen con el mismo tipo en las llaves de join.
