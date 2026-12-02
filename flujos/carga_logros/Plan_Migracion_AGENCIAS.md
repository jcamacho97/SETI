# Plan de migración — CARGA_LOGROS_BI / rama AGENCIAS

Plan por fases para migrar los **154 nodos** de la rama AGENCIAS a un notebook PySpark de Fabric.

- Documentación de referencia: [Instrucciones_AGENCIAS.md](Instrucciones_AGENCIAS.md)
- Mapeo de fuentes: `Mapeo_Fuentes_CARGA_LOGROS_AGENCIAS.xlsx`
- Esquema del lakehouse: **`ARCHIVOS_CARGA_LOGROS`**
- Dudas abiertas: [preguntasfuncionales.md](preguntasfuncionales.md) (15) · [pendientestecnicos.md](pendientestecnicos.md) (16)

---

## Convenciones

| Tema | Convención |
|---|---|
| Esquema | `ARCHIVOS_CARGA_LOGROS` (otros flujos del proyecto usan `ARCHIVOS_KNIME`) |
| Tabla | `ARCHIVOS_CARGA_LOGROS.<minúsculas_con_guion_bajo>`, sin tildes ni espacios |
| DataFrame de fuente | `df_<nombre corto>` — ej. `df_maestro`, `df_paf` |
| DataFrame intermedio | `df_<número del nodo KNIME>` — ej. `df_112`, `df_222` |
| Celdas markdown | Encabezan cada bloque nombrando los nodos que reproduce: `## Nodos 41, 42 - ...` |
| Comentarios en código | Pocos: solo discrepancias contra el KNIME, supuestos o preguntas abiertas |
| Preguntas | No se resuelven sobre la marcha; se acumulan en [preguntasfuncionales.md](preguntasfuncionales.md) y [pendientestecnicos.md](pendientestecnicos.md) |

---

## Baseline de validación

Hay **dos referencias distintas** y conviene no confundirlas.

### 1. Conteos guardados en el `.knwf`

Cada nodo ejecutado guarda su `port_object_summary` con filas y columnas de la última corrida.
Pero esa corrida usó **un extracto anterior** al que hay hoy en `fuentes/`: de las 9 fuentes, 6
cambiaron de contenido.

| Fuente | Corrida del `.knwf` | CSV actual |
|---|---|---|
| base_productividad | 47.002 | 47.002 |
| peso_puesto | 4 | 4 |
| product_sf | 1.496 | 1.496 |
| carga_de_logros | 657.085 | 663.068 |
| paf_originacion_agn | 3.743 | 3.958 |
| maestro_consolidado | 1.477 | 1.566 |
| sc_entregas_tc | 9.071 | 10.468 |
| user_sf | 2.079 | 2.083 |
| familia_productos | 149 | 155 |

`base_productividad` coincide en total (47.002) pero **no en contenido**: el export se rellena con
líneas de puras comas y solo 13.207 filas traen datos. Por eso los conteos aguas abajo difieren.

### 2. Conteos del extracto actual

Calculados con una implementación de referencia en pandas sobre los CSV de `fuentes/`. **Estos
son los que hay que usar para cerrar cada fase.**

| Punto de corte | Nodo | `.knwf` (extracto viejo) | Extracto actual | Cols |
|---|---|---|---|---|
| Base leída | #1 | 47.002 | 47.002 | 75 |
| Tras descartar `FECHA_APERTURA` vacía | #108 | 9.411 | **13.206** | 79 |
| Fin Fase 1 | #412 | 9.409 | **13.203** | 84 |
| Jefe de agencia calculado | #97 | 112 | **112** | 2 |
| Tras join con maestro | #95 | 9.409 | **13.203** | 85 |
| Tras `Filtros Temp` | #236 | — | **8.462** | — |
| Punto de bifurcación | #112 | 5.949 | **8.463** | 87 |
| Concatenate de sub-ramas | #222 | 4.035 | por calcular | 16 |
| Fin de la rama AGENCIAS | #455 | 3.830 | por calcular | 16 |

**#97 = 112 en ambos extractos**: el número de agencias es estable y es el mejor control de la
Fase 2.

**Los conteos de columnas son estables entre extractos** y son el control más confiable de las
fases 1 a 3.

### 3. Salida real de referencia

`Insumos/2026.08.11 CARGA_LOGROS_BI PRD.xlsx` es una salida real del flujo (5.773 filas, 16
columnas, AGENCIAS + BANCA MAS). Sirve para validar formatos y reglas, no conteos:

- `LAST_REPORT_DATE__C` = `2026-08-11 00:00:00` (fecha de ejecución)
- `START_DATE__C` = `2026-08-01 00:00:00`, `END_DATE__C` = `2026-08-31 00:00:00`
- `CURRENCYISOCODE` = `HNL` en el 100 % de las filas
- `CUSTOMER_ID__C` = `0000062506039318226` (confirma el prefijo `00000` del nodo #241)
- `REQUEST_NUMBER__C` vacío en 4.743 de 5.773 filas

### 4. Filas que nunca llegan a la salida

Con el extracto actual, de las **8.463** filas del punto de bifurcación #112:

| Destino | Filas |
|---|---|
| Cuentas de Ahorro y Cheques | 4.328 |
| Seguros | 1.939 |
| Tarjetas de Crédito | 364 |
| Financiamientos | 330 |
| Débitos Automáticos | 277 |
| Préstamos | 204 |
| Certificados de Depósito | 41 |
| Fondos de Pensión | 38 |
| **Sin sub-rama que las recoja** | **941** |

Las 941 se pierden en silencio: 936 con `Family = "Cliente Nuevo Bca +"` y 5 sin `Family`.
Ninguno de los 8 filtros de familia las captura, así que no llegan al Concatenate.

> **Corrección a lo documentado antes.** Se había asumido que `Filtros Temp ##235` descartaba las
> familias `Cliente Digital`, `Cliente Nuevo Bca +` y `Cuenta Referida`. No es así: ese filtro
> actúa sobre **`PRODUCTO`**, no sobre `Family`. El catálogo mapea `PRODUCTO = "Cliente Nuevo"`
> (que el filtro no excluye) a `Family = "Cliente Nuevo Bca +"`, y esas filas quedan huérfanas.
> Es una pregunta funcional abierta: hay que confirmar si deben descartarse o si falta una
> sub-rama.

Además **`Tarjetas de Crédito Adicional` no tiene ninguna fila** en este extracto, lo que explica
que esa sub-rama diera 0 en la corrida del `.knwf`.

## Fases

### Fase 0 — Fuentes  ✅ mapeo cerrado · ✅ notebook listo · ⬜ ejecución pendiente

Las 9 fuentes están identificadas y validadas contra el esquema que declara el KNIME.
El notebook de carga es [nb_ingesta_fuentes.ipynb](nb_ingesta_fuentes.ipynb) (8 tablas; `maestro_consolidado` ya está cargado).

| Tabla | DataFrame | Archivo |
|---|---|---|
| `base_productividad` | `df_base_productividad` | Base_productividad.csv |
| `carga_de_logros` | `df_carga_logros` | Carga_de_Logros.csv |
| `maestro_consolidado` | `df_maestro` | Maestro_Consolidado.csv |
| `peso_puesto` | `df_peso_puesto` | Peso_Puesto.csv |
| `paf_originacion_agn` | `df_paf` | PAF_Originacion_AGN.csv |
| `sc_entregas_tc` | `df_entregas_tc` | SC_ENTREGAS_TC.csv |
| `product_sf` | `df_product_sf` | product_sf.csv |
| `user_sf` | `df_user_sf` | User_sf.csv |
| `familia_productos` | `df_familia_productos` | familia_productos.csv |

**Pendientes de la ingesta**

- Parametrizar **encoding por archivo**: `Carga_de_Logros`, `PAF_Originacion_AGN` y
  `SC_ENTREGAS_TC` son CP1252; el resto UTF-8 con BOM.
- Parametrizar **delimitador**: `Maestro_Consolidado`, `Peso_Puesto` y `familia_productos` usan `;`.
- `familia_productos` ya fue convertido de XLSX a CSV: las 9 fuentes son CSV.
- Decidir si `maestro_consolidado` se reutiliza desde `ARCHIVOS_KNIME` o se crea copia propia.
- Proyectar columnas en la carga: `user_sf` trae 189 y solo se usan 3
  (`Codigo_Empleado__c`, `IsActive`, `Username`); `carga_de_logros` son 71 MB para 5 columnas.

**Criterio de cierre:** las 9 tablas leíbles con `spark.read.table` y con el conteo de filas
esperado.

---

### Fase 1 — Base de productividad y fechas  (27 nodos)  ✅ notebook listo

Notebook: [nb_agencias_fase1.ipynb](nb_agencias_fase1.ipynb)

**Nodos:** #1, #106 (+ componente `Mes Anterior`), #385, #386, #387, #389, #410, #390, #391,
#398, #86, #87, #84, #108, #110, #146, #147, #382, #148, #149, #150, #241, #408, #412,
#61, #60, #65

**Qué se construye**

1. Metanodo `FECHAS`: `FECHA_CORTE` (parámetro, por defecto fecha de ejecución), `FECHA_INICIO`
   (día 01 del mes de corte) y `FECHA_FIN` (día 31 del mes de corte − 9 días).
2. Join con PAF Originación y resolución de `Etapa de Gestión` para `SUBPRODUCTO = "PAF"`.
3. Limpieza de las 11 columnas de importes y conversión a numérico.
4. Normalización de `MONEDA` (USD / EUR / HNL).
5. Campos de logro: `ATTAINMENT_QUANTITY__C`, `ATTAINMENT_QUANTITY_PARTIAL__C`,
   `CURRENCYISOCODE`, `ATTAINMENT_AMOUNT__C`, `MONTO_LOGRO_PARCIAL__C`.
6. Renombrado de fechas a `START_DATE__C` / `END_DATE__C` / `LAST_REPORT_DATE__C`.

**Validación (extracto actual):** #391 = 47.002×79 → #108 = **13.206**×79 → **#412 = 13.203×84**
(en el `.knwf`: 9.411 y 9.409, con el extracto viejo)

**Riesgo:** la lógica de fechas tiene dos observaciones abiertas (día `31` literal y desfase de
−9 días solo en `FECHA_FIN`). Ver §11 de las Instrucciones. **Resolver antes de cerrar la fase**,
porque todo el período de reporte depende de esto.

---

### Fase 2 — Maestro consolidado y jefe de agencia  (12 nodos)  ✅ notebook listo

**Nodos:** #426, #458, #459, #431, #432, #427, #428, #429, #430, #96, #97, #95

**Qué se construye**

1. Exclusión de colaboradores en vacaciones (`COMENTARIO LIKE "*Vacaciones*"`).
2. Join con `peso_puesto` por `PUESTO` para traer `PESO`.
3. Orden por `PESO` ascendente y `GroupBy` por `CODIGOAGENCIAT24` tomando `First`:
   así se elige el jefe de cada agencia → `CODIGO_JEFE_AGN`.
4. Join contra la base por `COD_AGENCIA = CODIGOAGENCIAT24`.

**Validación (extracto actual):** **#97 = 112×2** (una fila por agencia, igual que en el `.knwf`) y **#95 = 13.203×85**

**Riesgo:** el `GroupBy` agrega `CODIGODELJEFEINMEDIATO` con `Mean`, lo que promedia códigos de
empleado. Confirmar el criterio antes de replicarlo.

---

### Fase 3 — Filtros de rama y familia de productos  (14 nodos)  ✅ notebook listo

**Nodos:** #236 (`Filtros Temp`), #19, #20, #21, #107, #109, #16, #17, #18, #6, #111, #238,
#237, #112

**Qué se construye**

1. `Filtros Temp`: **excluye** los dos puestos de Banca Más, descarta `COD_EMPLEADO` vacío y
   descarta los productos `Cliente Digital`, `Cliente Nuevo Bca +` y `Cuenta Referida`.
2. Normalización `strip(upperCase(...))` de `PRODUCTO`, `SUBPRODUCTO`, `SUBPRODUCTO2` en ambos
   lados del join.
3. Join con `familia_productos` por la terna → aporta `Family` y `Tipo`.
4. Cuatro reglas de relleno para Tarjetas de Crédito y Seguros.

**Validación (extracto actual):** `Filtros Temp` #236 = **8.462** filas y **#112 = 8.463×87**
(la fila extra la produce una terna duplicada en el catálogo, ver pregunta funcional 4)
(en el `.knwf`: 5.949)

**Hito:** `df_112` es el punto de bifurcación. Todas las fases siguientes parten de este
DataFrame, así que conviene **persistirlo/cachearlo** y cerrar la fase con él verificado.

---

### Fase 4 — Sub-ramas A: catálogo por `Description`  (21 nodos)

Las dos sub-ramas que hacen join contra `product_sf` por `Family + SUBPRODUCTO2 = Family + Description`.

| Sub-rama | Nodos | Cierre | Baseline |
|---|---|---|---|
| Seguros | #215 → #220 (12 nodos) | #220 | **1.436×16** |
| Fondos de Pensión | #202 → #209 (9 nodos) | #209 | **0×16** ⚠ |

**Riesgo:** Fondos de Pensión dio 0 filas en la última corrida. Validar contra 0 no prueba nada;
conviene confirmar con negocio si es lo esperado para ese período o conseguir una corrida con
datos.

---

### Fase 5 — Sub-ramas B: catálogo por `ExternalId`  (22 nodos)

Las dos que requieren transformar la llave antes de cruzar contra `product_sf`.

| Sub-rama | Nodos | Particularidad | Cierre | Baseline |
|---|---|---|---|---|
| Préstamos | #198 → #194 (11 nodos) | `Cell Splitter` de `COD_PRODUCTO` por `-`, usa `[1]` | #194 | **130×16** |
| Certificados y Cuentas | #185 → #242 (11 nodos) | INNER JOIN + filtro de mínimo requerido | #242 | **1.689×16** |

**Nota:** Certificados/Cuentas es la única sub-rama con el filtro
`Cumple Minimo Requerido AND Valor_Considerar_VCP > ""` (#189), que en BANCA MAS es más laxo.

---

### Fase 6 — Sub-ramas C: dependientes de `carga_de_logros`  (17 nodos)

| Sub-rama | Nodos | Cierre | Baseline |
|---|---|---|---|
| Financiamientos | #172 → #175 (9 nodos) | #175 | **326×16** |
| Débitos Automáticos | #68 → #165 (8 nodos) | #165 | **213×16** |

Ambas cruzan primero contra `carga_de_logros` por `COD_PRODUCTO = Gestión: Número de Gestión`
(previo `replace` de los prefijos `GESTION-` y `340-`) y después contra `product_sf` por
`Family + SUBPRODUCTO2 = Family + Name`.

En esta fase se implementan también los nodos auxiliares #61, #60, #65 si no se hicieron en la
Fase 1.

---

### Fase 7 — Sub-ramas D: tarjetas y `sc_entregas_tc`  (22 nodos)

| Sub-rama | Nodos | Cierre | Baseline |
|---|---|---|---|
| Tarjetas de Crédito | #23 → #153 (10 nodos) | #153 | **241×16** |
| Tarjetas de Crédito Adicional | #154 → #155 (12 nodos) | #155 | **0×13** ⚠ |

Incluye la preparación de `sc_entregas_tc`: #140 (quitar `GESTION-`), #143 (descartar sin caso),
#142 (`ALTA NUEVA`), #235 (dedup por 15 columnas) y #157 (`ALTA ADICIONAL`).

**Riesgo doble en TC Adicional:** salió con **0 filas y solo 13 columnas** de las 16 esperadas.
Las 3 columnas ausentes indican que el `Column Filter` final no encontró todo lo que pide. Hay que
determinar cuáles faltan y si se debe a que la sub-rama vino vacía o a un error de mapeo real.
**No cerrar esta fase sin resolverlo.**

---

### Fase 8 — Cola común y salida  (7 nodos)

**Nodos:** #222, #227, #377, #416, #417, #418, #455

1. `Concatenate` de las 8 sub-ramas.
2. Descartar `ACCOUNT_NUMBER__C` vacío.
3. Join contra `user_sf` (solo `IsActive = "true"`) por
   `BRANCH_UNIT_BUSINESS_MEMBER__C = Codigo_Empleado__c`.
4. Descartar filas sin `Username`.
5. Descartar filas con `ATTAINMENT_AMOUNT__C` y `ATTAINMENT_QUANTITY__C` ambos vacíos.

**Validación:** con el extracto viejo del `.knwf`, #222 = 4.035×16 → #416 = 4.034×17 → **#455 = 3.830×16**. Los conteos del extracto actual se calculan al llegar a esta fase; el control estable es **16 columnas**.

**Esquema de salida (16 campos):** `ACCOUNT_NUMBER__C`, `CUSTOMER_ID__C`, `ATTAINMENT_AMOUNT__C`,
`ATTAINMENT_QUANTITY__C`, `ATTAINMENT_QUANTITY_PARTIAL__C`, `BRANCH_UNIT_BUSINESS_MEMBER__C`,
`CURRENCYISOCODE`, `END_DATE__C`, `LAST_REPORT_DATE__C`, `MONTO_LOGRO_PARCIAL__C`,
`FAMILIA_PRODUCTO_C`, `PRODUCTO`, `START_DATE__C`, `REQUEST_NUMBER__C`, `BRANCH_UNIT_CODE__C`,
`ROLLUP_TO__C`

---

### Fase 9 — Validación integral y carga

1. Comparar el resultado completo contra la salida del KNIME (**3.830 filas × 16 columnas** para
   AGENCIAS) no solo en conteo sino en contenido: join por llave y diff campo a campo.
2. Resolver las observaciones abiertas de `preguntasfuncionales.md` y `pendientestecnicos.md`.
3. Definir destino y modo de escritura de la tabla de salida.
4. Definir la parametrización de `FECHA_CORTE` para la ejecución programada.

---

## Resumen de fases

| Fase | Contenido | Nodos | Cierre (extracto actual) | Cierre (`.knwf`) |
|---|---|---|---|---|
| 0 | Fuentes e ingesta | — | 9 tablas legibles | — |
| 1 | Base de productividad y fechas | 27 | **#412 = 13.203×84** | 9.409×84 |
| 2 | Maestro y jefe de agencia | 12 | **#97 = 112 · #95 = 13.203×85** | 112 · 9.409×85 |
| 3 | Filtros de rama y familia de productos | 14 | **#112 = 8.463×87** | 5.949×87 |
| 4 | Sub-ramas A (Seguros, Pensión) | 21 | Seguros 1.939 · Pensión 38 | 1.436 + 0 |
| 5 | Sub-ramas B (Préstamos, Certif/Cuentas) | 22 | Préstamos 204 · Cert+Ctas 4.369 | 130 + 1.689 |
| 6 | Sub-ramas C (Financiamientos, Débitos) | 17 | Financ. 330 · Débitos 277 | 326 + 213 |
| 7 | Sub-ramas D (TC, TC Adicional) | 22 | TC 364 · TC Adic. **0** | 241 + 0 |
| 8 | Cola común y salida | 7 | por calcular, 16 cols | 3.830×16 |
| 9 | Validación integral y carga | — | diff campo a campo | — |
| | **Total** | **142 + 12 aux** | | |

> Las cifras de las fases 4 a 7 son las filas que entran a cada sub-rama en #112, **antes** de sus
> filtros propios (mínimo requerido, joins internos), así que son un techo, no el conteo final.

Las fases 4 a 7 son **independientes entre sí**: todas parten de `df_112` y desembocan en el
Concatenate, así que pueden hacerse en cualquier orden o en paralelo.

---

## Aplicabilidad a BANCA MAS

BANCA MAS son 158 nodos de los cuales **153 son idénticos** a los de AGENCIAS. Al terminar esta
migración, esa rama se resuelve reutilizando el mismo código con cuatro cambios:

1. `Filtros Temp` invertido: se queda solo con los dos puestos de Banca Más.
2. Filtro de mínimo requerido sin la condición `Valor_Considerar_VCP > ""`.
3. Regla extra `NOT $TARGET$ IN (13,14) => ""` sobre `MONTO_LOGRO_PARCIAL__C`.
4. Regla extra `NOT $TARGET$ IN (7,13,14) => ""` sobre `ATTAINMENT_QUANTITY_PARTIAL__C`.

Conviene escribir las fases 1 a 8 **parametrizadas por rama** desde el principio, para no
duplicar el notebook. Las fuentes son las mismas 9: leer una sola vez y derivar ambas ramas.
