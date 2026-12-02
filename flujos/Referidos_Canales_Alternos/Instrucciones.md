# Instrucciones — Referidos Canales Alternos

Ficha técnica nodo por nodo, extraída directamente de `Referidos_Canales_Alternos.knwf`
(el `.knwf` es un zip: adentro está `workflow.knime` con el grafo de conexiones, y una
carpeta `settings.xml` por nodo con su configuración real). A diferencia de Seguros —
donde la fuente era `Instrucciones.md` ya redactado por otra persona — acá no existe ese
documento intermedio: todo lo que sigue es transcripción directa de la configuración real
del KNIME, sin interpretación. Es la fuente contra la que se puede validar
`nb_referidos_canales_alternos.ipynb`.

Convención: "☑ implementado" marca los nodos que ya están en el notebook. Todos los nodos
de este flujo ya están implementados (Rama A y Rama B completas).

---

## Fuentes (File Reader / XLS Reader)

### Nodo 2417 — File Reader — ☑
- Anotación KNIME: **"Base Canales Alternos"**.
- `DataURL`: `Base Referidos canales alternos.csv`.
- Alimenta el nodo 2419 (Joiner), puerto izquierdo.

### Nodo 2441 — File Reader — ☑
- Anotación KNIME: **"Listado Agn ATM"**.
- `DataURL`: `Listado de agencias - ATM.csv`.
- Alimenta el nodo 2443 (Joiner), puerto derecho.

### Nodo 2442 — File Reader — ☑
- Anotación KNIME: **"Trnx ATM"**.
- `DataURL`: `Base Transacciones ATM.csv`.
- Alimenta el nodo 2444 (String Manipulation).

### Nodo 2447 — File Reader — ☑
- Anotación KNIME: **"Retiros Agencia"**.
- `DataURL`: `Base Retiros Agencias.csv`.
- Alimenta el nodo 2448 (GroupBy).

### Nodo 2590 — XLS Reader (deprecated) — ☑
- Anotación KNIME: **"Maestro Empleados"**.
- `XLS_LOCATION`: `Maestro Consolidado.xlsx`, hoja *"Maestro Consolidado BI 1.0 Marz"*.
- 20 columnas (`CODIGOEMPLEADO` int, `USUARIORED` string, `USUARIOABANKS` string,
  `USUARIOABANKSSEGUROS` string, `USUARIORED_2` string, `USUARIOT24` string,
  `NOMBRE COMPLETO` string, `PUESTO` string, `CODIGODELJEFEINMEDIATO` int,
  `CODIGOAGENCIAABANKS` int, `CODIGOAGENCIAT24` double, `NOMBRE AGENCIA` string, `ZONA`
  string, `CORREOELECTRONICO INDIVIDUAL` string, `CODIGO_ASESOR_VASA` string,
  `USUARIO OMNICANAL` string, `CANAL` string, `FECHA` string, `COMENTARIO` string,
  `CATEGORIA` string).
- El nodo trae un `nodecontainer_message` tipo `WARNING`: *"The file
  'C:\Users\lflores\Desktop\Rutas2020\Entradas\Maestro Consolidado.xlsx' can't be
  accessed anymore!"* — confirma que la ruta original ya no existe, es de otro equipo.
- Alimenta el nodo 2422 (String Manipulation).

---

## Rama A — Migración Canales Alternos

### Nodo 2422 — String Manipulation — ☑
- Expresión: `lowerCase($USUARIORED$)`.
- `replaced_column`: `USUARIORED`. `append_column: true` — pero como el nombre coincide
  exactamente con la columna existente, el efecto real es un reemplazo in-place (mismo
  fenómeno de nomenclatura ambigua del factory de KNIME que en otros nodos String
  Manipulation de este flujo).

### Nodo 2419 — Joiner (deprecated) — ☑
- `joinMode`: `LeftOuterJoin`. `compositionMode`: `MatchAll`.
- `leftTableJoinPredicate`: `USUARIO` (de 2417). `rightTableJoinPredicate`:
  `USUARIORED` (de 2422, ya en minúsculas).
- `rightIncludeCols`: `CODIGOEMPLEADO`, `CODIGOAGENCIAT24` (únicas columnas que trae del
  maestro). `leftIncludeAll: true`.
- `rmRightJoinCols: true` (no conserva `USUARIORED` duplicado), `rmLeftJoinCols: false`.
- `duplicateHandling`: `AppendSuffixAutomatic`, `suffix: "(*)"` (no llega a usarse, no
  hay colisión de nombres).

### Nodo 2517 — Column Aggregator — ☑
- Agrega `%%65279Fecha` (= `Fecha`) y `CLIENTE` con método **`Concatenate_V2.4`**,
  `valueDelimiter: "-"`. Resultado en columna nueva **`Concatenate`**.
- `removeAggregationColumns: false`, `removeRetainedColumns: false` — o sea `Fecha` y
  `CLIENTE` originales se conservan intactas además de la nueva `Concatenate`.

### Nodo 2523 — CSV Writer — ☑ (salida alterna)
- Recibe directo de 2517 (antes de deduplicar).
- `filename`: `Salida Migracion Canales Alternos antes de eliminar duplicados.csv`.
  `colSeparator: ","`. `fileOverwritePolicy: Overwrite`.

### Nodo 2518 — GroupBy — ☑
- Agrupa por **`Concatenate`**.
- Columnas agregadas (17, todas con método **`First`**): `%%65279Fecha`, `TICKET`,
  `CLIENTE`, `ID`, `COD_AGENCIA`, `AGENCIA`, `SERVICIO`, `AREA`, `USUARIO`, `EDECAN`,
  `Cantidad_Interbanca`, `Cantidad_sara`, `Cantidad_Gesiones_en_Linea`, `SUMATORIA`,
  `VALIDACION`, `CODIGOEMPLEADO`, `CODIGOAGENCIAT24`.
- **Nota de validación**: `Cantidad_Cambio_de_Pin` no aparece en esta lista de 17 —
  confirma que esa columna no existía cuando se configuró este nodo en KNIME. El
  notebook ya replica esto con una lista explícita (no "todas las columnas"), así que
  `Cantidad_Cambio_de_Pin` se descarta acá igual que en el KNIME real.

### Nodo 2433 — Rule Engine — ☑
- Reglas (en orden):
  1. `MISSING $COD_AGENCIA$ => $CODIGOAGENCIAT24$`
  2. `TRUE => $COD_AGENCIA$`
- `replace-column-name`: `COD_AGENCIA` (`append-column: false`) — reemplaza in place.

### Nodo 2434 — Column Filter — ☑
- `enforce_option`: **`EnforceExclusion`**.
- `excluded_names`: `Concatenate`, `CODIGOAGENCIAT24`.
- **Nota de validación**: el `included_names` que trae el nodo (16 columnas) es una foto
  vieja del diálogo, no la lista real que aplica — en modo `EnforceExclusion` lo único
  que manda es `excluded_names`. El notebook implementa esto como `.drop("Concatenate",
  "CODIGOAGENCIAT24")`, que es equivalente y no depende de esa lista desactualizada.

### Nodo 2420 — Column Resorter — ☑
- Orden final (16 columnas + placeholder de columnas nuevas al final):
  `%%65279Fecha`, `TICKET`, `CLIENTE`, `ID`, `AGENCIA`, `SERVICIO`, `AREA`, `USUARIO`,
  `EDECAN`, `CODIGOEMPLEADO`, `Cantidad_Interbanca`, `Cantidad_sara`,
  `Cantidad_Gesiones_en_Linea`, `SUMATORIA`, `COD_AGENCIA`, `VALIDACION`, `<any unknown
  new column>`.
- El placeholder `<any unknown new column>` al final es la convención de KNIME para
  "cualquier columna nueva no listada va aquí" — el notebook lo replica con
  `resto_2420 = [c for c in df.columns if c not in orden_2420]` al final del `select`.

### Nodo 2424 — CSV Writer — ☑ (salida final Rama A)
- `filename`: `Salida Migracion Canales Alernos.csv`. `colSeparator: ","`.
  `fileOverwritePolicy: Overwrite`.

---

## Rama B — Mix Retiros ATM vs Ventanilla

### Sub-rama ATM

#### Nodo 2444 — String Manipulation — ☑
- Expresión: `strip($%%65279acc_termid$)`. `replaced_column: Acc_termid` (con mayúscula,
  `append_column: false`).
- **Nota de validación**: como el nombre `Acc_termid` (con A mayúscula) no coincide
  exactamente con la columna real `acc_termid` (minúscula, con BOM), el resultado real es
  una columna **nueva** `Acc_termid`, no un reemplazo — se confirma porque el nodo 2443
  (Joiner) trae **ambas** columnas (`%%65279acc_termid` y `Acc_termid`) en su
  `leftIncludeCols`. El notebook ya lo implementa así:
  `df_2444 = df_trnx_atm.withColumn("Acc_termid", trim(col("acc_termid")))` (conserva la
  original y agrega la limpia).

#### Nodo 2443 — Joiner (deprecated) — ☑
- `joinMode`: `LeftOuterJoin`.
- `leftTableJoinPredicate`: `Acc_termid` (de 2444, ya limpio). `rightTableJoinPredicate`:
  `acc_termid` (de 2441, Listado de agencias).
- `rightIncludeCols`: **"Nombre maestro canales (nombre que debe estar en el reporte"**,
  **"Código T24"** (nombres originales del csv viejo; el csv actualizado del 20/07 trae
  estas mismas columnas ya renombradas a `Nombre maestro_canales` y `codigo_t24` — el
  notebook ya usa los nombres nuevos).
- `rmRightJoinCols: true`.

#### Nodo 2445 — Rule-based Row Filter — ☑
- Regla activa: `MISSING $Código T24$ => TRUE`, con `include: false`.
- Efecto: **excluye** las filas donde el código de agencia T24 vino vacío (terminal sin
  mapear en el listado de agencias) — conserva solo las que sí cruzaron.

#### Nodo 2446 — GroupBy — ☑
- Agrupa por **`Código T24`** (hoy `codigo_t24`).
- Métodos de agregación: `First` para `%%65279acc_termid`, `terminal_location`,
  `acc_ident`, `terminal_city`, `Acc_termid`, `Nombre maestro canales...`; **`Sum_V2.5.2`**
  para `registros` (única columna que se suma, no se toma "First").

#### Nodo 2450 — Column Filter — ☑
- `enforce_option`: `EnforceExclusion`. `excluded_names`: `acc_ident`, `terminal_city`,
  `Acc_termid`.
- Mismo caso que el nodo 2434: el `included_names` que trae el diálogo está
  desactualizado (menciona una columna `Nombre Agencia` que en ese punto del flujo
  todavía no existe — el rename pasa después, en 2452). Lo que manda es
  `excluded_names`. El notebook no necesitó un paso aparte para esto: como el `GroupBy`
  del nodo 2446 ya solo agrega las 4 columnas que sobreviven (`acc_termid`,
  `terminal_location`, `registros`, `Nombre maestro canales...`), el resultado ya viene
  sin `acc_ident`/`terminal_city`/`Acc_termid` — el drop de 2450 queda implícito.

#### Nodo 2452 — Column Rename — ☑
- `Código T24` (hoy `codigo_t24`) → **`COD_AGENCIA_ATM`**
- `registros` → **`Cantidad_Trnx_ATM`**
- `%%65279acc_termid` (hoy `acc_termid`) → **`COD_ATM`**
- `terminal_location` → **`Nombre_Cajero`**
- `Nombre maestro canales...` (hoy `Nombre_maestro_canales`) → **`Nombre_Agencia`**

### Sub-rama Ventanilla

#### Nodo 2448 — GroupBy — ☑
- Agrupa por **`CODIGO_AGENCIA`**.
- 34 columnas de agregación configuradas (`First`/`Mean`/`Count` según columna); la
  única relevante para el flujo es **`ACCOUNT_1` con método `Count`** (cuenta filas, no
  suma el valor de la cuenta). El resto se descarta en el Column Filter siguiente sin
  importar su método.
- El notebook simplifica esto correctamente a
  `df_retiros.groupBy("CODIGO_AGENCIA").agg(count("ACCOUNT_1").alias("ACCOUNT_1"))`, que
  es equivalente al efecto real ya que las otras 32 columnas nunca sobreviven.

#### Nodo 2449 — Column Filter — ☑
- `enforce_option`: `EnforceExclusion`. `included_names`: `CODIGO_AGENCIA`, `ACCOUNT_1`.
  `excluded_names`: las otras 33 columnas de `Retiros Agencias.csv`. (Acá sí coincide
  include+exclude = 35 = total de columnas, sin ambigüedad como en 2434/2450).

#### Nodo 2451 — Column Rename — ☑
- `CODIGO_AGENCIA` → **`COD_AGENCIA_CAJA`**
- `ACCOUNT_1` → **`Cantidad_Trnx_Caja`**

### Cruce final

#### Nodo 2453 — Joiner (deprecated) — ☑
- `joinMode`: `LeftOuterJoin`. Izquierda = 2452 (ATM), derecha = 2451 (Ventanilla).
- `leftTableJoinPredicate`: `COD_AGENCIA_ATM`. `rightTableJoinPredicate`:
  `COD_AGENCIA_CAJA`.
- `rightIncludeCols`: `COD_AGENCIA_CAJA`, `Cantidad_Trnx_Caja`. `rightIncludeAll: true`
  (no filtra columnas del lado derecho, pero solo hay 2). `rmRightJoinCols: true`.
- **Nota de validación** (ya documentada en `laboratorio_rama_b.md`): al ser
  `LeftOuterJoin` desde ATM, cualquier agencia con actividad de ventanilla pero sin ATM
  mapeado queda fuera del resultado.

#### Nodo 2454 — Math Formula — ☑
- `Total_Trnx = $Cantidad_Trnx_ATM$ + $Cantidad_Trnx_Caja$` (reemplaza/crea la columna
  `Total_Trnx`, `append_column: false` con nombre nuevo → efectivamente la crea).

#### Nodo 2455 — Math Formula — ☑
- `Porcentaje_Trnx ATM = $Cantidad_Trnx_ATM$ / $Total_Trnx$`.

#### Nodo 2456 — Column Resorter — ☑
- Orden final: `COD_ATM`, `Nombre_Cajero`, `COD_AGENCIA_ATM`, `Nombre_Agencia`,
  `Cantidad_Trnx_ATM`, `Cantidad_Trnx_Caja`, `Total_Trnx`, `Porcentaje_Trnx ATM`, `<any
  unknown new column>`.

#### Nodo 2457 — CSV Writer — ☑ (salida final Rama B)
- `filename`: `Salida Mix Retiros ATM Vrs Ventanilla.csv`. `colSeparator: ","`.
  `fileOverwritePolicy: Overwrite`.

---

## Cómo se extrajo esto (para que puedas repetirlo o auditarlo)

1. `Referidos_Canales_Alternos.knwf` es un archivo zip — se descomprime con cualquier
   herramienta (`unzip`, 7-Zip, etc.).
2. Adentro aparece `workflow.knime` (el grafo: qué nodo se conecta con cuál, y qué
   carpeta de `settings.xml` le corresponde a cada ID de nodo) y una carpeta por nodo,
   con nombre `"<Tipo de nodo> (#<id>)"`, cada una con su `settings.xml`.
3. Cada `settings.xml` tiene un bloque `<config key="model">` con la configuración real
   del nodo (reglas, columnas, joins, rutas de archivo, etc.) — eso es lo que se
   transcribió arriba, sin pasar por ninguna ficha intermedia.
4. Dos nodos (2434 y 2450, Column Filter) tienen un `included_names` desactualizado en su
   `settings.xml` — quedó grabado de una configuración anterior del diálogo. Lo que
   realmente aplica en `enforce_option: EnforceExclusion` es `excluded_names`; ya quedó
   marcado arriba en cada caso para no confundirlo al validar.
