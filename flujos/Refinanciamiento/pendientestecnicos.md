# Pendientes técnicos - Refinanciamiento

Estado del notebook `nb_refinanciamiento.ipynb`: la lógica se validó nodo por nodo contra la
última ejecución guardada del KNIME (mismos 919 / 55 929 / 17 registros de entrada, tabla de
abajo) **usando las fuentes viejas `ARCHIVOS_KNIME.*`**. El 2026-09-19 se remapearon las 3
fuentes a las tablas productivas reales (ver sección "Mapeo a tablas productivas reales" más
abajo). El 2026-09-21 se corrigió la tabla de desembolsos: el nombre real es
`desembolsos_canal`, no `desembolsos_productos` (mismo esquema `RE_NAP_THU_G`); ver sección
"Corrección de fuente: `desembolsos_canal`" más abajo.

## ~~`"Tipo de Prestamo II"` — sin columna real separada, se infiere igual a `"Tipo Prestamo I"`~~ (resuelto 2026-09-21)

Con la tabla real `desembolsos_canal` (ver corrección de fuente más abajo) apareció que
`Tipo_de_Prestamo_II` **sí existe como columna propia y distinta**, no hacía falta inferirla.
Se validó con una muestra real de 1000 filas de `desembolsos_canal`: `Tipo_Prestamo_I` y
`Tipo_de_Prestamo_II` son idénticas en 895 filas y difieren en 106, con el mismo patrón que ya
se había visto con los datos viejos de KNIME — la reclasificación real es
"Fiduciarios"/"Fiduciarios Refinanciados" → "Ficocredito". Se quitó del notebook la línea
`.withColumn("Tipo de Prestamo II", col("Tipo Prestamo I"))`: ahora ambas columnas se leen
directo de la fuente vía `alinear()`, sin inferencia ni parche.

Sigue abierta la pregunta de negocio (por qué se reclasifica Fiduciarios como Ficocredito en
el 10% de los casos), pero ya no es un problema de mapeo de datos — es una pregunta funcional
sobre el significado de la reclasificación, no sobre de dónde sale el dato.

## ~~Nodo #26 bloqueado (`Tipo Prestamo I`)~~ (resuelto 2026-09-20)

Se resolvió con datos reales de `fuentes/knime/Insumos_Refinanciamiento.xlsx` (hoja
`Desembolsos del Mes`, la fuente real que usaba KNIME): la columna real SÍ trae el valor
literal `"Garantias Bancarias"`, y sus 13 categorías coinciden con los 8 valores vistos antes
en la columna `Producto` de `desembolsos_productos` (Fiduciarios, Hipotecarios, Ficocredito,
Prendarios, OPI, Alivio de Deuda...). Confirmado: `Producto` en la tabla real es el
equivalente de `Tipo Prestamo I` — la muestra de 1000 filas revisada el 19/09 simplemente no
tenía ningún préstamo de garantías bancarias, no es que la categoría no exista. Se agregó
`.withColumnRenamed("Producto", "Tipo Prestamo I")` en la celda de lectura de desembolsos.

## Validación end-to-end contra `Insumos_Refinanciamiento.xlsx` (2026-09-20) — 100% de coincidencia

Se extrajeron las 4 hojas del Excel (`Desembolsos del Mes` = 919 filas, `Base Liquidacion
Desembolsos` = 55 929 filas, `Codigos` = 17 filas, `Node 102` = 619 filas — el checkpoint de
salida real de KNIME) y se replicó la lógica completa del notebook en pandas, nodo por nodo:

- **Conteos de filas**: coinciden EXACTO en los 16 puntos de control (25→621, 26/40→619,
  1593→55 929, 41→55 929, 42→1186, 1592/66→620/619, 56/1571→634/619, 1596/1584→751/619,
  1576→623, 1569/1574→623, 94/2049→623/619, salida→619) — misma tabla que ya estaba
  documentada, ahora re-confirmada.
- **Llaves de la salida**: las 619 `Numero Prestamo` de mi réplica coinciden 1:1 con las 619
  de `Node 102` (real) — cero de más, cero de menos.
- **Valores**: se compararon las 12 columnas más sensibles (`Monto Lps`, `Pagos Ficohsa`,
  `Fondos Nuevos Neto`, `PAGO_PTAMO_LPS`, `VALOR_PAGO_TC_FICOHSA`, `CHEQUE_CAJA_TERCEROS`,
  `CREDITO_CUENTA_LPS`, `CREDITO_CUENTA_USD`, `PAGO_PTAMO_USD`, `Pago Ptmo Dolares Lps`,
  más columnas de identidad/texto) fila por fila contra `Node 102` — **0 diferencias en las
  619 filas**, incluyendo los préstamos que quedaron duplicados en el nodo 1576 (el
  desempate "arbitrario pero determinista" del nodo 2049 coincidió exactamente con el orden
  real de KNIME en este set de datos).

Conclusión: la lógica del notebook (joins, filtros, consolidación de duplicados, cálculos de
Fondos Nuevos Neto) está probada como correcta contra un caso real completo, no solo contra
conteos de filas. Sigue pendiente correr esta misma comparación against los datos que ya
viven en las tablas reales de Fabric (`desembolsos_productos`, `PROD_AGENCIAS_LIQUIDACION`)
una vez el pipeline corra en productivo, para confirmar que el mapeo de nombres de columna
(`Numero Prestamo` construida, `Monto Lps`←`Monto_Final`, `Tipo Prestamo I`←`Producto`)
también se sostiene con el volumen completo real.

| Nodo | Filas KNIME | Filas notebook | Cols KNIME | Cols notebook |
|---:|---:|---:|---:|---:|
| 25 | 621 | 621 | 35 | 35 |
| 26 / 40 | 619 | 619 | 35 / 36 | 35 / 36 |
| 1593 | 55 929 | 55 929 | 8 | 8 |
| 41 | 55 929 | 55 929 | 43 | 43 |
| 42 | 1 186 | 1 186 | 43 | 43 |
| 1592 / 66 | 620 / 619 | 620 / 619 | 37 | 37 |
| 56 / 1571 | 634 / 619 | 634 / 619 | 38 | 38 |
| 1596 / 1584 | 751 / 619 | 751 / 619 | 39 | 39 |
| 1576 | 623 | 623 | 40 | 40 |
| 1569 / 1574 | 623 | 623 | 41 | 41 |
| 94 / 2049 | 623 / 619 | 623 / 619 | 42 | 42 |
| 102 (salida) | 619 | 619 | 33 | 33 |

---

## ~~Nombres reales de las tablas fuente en Fabric~~ (mapeo aplicado 2026-09-19)

Se remapearon las 3 fuentes (antes `ARCHIVOS_KNIME.*`) a las tablas productivas reales
confirmadas por el usuario, comparando columna por columna contra muestras reales en
`fuentes/fabric/`:

| Nodo KNIME | Tabla vieja | Tabla productiva real |
|---:|---|---|
| 27 | `ARCHIVOS_KNIME.desembolsos_mes` | `lh_canales_productividadAgencia_gold.RE_NAP_THU_G.desembolsos_canal` (GOLD, no silver — nombre corregido 2026-09-21, ver sección aparte) |
| 1583 | `ARCHIVOS_KNIME.base_liq_desembolsos` | `RE_ABK_THU_F.PROD_AGENCIAS_LIQUIDACION` |
| 1568 | `ARCHIVOS_KNIME.matriz_codigos` | `RE_ABK_THU_F.PROD_AGENCIAS_LIQUIDACION` (**misma tabla que 1583** — la matriz de códigos ya viene embebida como columna `DESCRIPCION` junto a `CODIGO_TIPO_PAGO`) |

Salida: `lh_canales_productividadAgencia_gold.RE_NAP_THU_G.refinanciamiento` (antes
`ARCHIVOS_KNIME.salida_refinanciamientos`).

**Hallazgos del mapeo de columnas (todos con evidencia de datos reales):**

1. **8 columnas de `COLS_DESEMBOLSOS` quitadas** — `Cod. Opi`, `Nombre Empresa Opi`,
   `CODIGO_TIPO_PRESTAMO`, `Descripcion Tipo Prestamo`, `Genero`, `Target`, `Cod. Agn- T24`,
   `Cod. Empleado`. Confirmado en `Instrucciones.md` (nodo #102, Column Filter) que el propio
   `.knwf` las descarta antes de la salida, y verificado en el notebook que ninguna alimenta
   un filtro o cálculo — no existen en `desembolsos_productos` y no hacen falta.
2. **`"Numero Prestamo"` — en `desembolsos_productos` no existía como columna lista y se
   construía con `concat_ws(...)`.** Esto quedó obsoleto el 2026-09-21: la tabla correcta
   (`desembolsos_canal`) sí trae `Numero_Prestamo` directo, ver sección de corrección de
   fuente.
3. **`"Monto Lps"` — en `desembolsos_productos` se leía de `Monto_Final`.** También obsoleto:
   `desembolsos_canal` trae la columna como `Monto_Lps` directo (mismo nombre salvo guión
   bajo, que `alinear()` normaliza solo). Se revalidó el patrón de conversión con la muestra
   real de `desembolsos_canal`: 943/999 filas iguales a `MONTO_INICIAL` (préstamos en LPS) y
   56/999 en `MONTO_INICIAL × 26.865` (conversión USD→LPS) — mismo hallazgo que con la tabla
   vieja. Sigue pendiente confirmar si esa tasa (26.865) debería ser la misma que
   `TASA_USD_LPS = 26.4491` que usa el nodo 95, o si son conceptos distintos.
4. **`matriz_codigos` embebida en `PROD_AGENCIAS_LIQUIDACION`** — la columna real de código se
   llama `CODIGO_TIPO_PAGO` (no `Codigo` como esperaba `COLS_MATRIZ`); se renombra antes de
   `alinear()`. Se agregó `.dropDuplicates(["Codigo"])` al derivar la matriz desde la misma
   tabla que ya trae 1000 filas (una por pago), para no inflar el join del nodo #1593.
   **Ojo:** en la muestra real, `DESCRIPCION` viene **prácticamente vacía** (solo 3 de 32
   códigos tienen una descripción no nula, y son textos tipo "AJUSTE DEB INT. X CAMBIO TASA",
   no los nombres de negocio de `TIPOS_PAGO`) — no bloquea nada porque `DESCRIPCION` no llega a
   `COLUMNAS_SALIDA`, pero si en algún momento se necesita esa descripción para algo visible,
   esta tabla no la tiene poblada como cabría esperar.

(Nota: esto ya estaba resuelto arriba, en "~~Nodo #26 bloqueado~~" — el valor
`"Garantias Bancarias"` sí existe en la fuente real, solo no aparecía en la muestra de 1000
filas revisada originalmente.)

## Corrección de fuente: `desembolsos_canal` (2026-09-21)

El nombre real de la tabla de desembolsos es `desembolsos_canal`, no `desembolsos_productos`
— ambas en el mismo esquema `lh_canales_productividadAgencia_gold.RE_NAP_THU_G`. Se corrigió
`TABLA_DESEMBOLSOS` en el notebook y se revalidó todo el mapeo de columnas contra una muestra
real de 1000 filas de `desembolsos_canal` (`fuentes/fabric/desembolsos_canal.csv`):

- Todas las columnas de `COLS_DESEMBOLSOS` tienen equivalente real directo (solo cambia
  espacio por guión bajo, que `alinear()` ya normaliza), **excepto `SEGMENTO`**, que no existe
  en `desembolsos_canal` — igual que no existía en `desembolsos_productos`. Se confirmó que
  `SEGMENTO` no se usa en ningún filtro, cálculo ni en `COLUMNAS_SALIDA` (única referencia en
  todo el notebook era su propia declaración en `COLS_DESEMBOLSOS`), así que se quitó de la
  lista en vez de dejar que aborte `alinear()` por una columna que de todas formas no se
  consume.
- `Numero_Prestamo`, `Monto_Lps` y `Tipo_Prestamo_I` ya vienen con esos nombres directo en la
  fuente — se quitaron del notebook la construcción con `concat_ws(...)` y los dos
  `withColumnRenamed` que existían solo porque `desembolsos_productos` los llamaba distinto
  (`Monto_Final`, `Producto`). Se quitó también `concat_ws` del import, ya sin uso.
- `Tipo_de_Prestamo_II` resultó ser una columna real y distinta (ver sección resuelta arriba)
  — se quitó el parche que la duplicaba desde `Tipo Prestamo I`.
- Columnas que antes se habían quitado de `COLS_DESEMBOLSOS` por no existir en
  `desembolsos_productos` (`Cod. Opi`, `Nombre Empresa Opi`, `CODIGO_TIPO_PRESTAMO`,
  `Descripcion Tipo Prestamo`, `Target`, `Cod. Agn- T24`, `Cod. Empleado`) **sí existen** en
  `desembolsos_canal` — solo `Genero` sigue sin equivalente real. No se reincorporaron porque
  ninguna alimenta `COLUMNAS_SALIDA` ni un filtro; queda como dato para si en algún momento se
  necesitan.
- La fuente trae su propia columna `Fecha_Proceso` (constante en la muestra, `2026-07-31`) que
  no tiene relación con la columna de trazabilidad `Fecha_Proceso` que agrega el notebook al
  persistir la salida — `alinear()` selecciona solo `COLS_DESEMBOLSOS` y descarta la de origen
  automáticamente, no hay colisión real.

**Pendiente real, parcialmente resuelto — filtro de `Canal` (nodo #25, `CANALES_INCLUIDOS`):**
con `desembolsos_canal` los valores reales de `Canal` son `AGENCIA`, `BANCA PRIVADA`,
`EMPRENDEDOR`, `VENTANILLA` y `XXXX` (mayúsculas). La lista vieja `CANALES_INCLUIDOS`
(`Agencias`, `Banca Mas`, `Fico Auto`, `Proyecto Indura`, `Banca Privada`, `CAT`) no hacía
match con ninguno, y eso dejaba pasar 0 filas en `df_25`, vaciando en cascada `df_26`, `df_40`,
`df_42` y las 6 ramas de tipo de pago — esta fue la causa real de que la corrida completa del
2026-09-21 diera 0 filas en salida, no las columnas de tipo de préstamo.

Para distinguir un simple cambio de formato de un cambio real de categoría se comparó la
distribución de `Canal` en la muestra vieja de KNIME (919 filas, `Desembolsos_del_Mes.csv`)
contra la muestra nueva de Fabric (1000 filas, `desembolsos_canal.csv`) — no comparten
préstamos (son de meses distintos), así que no se pudo cruzar fila por fila:

| Canal viejo (KNIME) | % | Canal nuevo (Fabric) | % |
|---|---:|---|---:|
| Agencias | 44.4% | AGENCIA | 31.3% |
| XXXX | 25.4% | XXXX | 58.3% |
| CAT | 13.1% | (no aparece) | 0% |
| Banca Emprendedor | 5.5% | EMPRENDEDOR | 0.7% |
| Banca Mas | 5.3% | (no aparece) | 0% |
| Fico Auto | 3.2% | (no aparece) | 0% |
| Banca Privada | 1.5% | BANCA PRIVADA | 1.5% |
| Pensiones | 1.0% | (no aparece) | 0% |
| Banca Hipotecaria | 0.5% | (no aparece) | 0% |
| Proyecto Indura | 0.1% | (no aparece) | 0% |
| (no existía) | — | VENTANILLA | 8.1% |

Único caso confirmado: **Banca Privada → BANCA PRIVADA**, mismo porcentaje exacto (1.5% en
ambas fuentes) y mismo texto salvo mayúscula — se aplicó ya en `CANALES_INCLUIDOS`. `XXXX` se
mantiene igual (ya estaba en mayúscula), pero no estaba incluido en el filtro antes y sigue sin
estarlo, sin cambio.

El resto no se tocó porque no es solo mayúscula/plural, hay cambio real de palabra o la
categoría desaparece de la muestra por completo:
- `Agencias` → `AGENCIA` no es solo case (`"Agencias".upper()` da `"AGENCIAS"` con S, y el
  valor real es `"AGENCIA"` sin S), y aparece un canal nuevo sin precedente, `VENTANILLA`
  (8.1%) — hipótesis sin confirmar: `Agencias` pudo partirse en `AGENCIA` + `VENTANILLA`.
- `Banca Emprendedor` (5.5%) → `EMPRENDEDOR` (0.7%) tampoco es solo case (falta la palabra
  "Banca"), y el porcentaje es casi 8 veces menor — no parece ser la misma categoría al mismo
  volumen.
- `CAT`, `Banca Mas`, `Fico Auto`, `Proyecto Indura`, `Pensiones` y `Banca Hipotecaria` no
  aparecen ni una vez en la muestra nueva, ni siquiera `CAT` que ya estaba en mayúscula (si
  fuera solo formato debería seguir apareciendo igual). Posible que hayan quedado dentro de
  `XXXX` en el sistema nuevo (`XXXX` subió de 25.4% a 58.3%), pero es una hipótesis por
  dirección de los números, no un hecho confirmado.

Falta que el usuario confirme con negocio, para cada uno de los canales que el flujo debe
incluir (`Agencias`, `Banca Mas`, `Fico Auto`, `Proyecto Indura`, `CAT`), cuál es su nombre
real en `desembolsos_canal` hoy, y si `EMPRENDEDOR`/`VENTANILLA` deben quedar incluidos o
excluidos. Mientras tanto el filtro sigue dejando pasar solo `BANCA PRIVADA` de los canales
que debía incluir — la salida seguirá viniendo incompleta (subestimada) hasta que se resuelva
el resto.

## ~~Tipado de `Numero Prestamo` / `IDENTIDAD` en la ingesta~~ (resuelto 2026-09-20)

El File Reader #27 tipaba `Numero Prestamo` como `StringCell` (formato
`agencia-subaplicacion-prestamo`, ej. `1-403-462501`), llave de todos los joins del flujo
contra `CODIGO_LLAVE_PRESTAMO`. Con la corrección de fuente a `desembolsos_canal` (2026-09-21)
`Numero_Prestamo` viene directo de la tabla, ya no se construye con `concat_ws`; se verificó
en la muestra real que llega sin punto decimal ni ceros de más, en el mismo formato
`agencia-subaplicacion-prestamo`.

`IDENTIDAD` — la confirmación original fue con `DESCRIBE TABLE` sobre
`desembolsos_productos` (tabla que resultó no ser la correcta). Con `desembolsos_canal` se
revalidó directo sobre la muestra real: los valores traen ceros a la izquierda
(`08019002278310`), lo que solo es posible si la columna es texto, no numérica. El chequeo del
notebook (`if dtypes["IDENTIDAD"] != "string": raise ValueError`) sigue sin pendientes.

## Separador decimal de los CSV de `fuentes/`

Los CSV de `fuentes/` vienen con `;` como separador de campo y **coma decimal**
(`VALOR_PAGO = 2912,63`, `Monto Lps = 115257,3`), mientras que los File Reader de KNIME
declaran `,` como separador de campo y `.` como separador decimal.

O sea: los CSV de `fuentes/` son un re-export con configuración regional distinta, no los
archivos que leía KNIME. Si la ingesta a Fabric se hace desde archivos con este formato, hay
que confirmar que el parser está tratando la coma como decimal y no truncando a entero o
dejando la columna como texto. El notebook asume que las columnas de monto llegan ya
numéricas desde la tabla.

## Formato de fecha del nodo 40

El nodo declara `date-format = yyyyy-MM-dd` con `cancel-on-fail = true`, pero `FECHA_APERTURA`
en el CSV de `fuentes/` viene como `dd-MM-yyyy` (`13-05-2026`), en las 919 filas.

El notebook prueba ambos formatos con `coalesce` y aborta si alguna fila queda sin parsear,
para respetar el `cancel-on-fail`. Antes de productivo hay que confirmar cuál es el formato
real que entrega la fuente en Fabric y dejar uno solo.

Impacto bajo: `FECHA_APERTURA_time` solo se usa como columna de agrupación intermedia y el
Column Filter #102 la descarta. La que llega a la salida es `FECHA_APERTURA` en texto, sin
transformar.

## `First` del nodo 2049 no es determinista en Spark

El GroupBy 2049 agrega 41 columnas con `First` e `inclMissingVals = true`, que en KNIME
significa "el valor de la primera fila del grupo según el orden físico de la tabla". Spark no
garantiza orden después de joins y shuffles, así que un `first()` suelto puede devolver una
fila distinta en cada corrida.

El notebook fija un orden explícito (`monotonically_increasing_id` + `row_number` sobre una
ventana por `Numero Prestamo`) y se queda con la fila 1 completa. Eso lo hace reproducible
dentro de una misma corrida, pero **no garantiza que sea la misma fila que elegía KNIME**.

Solo importa para los 3 préstamos con `PAGO_PTAMO_LPS` duplicado (ver pregunta funcional 3).
En cuanto se resuelva esa pregunta — lo más probable es consolidar sumando, como en los otros
cinco enganches — el problema desaparece y este pendiente se cierra solo.

`FECHA_APERTURA_time` usa `Mean date` en KNIME en vez de `First`; el notebook la trata como
las demás porque el nodo 102 la descarta. Si en algún momento esa columna llega a la salida,
hay que implementar el promedio.

## ~~Columnas con espacios y puntos en la salida~~ (resuelto)

Decisión tomada: la tabla de salida lleva **nombres saneados** (espacios y `/` → `_`), no
column mapping. El notebook ya lo hace en la celda de persistencia
(`columna.replace(" ", "_").replace("/", "_")`), igual que en Seguros y Referidos.
`Cod. Agn- T24` ya no aplica — se quitó de `COLS_DESEMBOLSOS` (ver sección de mapeo a tablas
reales), no atraviesa el flujo.

## ~~Persistencia de la salida~~ (resuelto — overwrite, no MERGE)

Se probó primero con **MERGE** (upsert) igual que `nb_seguros`, pero al correr en Fabric contra
la tabla real `refinanciamiento` — ya con varios días de corridas de prueba acumuladas encima —
el `MERGE` se puso lento (más de 5 minutos en una sola celda), porque tiene que leer toda la
tabla destino y cruzarla contra la salida nueva para decidir update vs insert, y esa tabla ya
había crecido con el historial de pruebas de la semana. El 2026-09-21 se decidió simplificar a
**`overwrite`**: cada corrida reemplaza toda la tabla `refinanciamiento`, igual que el proceso
original en KNIME sobrescribía el csv completo en cada corrida.

Diferencia de semántica a tener presente: con `overwrite` los préstamos de meses anteriores
**no se conservan** si el mes nuevo no los vuelve a traer — cada corrida dura, en la tabla,
solo hasta que corre la siguiente. `Fecha_Proceso` (parámetro de pipeline `fechaProceso_p`)
se mantiene como columna de trazabilidad de qué corrida generó cada fila, aunque ya no sirva
para diferenciar corridas acumuladas en la misma tabla. Escribe en
`lh_canales_productividadAgencia_gold.RE_NAP_THU_G.refinanciamiento`.

## ~~`Cod. Agn- T24` como Double~~ (resuelto — columna eliminada)

Se quitó de `COLS_DESEMBOLSOS` el 2026-09-19 (confirmado que el propio `.knwf`, nodo #102, ya
la descartaba y no llega a la salida). Ya no forma parte del flujo, el riesgo de notación
científica/pérdida de precisión ya no aplica.

## Residuos del workflow que no hay que replicar

- La carpeta `Rule_based Row Filter (#2266)` existe dentro del `.knwf` pero el nodo no está en
  `workflow.knime`: es un nodo borrado. No forma parte del flujo.
- Los cuatro Column Filter intermedios (#66, #1571, #1584, #1574) excluyen una columna
  `Sum(VALOR_PAGO_TC_FICOHSA)` que ya no existe — residuo de cuando el GroupBy no usaba
  `Keep original name(s)`. La exclusión que sí importa es la de `count`.
- El `replaced_column` del nodo 100 quedó guardado como `" Fondos Nuevos Neto"` con un espacio
  al inicio. El conteo de columnas (45 antes y después del nodo 2372, que la referencia sin
  espacio) confirma que KNIME lo resolvió como `Fondos Nuevos Neto`. El notebook usa el nombre
  sin espacio.

## Rendimiento

`df_42` se cachea porque lo consumen las seis ramas de tipo de pago. Los volúmenes son chicos
(55 929 la tabla más grande, 619 la salida), así que no hace falta nada más — ni particionado
ni broadcast hints. Si `base_liq_desembolsos` crece a millones de filas, el join del nodo 41
es el punto a vigilar, y ahí conviene filtrarlo por `CODIGO_LLAVE_PRESTAMO` contra los
préstamos del mes antes de cruzar.
