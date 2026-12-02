# Pendientes técnicos

## Mapeo a tablas productivas reales (resuelto 2026-09-19)

El notebook apuntaba a tablas temporales `ARCHIVOS_KNIME.*` (creadas por los scripts de
`fuentes/carga_*.py` a partir de los csv de prueba). Se remapeó a las 5 tablas productivas
reales confirmadas por el usuario, comparando columna por columna contra muestras reales
en `fuentes/fabric/`:

| Fuente (antes) | Tabla productiva real (ahora) | ¿Columnas iguales? |
|---|---|---|
| `ARCHIVOS_KNIME.base_canales_alternos` | `lh_canales_productividadAgencia_silver.RE_NAP_THU_F.PROD_AGENCIAS_CANALES_ALTERNOS` | Sí, idénticas (16 cols). `Fecha` es `date` nativo (no string) — confirmado con dato real. |
| `ARCHIVOS_KNIME.maestro_consolidado` | `lh_canales_productividadAgencia_silver.Listas_SP_THU_F.MAESTRO_CONSOLIDADO` | Sí, idénticas (26 cols). |
| `ARCHIVOS_KNIME.base_transacciones_atm` | `lh_canales_productividadAgencia_silver.RE_ARC_THU_F.PROD_AGENCIAS_TXN_ATM` | No — nombres reales en MAYÚSCULA (`ACC_TERMID`, `TERMINAL_LOCATION`, `ACC_IDENT`, `TERMINAL_CITY`, `REGISTROS`) + columna nueva `ANCLA` (fecha de corte/snapshot). Se actualizaron nodos 2444/2443/2446. |
| `ARCHIVOS_KNIME.listado_agencias_atm` | `lh_canales_productividadAgencia_silver.Listas_SP_THU_F.LISTADO_AGENCIAS_ATM` | No — `ACC_TERM_ID` (con guión antes de "ID", distinto de `ACC_TERMID` de la otra tabla), `NOMBRE_MAESTRO_CANALES`, `CODIGO_T24`, `TERMINAL_LOCATION`. Se actualizó el join del nodo 2443 para cruzar `ACC_TERMID` = `ACC_TERM_ID` explícitamente. |
| `ARCHIVOS_KNIME.retiros_agencias` | `lh_canales_productividadAgencia_silver.RE_T24_THU_F.TRX_DEPOSITOS_CAJA` | No — estructura totalmente distinta. Ver hallazgo abajo. |

**Hallazgo 1 (confirmado con el usuario, dato real dañado, se mapea igual):**
`CODIGO_T24` en `LISTADO_AGENCIAS_ATM` viene **constante en `"1"`** en las 125 filas de la
muestra revisada — no trae el código real de agencia por terminal. El usuario confirmó
que es un dato dañado en el origen y que se corrige aparte; el notebook mapea la columna
tal cual porque es la oficial. **Mientras no se corrija el dato de origen, la Rama B
(Mix ATM/Ventanilla) va a agrupar todos los cajeros en una sola "agencia" falsa
(`COD_AGENCIA_ATM = "1"`)** — no es un bug del notebook, es un reflejo fiel de un dato de
origen roto.

**Hallazgo 2 (confirmado con el usuario, ajuste de lógica aplicado, actualizado 2026-09-19):**
`TRX_DEPOSITOS_CAJA` (reemplaza a `Retiros Agencias.csv`) ya viene **agregada por
agencia** — 195 filas, 195 agencias únicas sin duplicados, con `CONTEO` ya calculado (no
existe `ACCOUNT_1` a nivel de transacción individual como en la fuente vieja). El nodo
2448 se ajustó de `count("ACCOUNT_1")` a `sum("CONTEO")` agrupando por `CODIGO_AGENCIA`.

**Corrección 2026-09-19:** el usuario confirmó que esta tabla **acumula histórico** (cada
corte diario se agrega, no sobrescribe) — hay que sumar `CONTEO` de **todos los días del
mes en curso**, no solo el corte más reciente. Se agregó:

- Una celda de **PARAMETROS** al inicio del notebook (`fechaProceso_p`, formato
  `"YYYY-MM-DD"`) que el pipeline de Fabric sobreescribe al ejecutar (celda con tag
  `"parameters"`); si se corre manualmente toma la fecha de hoy.
- Un filtro sobre `df_retiros` por `ANCLA` (formato `"20260910"` = `YYYYMMDD` como texto)
  comparando año y mes contra `fechaProceso_p`, antes de agrupar por `CODIGO_AGENCIA` y
  sumar `CONTEO`.

Se descartó filtrar por `FECHA_INFO` (columna que sugería originalmente el usuario) porque
en la muestra real (`fuentes/fabric/TRX_DEPOSITOS_CAJA.csv`) esa columna viene 100% nula —
el usuario confirmó usar `ANCLA` en su lugar, que sí trae valor en todas las filas.

## Rama A

## ~~Persistencia de la salida~~ (resuelto 2026-09-18)

`df_2424` ahora se escribe en
`lh_canales_productividadAgencia_gold.RE_NAP_THU_G.migracion_canales_alternos`
(`.write.format("delta").mode("overwrite")...saveAsTable(...)`). Nombre de tabla derivado
del nombre real del CSV Writer del `.knwf` (nodo 2424, "Salida Migracion Canales
Alernos.csv") — no existe Database/Table Writer en el `.knwf` ni nombre de tabla en los
excel de la carpeta (esos excel no están conectados a ningún nodo, ver
`lineage_referidos_canales_alternos.md`).

**Pendiente real:** se usó `overwrite`, no `MERGE`/upsert, porque no hay una llave de
negocio confirmada para esta salida agregada — la llave de dedupe interna (`Concatenate`
= `Fecha`+`CLIENTE`) se descarta antes de la salida final (nodo 2434), y `ID` no se validó
como único. Si el negocio confirma una llave real (por ejemplo `ID`, o `Fecha`+`CLIENTE`
reconstruido), cambiar a upsert con el patrón `MERGE` de `Seguros/nb_seguros.ipynb`.

**Resuelto también (2026-09-18):** la salida alterna pre-dedup (`df_2523`, nodo 2523,
"antes de eliminar duplicados") se confirma que sí debe persistirse en Fabric — ahora se
escribe en `lh_canales_productividadAgencia_gold.RE_NAP_THU_G.migracion_canales_alternos_pre_dedup`,
mismo criterio de `overwrite` que 2424/2457 (nombre derivado del CSV Writer real, sin
llave de negocio confirmada).

## ~~Cargar Base_Canales_Alternos.csv a Fabric~~ (obsoleto 2026-09-19)

Ya no aplica: el notebook se remapeó a la tabla productiva real
`RE_NAP_THU_F.PROD_AGENCIAS_CANALES_ALTERNOS` (ver sección de mapeo al inicio de este
archivo) — no depende de `carga_base_canales_alternos.py` ni de `ARCHIVOS_KNIME.*`.
El script de carga se deja en `fuentes/` como referencia histórica, ya no es parte del
flujo activo.

## ~~Confirmar tipos reales después de la primera carga~~ (obsoleto 2026-09-19)

Ya no aplica por el mismo motivo — `PROD_AGENCIAS_CANALES_ALTERNOS` es la tabla real, sus
tipos ya se confirmaron directamente con `tipo_datos_PROD_AGENCIAS_CANALES_ALTERNOS.csv`
(`fuentes/fabric/`): `Fecha` es `date`, `COD_AGENCIA`/`ID`/`CLIENTE` son `string`
(no numéricos), `Cantidad_Interbanca`/`Cantidad_sara`/`Cantidad_Gesiones_en_Linea`/
`SUMATORIA`/`Cantidad_Cambio_de_Pin` son `int`.

## ~~Texto "NULL" literal en ID/COD_AGENCIA~~ (resuelto, y corregido de nuevo 2026-09-18)

Se agregó `.option("nullValue", "NULL")` en `carga_base_canales_alternos.py`. Sin ese
ajuste, Spark no reconoce el texto `"NULL"` como nulo (su valor nulo por defecto es cadena
vacía) y esas columnas cargarían como `string`.

**Corrección 2026-09-18 (validación end-to-end contra `pruebas de validacion/`):** el
`.knwf` real (File Reader nodo 2417) tiene `MissValuePattern="?"` en TODAS sus columnas —
"?" es el valor faltante real de KNIME, no "NULL". Se confirmó con datos reales: en
`pruebas de validacion/Base Canales Alternos.csv`, 3742 de 6433 filas (58%) traen
`COD_AGENCIA="?"` literal, y esas mismas filas SÍ llegan rellenas con `CODIGOAGENCIAT24`
en la salida real de KNIME (`Node 2420.csv`, vía el Rule Engine nodo 2433) — eso solo pasa
si "?" se interpreta como faltante en la lectura. `carga_base_canales_alternos.py` y
`carga_retiros_agencias.py` ahora usan `nullValue="?"` (en vez de `"NULL"`) más un post-
proceso que también nulifica cualquier "NULL" literal residual (por si el origen cambia de
convención otra vez, como ya pasó una vez). `carga_listado_agencias_atm.py` y
`carga_base_transacciones_atm.py` (que no tenían ningún manejo de nulos) también
recibieron `nullValue="?"`, porque sus nodos de KNIME (2441, 2442) tienen el mismo patrón.
Sin este fix, cualquier columna numérica de estas 4 fuentes con "?" carga como texto
literal en vez de nulo, y cualquier regla que dependa de `isNull()` (como el Rule Engine
del nodo 2433) no se activa para esas filas.

**Fix adicional en el notebook principal (2026-09-18):** para no depender de que se
vuelvan a correr los 4 scripts de carga antes de ver el efecto, se agregó la misma
limpieza (`"?"`/`"NULL"` → `null`) directamente en el notebook, justo después de leer cada
una de las 4 tablas (`df_base_canales_alternos`, `df_trnx_atm`, `df_listado_atm`,
`df_retiros`). Con esto el fix aplica de inmediato en la próxima corrida del notebook,
sin tocar Fabric por fuera. El fix en los scripts de carga sigue siendo necesario para que
Spark también pueda inferir el tipo de columna correcto (numérico en vez de string) la
próxima vez que se recarguen las tablas desde cero.

## ~~BOM al inicio de las dos fuentes~~ (resuelto)

`carga_base_canales_alternos.py` limpia el BOM del primer nombre de columna
(`limpiar_columna`, igual que `Seguros/datos/codigodecarga.py`). `Maestro_Consolidado` ya
está cargado en Fabric, así que su BOM ya quedó resuelto en su momento.

## ~~Delimitador distinto entre las dos fuentes~~ (resuelto)

`Base_Canales_Alternos.csv` usa `,` y `Maestro_Consolidado.csv` usa `;`. El script de
carga de Base ya usa `sep=","` explícito; no reusar el mismo script para Maestro sin
ajustar el delimitador.

## Validar tamaño de muestra

El csv de origen es una ventana de una sola semana (7 fechas, `2026-07-01` a
`2026-07-08`). Los porcentajes de match y de pérdida por dedupe de `laboratorio_rama_a.md`
deberían confirmarse contra un rango de fechas más amplio antes de asumir que se
mantienen igual en producción.

## Placeholder de valor faltante en "Concatenate" (nodo 2517) — corregido, impacto cosmético

`concat_ws()` de Spark omite silenciosamente los valores nulos (si `CLIENTE` es nulo, el
resultado queda como solo `"Fecha"`, sin separador ni placeholder). El nodo real de KNIME
(Column Aggregator #2517, `Concatenate_V2.4`) tiene `inclMissingVals=true`, que sí agrega
un placeholder — confirmado con datos reales: `Node 2517.csv` trae literalmente
`"<Fecha>-NULL"` cuando `CLIENTE` viene vacío. Se corrigió la celda 9 del notebook para
usar `coalesce(col(...), lit("NULL"))` antes de concatenar.

**Aclaración importante:** este fix es cosmético para el resultado final — no cambia
cuántos grupos arma el `GroupBy` del nodo 2518 (agrupar por `"Fecha"` a secas o por
`"Fecha-NULL"` produce exactamente las mismas clases de equivalencia, porque `Concatenate`
se descarta antes de la salida final en el nodo 2434). Sí importa para `df_2523`
(la salida de auditoría "antes de eliminar duplicados", que ahora se persiste en Fabric y
sí conserva `Concatenate`) — con el fix, esa columna coincide textualmente con lo que
muestra KNIME real, útil para auditar.

## Sospecha de corrupción de "CLIENTE" en el csv de `pruebas de validacion/` (no es bug del nb)

Al comparar `pruebas de validacion/Base Canales Alternos.csv` contra el checkpoint real
`Node 2517.csv`/`Node 2420.csv`, se encontró que el conteo de grupos únicos de
`Concatenate` no coincide (3041 calculado localmente vs 4120 en el checkpoint real). La
causa más probable NO es un bug del notebook: 2709 de 6433 filas (42%) traen `CLIENTE`
como un ID numérico largo (cédula) corrompido a notación científica (ej. `"5,012E+11"`)
en este csv de prueba — mientras que el checkpoint real conserva el ID completo sin
corromper (ej. `"0801200422688"`). Esto es un artefacto de que este csv de prueba pasó por
Excel en algún punto (mismo fenómeno ya visto varias veces en Seguros con ceros a la
izquierda / notación científica). **Falta confirmar** que la fuente real que alimentará
`ARCHIVOS_KNIME.base_canales_alternos` en producción no sufra esta misma corrupción (si se
carga desde un csv plano sin pasar por Excel, no debería pasar).

## Rama B

## ~~Cargar las tres fuentes de Rama B a Fabric~~ (obsoleto 2026-09-19)

Ya no aplica: el notebook se remapeó a las 3 tablas productivas reales
(`RE_ARC_THU_F.PROD_AGENCIAS_TXN_ATM`, `Listas_SP_THU_F.LISTADO_AGENCIAS_ATM`,
`RE_T24_THU_F.TRX_DEPOSITOS_CAJA` — ver sección de mapeo al inicio de este archivo). Los
3 scripts de carga se dejan en `fuentes/` como referencia histórica, ya no son parte del
flujo activo.

## ~~Encoding distinto en Listado de agencias - ATM.csv~~ (resuelto)

Ese archivo viene en Windows-1252 sin BOM (las otras dos fuentes de esta rama son UTF-8
con BOM). `carga_listado_agencias_atm.py` ya usa `.option("encoding", "windows-1252")`;
no reusar los otros dos scripts de carga para este archivo sin ajustar el encoding.

## ~~Confirmar tipos reales después de la primera carga~~ (obsoleto 2026-09-19)

Ya no aplica por el mismo motivo — tipos ya confirmados con los `tipo_datos_*.csv` reales:
`PROD_AGENCIAS_TXN_ATM` tiene `REGISTROS` como `int` y el resto `string` (incluyendo
`ANCLA`, pese a que su valor parece fecha); `TRX_DEPOSITOS_CAJA` tiene `CONTEO` como `int`,
`FECHA_INFO` como `date`, y `ANCLA`/`CODIGO_AGENCIA` como `string`. No se confirmó el tipo
de `CODIGO_T24` en `LISTADO_AGENCIAS_ATM` (no hay `tipo_datos_LISTADO_AGENCIAS_ATM.csv`),
pero es irrelevante mientras esa columna siga dañada (ver hallazgo 1 arriba).

## ~~Encabezados renombrados en Listado de agencias - ATM.csv~~ (resuelto)

El csv fuente llegó el 20/07 con encabezados más cortos (`Nombre maestro_canales` en vez
de `Nombre maestro canales (nombre que debe estar en el reporte`, `codigo_t24` en vez de
`Código T24`, `terminal_location` sin el paréntesis). Los datos no cambiaron. Ya se
actualizaron `esquema_tablas_rama_b.md` y los nodos 2443/2445/2446/2452 del notebook
para usar los nombres limpios nuevos (`codigo_t24`, `Nombre_maestro_canales`).
`carga_listado_agencias_atm.py` no necesitó cambios — la limpieza de nombres de columna
es genérica.

## ~~Persistencia de la salida~~ (resuelto 2026-09-18)

`df_2457` ahora se escribe en
`lh_canales_productividadAgencia_gold.RE_NAP_THU_G.mix_retiros_atm_ventanilla`
(`.write.format("delta").mode("overwrite")...saveAsTable(...)`), mismo criterio que
`df_2424`: nombre derivado del CSV Writer real del `.knwf` (nodo 2457, "Salida Mix
Retiros ATM Vrs Ventanilla.csv"), `overwrite` en vez de upsert porque es un reporte
agregado por `COD_AGENCIA_ATM` recalculado completo en cada corrida y no hay llave
incremental de negocio confirmada todavía.

## Validar tamaño de muestra

`Retiros Agencias.csv` trae `ANIO=2026`/`MES=7` en el 100% de las filas revisadas — es
una ventana de un solo mes. Los porcentajes de `laboratorio_rama_b.md` deberían
confirmarse contra un rango de meses más amplio.

## Validación end-to-end Rama B contra `pruebas de validacion/` (2026-09-18)

Se replicó la Rama B completa en pandas contra los insumos y checkpoints reales de
`pruebas de validacion/` (`Trnx  ATM.csv` 580 terminales, `listado de agencias-ATM.csv`
125 códigos, `Retiros Agencia.csv`, comparado contra `Node 2456.csv` — salida final real,
82 filas). Los números cuadran con lo ya documentado en `laboratorio_rama_b.md`: ~21.4%
de match terminal→listado (125/580, consistente con "125 de 581 terminales" ya
documentado) y 82 agencias en la salida final. No se encontró ningún bug nuevo en esta
rama — las pérdidas de cobertura (preguntas funcionales 4/5/6) siguen siendo decisiones de
negocio pendientes, no errores de implementación.

## Columnas sin limpiar en Base Transacciones ATM.csv

`terminal_location`, `acc_ident` y `terminal_city` traen el mismo padding de espacios
que `acc_termid`, pero hoy se descartan antes de la salida final (Column Filter 2450)
así que no afecta el reporte. Si alguna de esas columnas llega a necesitarse más
adelante, agregarle `trim()` en el notebook (no existe limpieza para ellas en el KNIME
real tampoco).
