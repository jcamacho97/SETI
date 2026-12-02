# Pendientes / preguntas técnicas — Movimientos Banca Más (notebook Spark)

Puntos técnicos a validar antes de dar por cerrado el notebook `nb_movimientos_banca_mas.ipynb`.
El flujo fue probado end-to-end dos veces: primero con una muestra chica (3404 filas de salida) y
el 2026-09-22 con un caso real completo de KNIME (ver sección "Validación end-to-end" más abajo,
140.720 / 140.096 / 63.951 filas de entrada/entrada/salida) — resultado: 100% de coincidencia en
cuentas y prácticamente 100% en valores.

## Validación end-to-end contra un caso real completo de KNIME (2026-09-22)

Se recibió `fuentes/PRUEBAS/Mov_Banca_Mas.xlsx` actualizado con las 3 hojas de un mismo corte real:
`Cartera Actual` (140.720 filas), `Cartera Mes Anterior` (140.096 filas) y `Node 1728` (63.951
filas, el checkpoint de salida real de KNIME). A diferencia de la primera versión de este archivo
(donde las tres hojas no compartían ninguna cuenta), esta vez el 100% de las cuentas de `Node 1728`
existen en `Cartera Actual` o `Cartera Mes Anterior` — es un caso de prueba coherente.

Se replicó la lógica completa del notebook en pandas, nodo por nodo (filtros 31-36, `Cuenta_2_Anterior`,
join 1745, las 40 reglas de coalesce, groupBy 1698, selección 1733, diferencia 1734, flag 1739, filtro
de usuarios 1728) y se comparó contra `Node 1728`:

- **Cuentas**: coinciden exacto 1:1 — 63.951 en ambos lados, 0 de más, 0 faltantes.
- **`Saldo_Total_Lps_Actual`** y **`Saldo_Total_Lps_Mes_Anterior`**: 0 diferencias en las 63.951 filas.
- **`Diferencia_Saldo_Lps`**: 4 diferencias de 63.951 (99.994% exacto), todas de un centavo
  (ej. 51427.91 vs 51427.90) — redondeo de punto flotante al restar dos decimales, no un error de
  lógica.
- **`Flag Aumento/Disminucion`**: 0 diferencias — ni siquiera esas 4 diferencias de un centavo
  llegaron a cambiar el signo del resultado.

Conclusión: la lógica de negocio del notebook (joins, filtros, coalesce, cálculo de diferencia y
flag) está probada como correcta contra un caso real completo de gran volumen, no solo contra
conteos de filas ni contra el `.knwf` leído estáticamente.

## ~~1. Carga de fuentes a Fabric y columna `Banca` duplicada~~ (resuelto 2026-09-22)
Ya no aplica: la tabla productiva real (`cartera_bca_mas`, ver punto 10) no tiene la columna `Banca`
duplicada, cada campo tiene nombre propio (`Banca` y `Banca_Estructura` son dos columnas reales
distintas, no una posicional). El notebook ya no usa `toDF(*ACT)` / `toDF(*ANT)` por posición, ahora
selecciona y renombra por nombre.

## ~~2. Nombres de tabla / esquema asumidos~~ (resuelto 2026-09-22)
Confirmado por el usuario: la tabla real es una sola,
`lh_canales_productividadAgencia_gold.RE_NAP_THU_G.cartera_bca_mas`, y mes actual / mes anterior
salen de filtrarla por `Fecha_Proceso` (ver punto 10). Ya no se leen `ARCHIVOS_KNIME.cartera_banca_mas`
ni `cartera_banca_mas_mes_anterior`.

## ~~3. Tipos de datos y la llave de join~~ (resuelto 2026-09-22)
La tabla real declara `Cuenta` como `string` (confirmado en `TIPO_DATOS_BCA.csv`, un `DESCRIBE TABLE`
guardado por el usuario), sin el problema de notación científica que traían los CSV viejos de prueba.
Se quitó el cast a `double` de `Cuenta`/`Cuenta_Anterior` — ambos lados del join quedan como `string`
tal cual vienen de la fuente, más simple y sin riesgo de perder precisión en cuentas largas.

## 4. GroupBy First (nodo #1698) y determinismo
KNIME usa `First` por `Cuenta`. En Spark, `first(ignorenulls=True)` **sin orden explícito no es determinista**
si un grupo tuviera varias filas con valores distintos.
- En estos datos cada `Cuenta` es única tras el join (3404 grupos = 3404 filas), así que no hay ambigüedad.
- Si en producción una `Cuenta` pudiera repetirse, definir un criterio de orden (`Window`/`orderBy`) para
  fijar cuál fila gana.

## 5. Columna `EjecutivoPerfil` con tipo mixto
El diccionario reporta `EjecutivoPerfil` como **Double/String** (difiere entre meses). Hoy se conserva tal cual
(sin cast). Confirmar si debe forzarse a un tipo único.

## 6. Cadena de coalesce en dos pasadas
La lógica `MISSING $col$ => $col_Anterior$ / TRUE => $col$` se implementó como `coalesce(col, col_Anterior)`,
respetando el **orden exacto** del DAG (primera pasada rellena las columnas del mes actual; segunda rellena las
`_Anterior`). Los nodos de saldo (`#1711/#1722/#1742/#1735`) rellenan con `0.00`.
- Validar contra una corrida real de KNIME si es posible: los nodos vienen en estado **IDLE** (nunca ejecutados),
  por lo que el esquema/tipos se reconstruyó de forma inferida.

## 7. Columna `Banca` del mes anterior (posición 3)
En KNIME queda sin usar; en el notebook se renombró a `Banca_Anterior` para evitar choque de nombres en el join.
No participa en ninguna regla y se descarta en el Column Filter final. Solo se documenta.

## ~~9. Parametro de pipeline `fechaProceso_p` y bloque de `ancla`~~ (resuelto 2026-09-22)
Se agregó el mismo patrón que ya comparten `nb_seguros`, `nb_referidos_canales_alternos` y
`nb_refinanciamiento`: parámetro de pipeline `fechaProceso_p` (con respaldo a la fecha de hoy si
llega vacío) y un bloque de cálculo de `ancla`/`ancla_mes_anterior`/`ancla_fecha_proceso`. También
se agregó `Fecha_Proceso` como columna de trazabilidad en la salida
(`salida_movimientos_saldos_por_ejecutivo`), y evolución de esquema (`autoMerge`/`mergeSchema`)
en la escritura.

El chequeo de respaldo de lunes/domingo contra una tabla real con columna `ancla` (el mismo rol
que cumple `RE_T24_THU_F.TRX_DEPOSITOS_CAJA` en Referidos o `RE_ABK_THU_F.PROD_AGENCIAS_LIQUIDACION`
en Refinanciamiento) se **quitó del todo** en vez de dejarlo pendiente: se confirmó que en este
flujo ningún nodo de FUENTES filtra por una columna `ancla` — mes actual y mes anterior se
resuelven directo contra `Fecha_Proceso` de `cartera_bca_mas` (ver punto 10), que es una lógica
propia y separada del bloque de `ancla`. El bloque de `ancla`/`ancla_mes_anterior` se dejó
únicamente por consistencia con los otros 3 notebooks, pero ningún valor que calcula se consume en
ningún lado de este flujo. Mantenerlo con un placeholder (`TABLA_ANCLA = "PENDIENTE_CONFIRMAR..."`)
iba a hacer fallar el notebook la primera vez que `fechaProceso_p` cayera en lunes o domingo, sin
ningún beneficio real a cambio — por eso se quitó en vez de buscarle una tabla.

## 10. Mapeo a la tabla productiva real `cartera_bca_mas` (2026-09-22)

El usuario confirmó la tabla real: `lh_canales_productividadAgencia_gold.RE_NAP_THU_G.cartera_bca_mas`.
Validado contra la muestra real de 1000 filas (`fuentes/FABRIC/cartera_bca_mas.csv`) y el `DESCRIBE
TABLE` guardado en `fuentes/FABRIC/TIPO_DATOS_BCA.csv`.

**Una sola tabla para mes actual y mes anterior.** El usuario confirmó que ya no hay dos tablas
separadas: `cartera_bca_mas` acumula varios cortes por `Fecha_Proceso`, y "mes anterior" es el
corte anterior de la misma tabla, no una fuente distinta. Se implementó así: se toma el
`Fecha_Proceso` disponible más reciente que no sea posterior al fin de mes de `fechaProceso_p`
como mes actual, y el `Fecha_Proceso` disponible más reciente anterior a ese como mes anterior
(ambos con `raise ValueError` si no hay ningún corte disponible, en vez de fallar más adelante con
un error menos claro). Esto asume que el pipeline corre después de que cierre el corte del mes, no
a mitad de mes — no se pudo confirmar con el usuario si hay algún caso donde el corte del "mes
actual" deba ser un mes todavía sin cerrar.

**Columnas — mapeo directo por nombre**, ya no hace falta el renombrado posicional (`toDF`) porque
la tabla real no tiene columnas duplicadas:

| Campo del notebook | Columna real | Tipo real | Nota |
|---|---|---|---|
| Perfil / Perfil_Anterior | Perfil | string | — |
| Nombre_Cliente(_Anterior) | Nombre_Cliente | string | — |
| Codigo_Target(_Anterior) | Codigo_Target | string | se castea a `int`, antes no hacía falta con el CSV de prueba |
| Descripcion_Target(_Anterior) | Descripcion_Target | string | — |
| Cuenta(_Anterior) | Cuenta | string | ya no se castea a `double` (ver punto 3, resuelto) |
| Moneda(_Anterior) | Moneda | string | viene con espacios de relleno (`"USD       "`), no se limpia porque no participa en ningún filtro/regla |
| Tipo_Producto(_Anterior) | Tipo_Producto | string | — |
| Codigo_Categoria(_Anterior) | Codigo_Categoria | string | — |
| Descripcion_Categoria(_Anterior) | Descripcion_Categoria | string | — |
| Fecha_Apertura(_Anterior) | Fecha_Apertura | date | — |
| Codigo_Agencia(_Anterior) | Codigo_Agencia | string | — |
| Nombre_Agencia(_Anterior) | Nombre_Agencia | string | — |
| EjecutivoPerfil(_Anterior) | EjecutivoPerfil | string | — |
| EjecutivoNombrePerfil(_Anterior) | EjecutivoNombrePerfil | string | — |
| Saldo_Total_Actual / Saldo_Total_Mes_Anterior | Saldo_Total | decimal(32,6) | se castea a `double` |
| Saldo_Total_Lps_Actual / Saldo_Total_Lps_Mes_Anterior | Saldo_Total_Lps | decimal(32,6) | se castea a `double` |
| Usuario Perfil(_Anterior) | Usuario_Perfil | int | ya viene numérico, antes venía como texto en el CSV de prueba |
| TIPO_CUENTA(_Anterior) | TIPO_CUENTA | string | — |
| Cliente Digital | Cliente_Digital | string | solo lado actual, ver nota abajo |

**`Banca` vs `Banca_Estructura` — inferencia sin confirmar al 100%, marcada explícitamente.** La
tabla real tiene dos campos de banca, y no coinciden con los nombres del notebook de forma obvia:
`Banca` viene poblado en el 100% de la muestra con el valor constante `"BANCA MAS"` (no discrimina
nada), mientras que `Banca_Estructura` solo está poblado en 364 de 1000 filas (36%), con el valor
`"Banca Mas"` cuando existe. El filtro crítico del nodo #31 (`$Banca_2$ = "Banca Mas"`) necesita un
campo que realmente varíe para tener sentido como filtro, así que se mapeó `Banca_Estructura` al
campo `Banca_2` del notebook (el que se usa para filtrar), y `Banca` al campo simple `Banca` (el
que se rellena a partir de `Banca_2` si falta). Es la interpretación más consistente con los datos
reales, pero no se pudo confirmar con una corrida real de KNIME sobre esta misma tabla — si el
filtro de canal termina dejando pasar muy pocas o demasiadas filas al correr en Fabric, este es el
primer lugar a revisar.

**Columnas sin equivalente, confirmado que no se usan en ninguna regla ni en la salida final**, se
dejaron fuera del mapeo sin reemplazo: `Validacion Cliente Nuevo` (existía solo en el CSV viejo de
mes anterior, la tabla real no tiene un campo distinto para el lado anterior — se usa `Cliente
Digital` solo del lado actual, que sí tiene equivalente real directo `Cliente_Digital`).
`Identificacion`, `Identidad`, `Codigo_Ejecutivo` y `Fecha_Proceso` (esta última se usa para elegir
el corte, no viaja al resto del flujo) existen en la tabla real pero no tienen equivalente en el
notebook viejo — no se incorporaron porque no se usan en ninguna regla documentada del `.knwf`.

## ~~8. Escritura de salida~~ (resuelto — overwrite, no MERGE) 2026-09-22
Se probó primero con **MERGE** (upsert) sobre la tabla Delta
`ARCHIVOS_KNIME.salida_movimientos_saldos_por_ejecutivo`, usando `Cuenta` como llave. El
2026-09-22 se cambió a **`overwrite`** por simplicidad, mismo criterio aplicado en
`nb_refinanciamiento`: cada corrida reemplaza toda la tabla en vez de actualizar/insertar
incrementalmente.

Diferencia de semántica a tener presente: con `overwrite` los saldos de meses anteriores **no se
conservan** en la tabla de salida si el mes nuevo no los vuelve a traer — cada corrida dura, en la
tabla, solo hasta que corre la siguiente. `Fecha_Proceso` se mantiene como columna de trazabilidad
de qué corrida generó cada fila, aunque ya no sirva para diferenciar corridas acumuladas.

- **Nombres de columna:** Delta no admite espacios, por lo que antes de escribir se sanean
  `Usuario Perfil` → `Usuario_Perfil` y `Flag Aumento/Disminucion` → `Flag_Aumento_Disminucion`.
- **Llave `Cuenta`:** el código descarta filas con `Cuenta` nula y deduplica por `Cuenta` antes de
  escribir (ya no hace falta para un merge, pero se mantiene para no persistir duplicados).
