# Blueprint — Migración KNIME → Fabric/PySpark (SETI)

Documento de contexto para que cualquier agente (o persona) que retome este trabajo pueda
orientarse sin tener que releer todo el historial de conversaci�n. Cubre los flujos en migraci�n
activa a la fecha de este documento (2026-09-23): **Seguros**, **Referidos Canales Alternos**,
**Refinanciamiento**, **Movimientos Banca M�s** y **Declinaciones D�bitos Autom�ticos**.

Este archivo es un índice y un resumen de decisiones — la fuente de verdad detallada de cada
flujo sigue siendo su propio `pendientestecnicos.md`, `Instrucciones.md` y el `.knwf` real. Este
blueprint no reemplaza esos archivos, apunta a ellos.

## 1. Cómo está organizado cada flujo

Cada carpeta de flujo (Seguros/, Referidos_Canales_Alternos/, Refinanciamiento/,
movimiento_banca_mas/, Declinaciones_Debitos_Automaticos/) sigue la misma convenci�n de
archivos:

| Archivo | Qué es | Cuándo consultarlo |
|---|---|---|
| `*.knwf` | El workflow real de KNIME (es un .zip). Fuente de verdad definitiva de las reglas de negocio. | Cuando hay que confirmar si el notebook reproduce fielmente una regla, o cuando algo "no cuadra" y se sospecha una mala transcripción. |
| `*.svg` | Export visual del workflow KNIME. | Para orientarse rápido en la topología antes de entrar al `.knwf`. |
| `Instrucciones.md` | Documentación nodo por nodo del `.knwf`, ya transcrita a prosa/pseudocódigo. Es la referencia principal para escribir el notebook. | Punto de partida al implementar o revisar un nodo. |
| `pendientestecnicos.md` | Bitácora de decisiones técnicas: qué se resolvió, qué quedó pendiente, qué se investigó y con qué evidencia. Cada sección nueva lleva fecha. Las resueltas se marcan con `~~tachado~~ (resuelto AAAA-MM-DD)`. | **El archivo más importante para retomar contexto de un flujo específico.** Léelo completo antes de tocar el notebook. |
| `preguntasfuncionales.md` | Preguntas de negocio abiertas, para mandarle a funcional/negocio. No se auto-responden con datos, requieren una persona. | Antes de asumir una regla de negocio ambigua. |
| `gps.md` | Bitácora día a día de la semana de construcción **inicial** de ese flujo (no se actualiza después). | Contexto histórico, no estado actual. |
| `lineage_salida_*.md` | Trazabilidad nodo→nodo de la construcción de la tabla de salida. | Al armar la selección final de columnas. |
| `fuentes/` | CSVs reales de Fabric (`fuentes/FABRIC` o `fuentes/fabric`) y datos de prueba de KNIME (`fuentes/PRUEBAS` o `fuentes/knime`), usados para validar mapeos y lógica contra datos reales, nunca se modifican. | Para cualquier validación de datos reales. |
| `nb_*.ipynb` | El notebook PySpark en desarrollo. | El entregable. |
| `nb_*.ipynb.before_<algo>_<timestamp>.bak` | Backups automáticos, uno por cada edición de código hecha en sesión. | Nunca se editan ni se leen salvo para recuperar una versión anterior a propósito. Se acumulan, no se borran solos. |

**Nota**: hay carpetas con nombres de flujo en mayúscula/minúscula inconsistente
(`movimiento_banca_mas` vs `Movimiento_Banca_Mas` vs `Movimientos_Banca_Mas` en distintos
mensajes del usuario) — en Windows esto da igual (filesystem case-insensitive), pero al escribir
rutas nuevas usar el nombre real de la carpeta tal como aparece en `ls`.

## 2. Convenciones y patrones que comparten los 4 notebooks

Estas convenciones se fueron descubriendo/estableciendo en Seguros primero y se replicaron
después a los otros 3. Si aparece un bug en una, revisar si la misma clase de bug existe en las
otras — históricamente sí ha pasado (ver sección 2.3).

### 2.1 Bloque `fechaProceso_p` + `Variables` (parámetro de pipeline)

Presente en los 4 notebooks. Estructura: una celda markdown "## Parametro de pipeline (fecha de
proceso)" + código, luego "## Variables" + código.

Celda de Parámetros (idéntica en los 4):
```python
fechaProceso_p = None

import datetime

if not fechaProceso_p:
    fechaProceso_p = datetime.date.today().strftime("%Y-%m-%d")
```
El chequeo es `if not fechaProceso_p` (no `is None`) porque el pipeline de Fabric, cuando el
parámetro base no está enlazado, inyecta un string vacío `""`, no `None`.

Celda de Variables (forma canónica, converge en los 4 notebooks salvo el nombre de
`<TABLA_ANCLA>`):
```python
from datetime import datetime
fechaProceso_p = fechaProceso_p.strip()
ancla = fechaProceso_p.replace('-', '')
ancla_fecha_proceso = fechaProceso_p.replace('-', '')
_filas_mes_anterior = spark.sql(f"""
    SELECT DATE
    FROM RE_NAP_THU_T.HOLIDAY_v01
    WHERE DATE <= last_day(add_months(to_date('{fechaProceso_p}', 'yyyy-MM-dd'), -1))
    AND DAY_TYPE = 'W'
    ORDER BY DATE DESC
    LIMIT 1
""").collect()
ancla_mes_anterior = str(_filas_mes_anterior[0][0])[:10].replace('-', '') if _filas_mes_anterior else None
dia_semana = datetime.strptime(fechaProceso_p, '%Y-%m-%d').weekday()
if dia_semana in (0, 6):
    existe = spark.sql(f"SELECT COUNT(1) FROM <TABLA_ANCLA> WHERE ancla = '{ancla}'").collect()[0][0]
    if existe == 0:
        ancla = str(spark.sql(f"SELECT MAX(ancla) FROM <TABLA_ANCLA> WHERE ancla < '{ancla}'").collect()[0][0])
spark.conf.set("ancla", ancla)
spark.conf.set("ancla_mes_anterior", ancla_mes_anterior or "")
spark.conf.set("ancla_fecha_proceso", ancla_fecha_proceso)
print(ancla_mes_anterior); print(ancla); print(ancla_fecha_proceso); print(fechaProceso_p)
```
El bloque `if dia_semana in (0, 6)` (lunes o domingo) es un respaldo: si el `ancla` calculado no
existe todavía en la tabla real (por ejemplo, el dato del fin de semana aún no cargó), cae al
último `ancla` disponible antes de esa fecha.

**`<TABLA_ANCLA>` por flujo:**
| Flujo | `<TABLA_ANCLA>` | Estado |
|---|---|---|
| Seguros | `RE_NAP_THU_F.PROD_AGENCIAS_PASIVOS` | Nunca confirmada, ni validada como correcta ni como incorrecta. Pendiente abierto. En notebooks auxiliares de carga de fuentes de Seguros (`Seguros/carga_fuentes/*`) la tabla de respaldo de `ancla` depende de la fuente de cada notebook; ver seccion 2.2. |
| Referidos Canales Alternos | `RE_T24_THU_F.TRX_DEPOSITOS_CAJA` | Confirmada real. |
| Refinanciamiento | `RE_ABK_THU_F.PROD_AGENCIAS_LIQUIDACION` | Confirmada real. |
| Movimientos Banca Más | *(ninguna — bloque quitado)* | Se removió el `if dia_semana...` completo: se confirmó que ningún nodo de este flujo filtra por `ancla`, el bloque quedaría de adorno y solo agregaba riesgo de que el notebook fallara los lunes/domingos contra una tabla inexistente. Se dejó solo el cálculo de `ancla`/`ancla_mes_anterior`/`ancla_fecha_proceso` por consistencia, sin el chequeo de respaldo. |

Dos bugs de esta clase, ya corregidos en los 4 notebooks:
- **`IndexError` / lista vacía**: si `fechaProceso_p` llega como `""` (parámetro de pipeline sin
  enlazar) y el chequeo era `is None`, nunca se dispara el default, y la consulta a
  `HOLIDAY_v01` con una fecha inválida devuelve 0 filas, y `_filas_mes_anterior[0][0]` explota.
  Fix: `if not fechaProceso_p` + guardar el `.collect()` en una variable y chequear si está vacía
  antes de indexar.
- **`AttributeError: module 'datetime' has no attribute 'strptime'`**: la celda de Parámetros
  hace `import datetime` (módulo); si la celda de Variables no hace `from datetime import
  datetime` (la clase) antes de llamar `.strptime()`, el nombre `datetime` en el namespace global
  sigue siendo el módulo. Fix: `from datetime import datetime` como primera línea de Variables.

### 2.2 Columna `Fecha_Proceso` de trazabilidad

Los 4 notebooks agregan `Fecha_Proceso` (= `fechaProceso_p`) a su(s) tabla(s) de salida antes de
persistir, para saber qué corrida generó cada fila.

Esta regla aplica también a notebooks auxiliares que materializan fuentes intermedias para otros
flujos. El 2026-09-23 se extendió explícitamente a los notebooks ubicados en
`Seguros/carga_fuentes/`: cada tabla final escrita por esos notebooks debe incluir
`Fecha_Proceso = fechaProceso_p` antes del `saveAsTable`.

Para esos notebooks auxiliares, el respaldo de `ancla` se valida contra la fuente real de cada
proceso, no contra la tabla destino:

| Notebook | Tabla/columna usada para respaldo de `ancla` |
|---|---|
| `nb_sales_force_reg_base_originacion_paf.ipynb` | `RE_STA_THU_F.REG_GESTIONES_COMPLETAS.ANCLA` |
| `nb_sales_force_reg_colocacion_paf.ipynb` | `RE_STA_THU_F.REG_GESTIONES_COMPLETAS.ANCLA` |
| `nb_sales_force_reg_seguros_paf.ipynb` | `RE_STA_THU_F.REG_GESTIONES_COMPLETAS.ANCLA` |
| `nb_sales_force_reg_cobranzas_paf.ipynb` | `RE_VPLUS_THU_F.REG_COBRANZA_PAF.ANCLA` |
| `nb_sales_force_reg_tc_tipo_paf.ipynb` | `RE_VPLUS_THU_F.VISION_HN_TIPO_PAF.FECHA_CARGA`, transformada con `replace(cast(FECHA_CARGA as string), '-', '')` para compararla con `ancla` (`yyyyMMdd`). |


Hay dos patrones en uso, **no unificados a propósito** — el usuario decidió simplificar caso por
caso:

- **MERGE (upsert)**: `Seguros`, pero solo `historico_paf` desde el 2026-09-28 — a proposito,
  porque su regla de negocio es acumular meses ya cerrados. Las otras 3 salidas de Seguros
  (auto, paf, inxu) se cambiaron a overwrite ese mismo dia, mismo criterio que el resto.
  ```python
  if spark.catalog.tableExists(tabla_destino):
      destino = DeltaTable.forName(spark, tabla_destino)
      spark.conf.set("spark.databricks.delta.schema.autoMerge.enabled", "true")
      (destino.alias("t").merge(df.alias("s"), f"t.{llave} = s.{llave}")
          .whenMatchedUpdateAll().whenNotMatchedInsertAll().execute())
  else:
      df.write.format("delta").option("mergeSchema", "true").saveAsTable(tabla_destino)
  ```
  Semántica: acumula histórico entre corridas (los datos de meses anteriores se conservan).

- **overwrite puro**: `Referidos_Canales_Alternos` (siempre fue así), `Refinanciamiento` y
  `movimiento_banca_mas` (cambiados de MERGE a overwrite el 2026-09-21/22, a pedido explícito del
  usuario: *"no sé por qué hay un if o else, solo es sobreescribir y ya"*), y desde el
  2026-09-28 también `salida_seguros_auto`, `salida_seguros_paf` y `salida_seguros_inxu` de
  Seguros (mismo pedido). `historico_paf` es la única salida que sigue en MERGE, a propósito.
  ```python
  df_persistir.write.mode("overwrite").format("delta").option("mergeSchema", "true").saveAsTable(tabla_destino)
  ```
  Semántica: cada corrida reemplaza toda la tabla — los datos de meses anteriores **no se
  conservan** si el mes nuevo no los vuelve a traer. Replica el comportamiento del proceso KNIME
  original (que sobrescribía un csv completo cada corrida).

**Regla práctica**: si el usuario pide simplificar una celda de persistencia de otro flujo, es
muy probable que quiera este mismo cambio (MERGE → overwrite). No asumirlo solo, pero es el
patrón esperado.

### 2.4 Helpers `c()` / `alinear()` (solo Refinanciamiento, por ahora)

```python
def c(nombre):
    return col(f"`{nombre}`")

def _clave(nombre):
    return "".join(ch for ch in nombre.lower() if ch.isalnum())

def alinear(df, esperadas, origen):
    disponibles = {_clave(x): x for x in df.columns}
    faltantes = [n for n in esperadas if _clave(n) not in disponibles]
    if faltantes:
        raise ValueError(f"{origen}: faltan columnas {faltantes}. Disponibles: {df.columns}")
    return df.select(*[c(disponibles[_clave(n)]).alias(n) for n in esperadas])
```
`c()` evita el problema de columnas con espacios/puntos que Spark interpreta como acceso a
struct. `alinear()` normaliza nombres (minúsculas, solo alfanumérico) para matchear columnas
reales aunque cambien mayúsculas/espacios/guiones, y **aborta con un error explícito y legible**
si falta algo — este error (`ValueError: ... faltan columnas [...]. Disponibles: [...]`) ha sido
la herramienta de diagnóstico más útil para descubrir drift de esquema real en Fabric (ver
`Tipo de Prestamo II` y `SEGMENTO` en Refinanciamiento, sección 4).

### 2.5 Limpieza de comentarios y `display`/`print`

Convención aplicada a pedido explícito del usuario, notebook por notebook (no es automática):
quitar todos los comentarios `#` explicativos del código, y comentar (`# display(...)`) todas las
llamadas a `display()`/`print()` intermedias, dejando activa únicamente la última (la que valida
la tabla ya persistida al final).

Estado por flujo:
- **Seguros**: NO se aplicó esta limpieza — el notebook conserva comentarios extensos a
  propósito (documentan hallazgos de validación con datos reales, fechas de corrección, etc.). No
  tocar los comentarios de este notebook salvo pedido explícito.
- **Referidos Canales Alternos**: aplicada 2026-09-19.
- **Refinanciamiento**: aplicada 2026-09-20.
- **Movimientos Banca Más**: aplicada 2026-09-22, con el matiz de que el último `display` (lectura
  de la tabla ya persistida) quedó explícitamente activo.

Script usado (tokenize-based, evita falsos positivos de `#` dentro de strings):
```python
import tokenize, io
# localizar tokens tokenize.COMMENT exactos, eliminarlos,
# normalizar cualquier display(...) (activo o ya comentado) a "# display(...)",
# colapsar líneas en blanco resultantes.
```

### 2.6 Celdas de documentación al inicio del notebook

Convención aplicada en Referidos, Refinanciamiento y Movimientos Banca Más (Seguros ya tenía la
suya desde antes): 3 celdas markdown al principio del notebook —
1. Título + descripción + referencia a `Instrucciones.md`/`lineage_*.md`.
2. Tabla de mapeo a fuentes reales.
3. Changelog con fechas.

### 2.7 Backups antes de cada edición

Patrón usado en **todas** las ediciones de notebook de esta migración (vía Bash + `shutil.copy2`,
nunca se salta este paso):
```python
import shutil, datetime
ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
shutil.copy2(ruta_original, ruta_original.replace('.ipynb', f'_before_<descripcion>_{ts}.bak'))
```
Después de cada edición: validar que el `.ipynb` sigue siendo JSON válido, correr `ast.parse()`
por celda de código, y un chequeo de "uso antes de definición" (regex sobre `df_\w+\s*=` y sus
usos por índice de celda).

### 2.8 Metodología de inspección de `.knwf`

El `.knwf` es un `.zip`. Para validar que el notebook reproduce fielmente una regla real:
```python
import zipfile
with zipfile.ZipFile(ruta_knwf) as z:
    z.extractall(carpeta_destino)
```
Dentro, cada nodo es una carpeta `Nombre del Nodo (#id)/settings.xml` (XML con namespace
`http://www.knime.org/2008/09/XMLConfig`). Para leer las reglas reales (Rule Engine, Row Filter,
Joiner, GroupBy, etc.) hay que aplanar el XML a un dict `path/a/la/clave -> valor` (los `<entry>`
son hojas, los `<config>` son contenedores anidados). Los primeros 3-4 elementos de un array
`rules` suelen ser comentarios de plantilla (`// enter ordered set of rules...`) — hay que
filtrarlos y quedarse solo con las reglas reales.

Para reconstruir el **orden de ejecución real** (crítico cuando hay muchos nodos de tipo
coalesce encadenados, como en Movimientos Banca Más — el orden importa porque cada nodo puede
depender del resultado del anterior), parsear `workflow.knime` (XML en la raíz del zip
extraído): tiene una sección `nodes` (id → carpeta) y una sección `connections`
(`sourceID`/`destID`), de ahí se arma el grafo dirigido real.

Este método ya destapó hallazgos reales que **no** eran evidentes solo leyendo `Instrucciones.md`:
- Movimientos Banca Más: confirmó que las 40 reglas de coalesce del notebook coinciden 1:1, en el
  mismo orden exacto, con los 40 nodos Rule Engine reales (incluida una columna que se llena en
  dos pasadas distintas, `Banca_2`).
- Seguros: confirmó que el filtro `MISSING $MONTO_LPS$ => TRUE` (nodo #2407/#2466, `include =
  false`) es exactamente `filter(col("MONTO_LPS").isNotNull())` — o sea que el notebook está bien
  y el problema real (ver sección 4, Seguros) es de datos, no de código.

### 2.9 Validación end-to-end con datos reales

Patrón repetido en los 4 flujos cuando hay un Excel de KNIME con hojas de entrada + una hoja de
salida real (`Node <id>` o similar):
1. Extraer las hojas a CSV con `openpyxl` (`read_only=True, data_only=True`) — nunca abrir el
   Excel original para editar, ni tocarlo.
2. **Verificar primero que las hojas comparten cuentas/llaves reales entre sí** (intersección de
   conjuntos) antes de replicar nada — más de una vez el archivo de prueba resultó ser 3 extractos
   independientes sin relación entre sí (0% de overlap), lo cual invalida cualquier comparación
   de valores aunque los conteos de fila "cuadren por casualidad". Cuando esto pasa, hay que
   pedir un archivo nuevo donde las hojas salgan de la misma corrida real.
3. Replicar la lógica completa del notebook en pandas, nodo por nodo, en el mismo orden.
4. Comparar contra la hoja de salida real: conteo de filas, intersección exacta de llaves, y
   diferencias de valor columna por columna (redondear antes de comparar floats — diferencias de
   redondeo de centavo por aritmética de punto flotante son normales, no son bugs).

Con esta metodología: **Refinanciamiento** dio 100% de coincidencia contra
`Insumos_Refinanciamiento.xlsx` (619 filas de salida). **Movimientos Banca Más** dio 100% de
coincidencia en cuentas y 99.994% en valores contra un caso real de 63.951 filas de salida (4
diferencias de un centavo, atribuibles a redondeo).

### 2.10 Ambiente local

- Intérprete Python para el Bash tool en esta máquina Windows:
  `/c/Users/CAA4746/AppData/Local/Programs/Python/Python311/python` (el `python`/`python3`
  normal resuelve a un stub de Windows Store que falla).
- Delta/Spark real no corre en local (limitación de `winutils` en Windows) — toda validación de
  escritura Delta es analítica/simulada, nunca ejecutada de verdad fuera de Fabric.
- El notebook del **workspace de Fabric puede quedar desactualizado respecto al archivo local**
  — no se sincronizan solos. Pasó al menos una vez con `nb_seguros.ipynb` (un error reportado en
  Fabric ya estaba corregido en el archivo local). Siempre recordarle al usuario copiar el
  contenido actualizado a mano.

### 2.11 Principio operativo estándar: "no asumas"

Instrucción repetida y reforzada muchas veces por el usuario a lo largo de esta migración:
**nunca asumir ni adivinar un mapeo, una regla de negocio o una causa de bug — validar con datos
reales, o si no se puede validar, hacer la pregunta puntual en vez de aplicar un parche
"razonable"**. Varias veces se corrigió una conclusión apresurada (ej. Tipo Prestamo I/II en
Refinanciamiento) después de que el usuario pidiera explícitamente verificar con datos reales en
vez de asumir. Cualquier agente que retome este trabajo debe mantener este estándar: si hace
falta adivinar, hay que preguntar, no adivinar y seguir.

## 3. Índice de tablas fuente y salida por flujo

### Seguros
| Salida | Tabla real | Persistencia |
|---|---|---|
| Auto (nodo 1080) | `lh_canales_productividadAgencia_gold.RE_VPLUS_THU_T.salida_seguros_auto` | MERGE |
| PAF (nodo 2414) | `lh_canales_productividadAgencia_gold.RE_VPLUS_THU_T.salida_seguros_paf` | MERGE |
| Histórico PAF | `lh_canales_productividadAgencia_gold.RE_VPLUS_THU_T.historico_paf` | MERGE, solo se actualiza el día 1 de cada mes (regla de negocio confirmada con Augusto Cárcamo, 2026-09-16: nunca debe traer el mes en curso) |
| Inxu (nodo 1079) | `lh_canales_productividadAgencia_gold.RE_VPLUS_THU_T.salida_seguros_inxu` | MERGE |

Fuentes principales: `HN_ACS_THU_F.BASE_SEGURO_POLIZA_AUTO`, `RE_NAP_THU_G.colocacion_paf`,
`RE_STA_THU_F.COBRANZA_PAF`, `RE_NAP_THU_G.base_originacion_paf`, `RE_NAP_THU_G.colocacion_tc`,
`RE_VPLUS_THU_T.CTAS_TIPO_PAF`, `RE_NAP_THU_F.CARTERA_BANCA_SEGUROS`,
`RE_NAP_THU_F.APERTURAS_BANCA_SEGUROS`, `Listas_SP_THU_F.maestro_consolidado`,
`RE_T24_THU_F.PROD_AGENCIAS_CLIENTES_T24`, `Listas_SP_THU_F.rezago_seguro_auto`,
`RE_T24_THU_F.TASA_CAMBIO_COMPRA` (tasa de cambio dinámica, reemplazó una constante quemada).

**Notebooks de este flujo — cuidado, hay varios archivos parecidos en la carpeta:**
- `nb_seguros.ipynb` — **el canónico**, el que se sigue editando.
- `nb_sales_force_reg_seguros_paf.ipynb` — notebook aparte, genera `colocacion_tc`.
- `nb_sales_force_reg_colocacion_paf .ipynb` (con espacio en el nombre de archivo, ojo) — otro
  notebook aparte relacionado a colocación PAF.
- `nb_seguros_V2.ipynb`, `nb_seguros_copu.ipynb`, `nb_seguros_upload_clean.ipynb`,
  `nb_seguros_hn_parte2.ipynb`, `nb_seguros.pre_upload_metadata_backup.ipynb` — **copias/versiones
  alternativas, no son las que se están editando activamente**. No asumir que son equivalentes al
  canónico sin comparar primero.

### Referidos Canales Alternos
| Salida | Tabla real |
|---|---|
| Migración canales alternos | `lh_canales_productividadAgencia_gold.RE_NAP_THU_G.migracion_canales_alternos` |
| Migración canales alternos (pre-dedup) | `lh_canales_productividadAgencia_gold.RE_NAP_THU_G.migracion_canales_alternos_pre_dedup` |
| Mix retiros ATM/ventanilla | `lh_canales_productividadAgencia_gold.RE_NAP_THU_G.mix_retiros_atm_ventanilla` |

Todas con `overwrite` (`mode("overwrite")` + `overwriteSchema`/`mergeSchema`).

Fuentes reales (mapeadas 2026-09-19, reemplazando tablas `ARCHIVOS_KNIME.*` de staging):
`RE_NAP_THU_F.PROD_AGENCIAS_CANALES_ALTERNOS`, `RE_ARC_THU_F.PROD_AGENCIAS_TXN_ATM`,
`Listas_SP_THU_F.LISTADO_AGENCIAS_ATM`, `RE_T24_THU_F.TRX_DEPOSITOS_CAJA` (también sirve de
`TABLA_ANCLA`), `Listas_SP_THU_F.MAESTRO_CONSOLIDADO`.

Notebook único y canónico: `nb_referidos_canales_alternos.ipynb`.

### Refinanciamiento
| Concepto | Valor real |
|---|---|
| `TABLA_DESEMBOLSOS` | `lh_canales_productividadAgencia_gold.RE_NAP_THU_G.desembolsos_canal` (¡ojo! el nombre correcto es `desembolsos_canal`, **no** `desembolsos_productos` — este último fue un nombre supuesto que resultó incorrecto, corregido 2026-09-21) |
| `TABLA_LIQUIDACION` / `TABLA_MATRIZ` | `RE_ABK_THU_F.PROD_AGENCIAS_LIQUIDACION` (misma tabla física para ambos conceptos) |
| `TABLA_SALIDA` | `lh_canales_productividadAgencia_gold.RE_NAP_THU_G.refinanciamiento` (llave `Numero_Prestamo`, se le agrega `Fecha_Proceso`) |
| Tasa USD→LPS (`TASA_USD_LPS`) | `lh_canales_productividadAgencia_silver.RE_T24_THU_F.TASA_CAMBIO_COMPRA`, última `TASA` con `MONEDA = 'USD'` por `DATE_TIME` (celda 5; desde 2026-11-20) |
| Calendario hábil | `RE_NAP_THU_T.HOLIDAY_v01` (`DAY_TYPE = 'W'`), solo para calcular `ancla_mes_anterior` (celda 10) |
| Resumen | 3 lecturas: `desembolsos_canal` (celda 15), `PROD_AGENCIAS_LIQUIDACION` (celda 16, dos veces: base y matriz de códigos de pago) y la tasa; 1 escritura: `refinanciamiento`. `TABLA_MATRIZ` se define pero no se usa (la matriz sale de `TABLA_LIQUIDACION`). No lee archivos CSV/Excel. |
| Persistencia | overwrite (cambiado de MERGE, 2026-09-21) |

Notebook único y canónico: `nb_refinanciamiento.ipynb`. Ojo con `nb_refinanciamiento - copia.ipynb`
en la misma carpeta — es una copia, no el archivo activo.

### Movimientos Banca Más
| Concepto | Valor real |
|---|---|
| Fuente única (mes actual y mes anterior) | `lh_canales_productividadAgencia_gold.RE_NAP_THU_G.cartera_bca_mas`, filtrada dos veces por `Fecha_Proceso` (más reciente disponible = mes actual, el disponible anterior a ese = mes anterior). Reemplaza las 2 tablas viejas `ARCHIVOS_KNIME.cartera_banca_mas` / `cartera_banca_mas_mes_anterior`. |
| Salida | `lh_canales_productividadAgencia_gold.RE_NAP_THU_G.movimientos_saldos_por_ejecutivo` |
| Persistencia | overwrite (cambiado de MERGE, 2026-09-22) |

Notebook único y canónico: `nb_movimientos_banca_mas.ipynb`.

### Declinaciones D�bitos Autom�ticos
| Concepto | Valor actual |
|---|---|
| Fuentes KNIME originales | `Mes Anterior - DAU.csv`, `Declinaciones II.csv`, `RPS.csv` y tabla manual de pesos de motivo (`Table Creator #2120`). |
| Salida provisional | `lh_canales_productividadAgencia_gold.RE_NAP_THU_G.declinaciones_debitos_automaticos` |
| Persistencia | overwrite |
| Tabla de respaldo de `ancla` | `RE_NAP_THU_F.CARTERA_BANCA_SEGUROS`, por instrucci�n del usuario del 2026-09-23. |

Notebook �nico y can�nico: `nb_declinaciones_debitos_automaticos.ipynb`.

## 4. Estado y pendientes por flujo (a la fecha de este documento)

### Seguros — pendiente crítico resuelto 2026-09-23 (`salida_seguros_paf` daba 0 filas)

**Causa raíz confirmada y corregida.** Se rastreó la causa completa:
- El código era correcto: se confirmó contra el `.knwf` real que el filtro de los nodos #2407 y
  #2466 (`MISSING $MONTO_LPS$ => TRUE`, `include=false`) equivale exactamente a
  `filter(col("MONTO_LPS").isNotNull())`, tal como está en el notebook.
- El problema era de esquema, no de datos ni de lógica: `df_cobranza_paf` leía de
  `lh_canales_productividadAgencia_silver.RE_STA_THU_F.COBRANZA_PAF`. Esa tabla resultó ser una
  tabla distinta a la real — 0 cuentas en común con `colocacion_paf`/`base_originacion_paf`
  incluso a escala completa (no solo muestra), mismo formato de 19 dígitos en ambos lados (no era
  problema de tipo/padding), y con `IDENTIDAD` trayendo valores tipo `DEV_IDE_435289` que parecían
  datos de prueba.
- **Corregido**: el usuario confirmó que la tabla real está en
  `lh_canales_productividadAgencia_gold.RE_NAP_THU_G.COBRANZA_PAF` (mismo esquema gold que ya usan
  `colocacion_paf`, `base_originacion_paf` y `colocacion_tc` — no en silver). Se actualizó
  `df_cobranza_paf` en `nb_seguros.ipynb` (2026-09-23). Esto corrige ambas ramas (Colocación PAF y
  Base Originación), porque las dos dependen del mismo `df_cobranza_paf`.
- Pendiente de confirmar en la próxima corrida real en Fabric: que `salida_seguros_paf`
  efectivamente traiga filas ahora (no se pudo re-ejecutar Spark real desde acá para verificarlo
  de punta a punta). Detalle completo en `Seguros/pendientestecnicos.md`.

Otros pendientes abiertos de menor prioridad (ver `pendientestecnicos.md` para el detalle
completo, la mayoría de las entradas ya están resueltas y tachadas):
- `TABLA_ANCLA` de Seguros (`RE_NAP_THU_F.PROD_AGENCIAS_PASIVOS`) nunca confirmada.
- Confirmar si `CARTERA_BANCA_SEGUROS`, `APERTURAS_BANCA_SEGUROS` y
  `PROD_AGENCIAS_CLIENTES_T24` acumulan histórico o se sobrescriben en cada carga.
- Confirmar si el proceso "robot.hn.ws" (Camino B) sigue activo.
- `df_2555` es una rama sin salida en el notebook, con un mismatch de tipos real si algún día se
  conecta a algo (informativo, no bloquea nada mientras no se use).

### Referidos Canales Alternos — sin pendientes críticos abiertos

Todo lo importante en `pendientestecnicos.md` está resuelto y tachado. Quedan dos ítems menores
sin urgencia: validar tamaño de muestra (informativo) y una sospecha de corrupción de la columna
`CLIENTE` en un csv de validación (ya se determinó que no es un bug del notebook).

Pendiente separado, de infraestructura, no de lógica: un error de pipeline
`InvalidExternalReferenceConnection` ("Invalid datasourceObjectId: 2026-09-21 passed. It should be
a valid Guid.") — parece un problema de configuración del pipeline (una fecha cayó en un campo
que esperaba un GUID de conexión), no del notebook. Nunca se recibió la captura de pantalla
pedida para diagnosticarlo a fondo — sigue sin resolver.

### Refinanciamiento — un pendiente crítico de negocio, resto validado

**El filtro `CANALES_INCLUIDOS` está incompleto.** Solo se confirmó con evidencia real (mismo
porcentaje exacto en la fuente vieja de KNIME y la nueva de Fabric) el mapeo `Banca Privada` →
`BANCA PRIVADA`, ya aplicado en el código. Los otros 5 canales que el flujo debe incluir
(`Agencias`, `Banca Mas`, `Fico Auto`, `Proyecto Indura`, `CAT`) siguen con su nombre viejo, que
no matchea contra los valores reales de Canal en `desembolsos_canal` (`AGENCIA`, `EMPRENDEDOR`,
`VENTANILLA`, `XXXX`, y `BANCA PRIVADA` ya resuelto). Mientras esto no se resuelva, la salida real
del flujo está **subestimada** (solo pasan préstamos de canal Banca Privada). El detalle completo
de la comparación de porcentajes y las hipótesis está en `pendientestecnicos.md`.

Otros pendientes:
- Pregunta de negocio abierta: la reclasificación real "Fiduciarios"/"Fiduciarios Refinanciados" →
  "Ficocredito" que aparece en `Tipo_de_Prestamo_II` (9-10% de los casos) — el dato ya está
  mapeado correctamente (columna real distinta, ya no es una inferencia/duplicado), pero el
  significado de negocio de esa reclasificación sigue sin confirmar.
- Confirmar si la tasa de conversión USD→LPS observada en los datos reales (26.865) debería ser
  la misma que la tasa que usa el nodo 95, o son conceptos distintos. **2026-11-20:** `TASA_USD_LPS`
  ya no es la constante 26.4491; se lee de `RE_T24_THU_F.TASA_CAMBIO_COMPRA` (lakehouse silver, última
  fila con `MONEDA = 'USD'` ordenada por `DATE_TIME` desc), igual que en `nb_seguros_V2`. Está en la
  celda de parámetros y la fórmula del nodo 95 no cambió. Limitación: toma la tasa más reciente de
  la tabla, no la del día de `fechaProceso_p`. Sin validar en Fabric (no hay conexión desde aquí):
  hay que correr el notebook y confirmar que la tabla/columnas existen y que `Pago Ptmo Dolares Lps`
  sale con la tasa esperada. Backup: `nb_refinanciamiento_before_tasa_cambio_20261120_134729.bak`.
- La celda de autochequeo (`FILAS_ESPERADAS` vs `obtenido`) es solo informativa: va a mostrar
  "DIFIERE" contra volúmenes de producción reales porque está calibrada contra el set de prueba
  de 619 filas de KNIME. No es un error, es un resabio de la validación end-to-end.

### Movimientos Banca Más — dos pendientes de confirmación, sin bloqueantes de código

- `Banca_Estructura` se mapeó como el equivalente real de `Banca_2` (el campo que usa el filtro
  crítico de canal "Banca Mas") en vez de `Banca` (que viene constante en 100% de las filas,
  "BANCA MAS", y no puede ser el campo que filtra nada). Es una inferencia con buena evidencia
  estadística, no confirmada al 100% con una corrida real de KNIME sobre esta misma tabla.
- Se asume que "mes actual" siempre corresponde a un corte ya cerrado (el `Fecha_Proceso`
  disponible más reciente ≤ fin de mes de `fechaProceso_p`). No se confirmó si existe algún
  escenario donde el pipeline deba correr contra un mes todavía en curso.

Ninguno de los dos bloquea la ejecución — en el peor caso, si están mal, dan un resultado
numéricamente incorrecto sin lanzar ningún error. Existe un Excel de mapeo dedicado
(`mapeo_cartera_bca_mas.xlsx`, 5 pestañas) que documenta ambos hallazgos con la evidencia
completa, para que negocio los revise.

#### Refinanciamiento — validación contra el reporte de Leidy (2026-11-26)

Archivos en `Refinanciamiento/fuentes/Leydi/`: `Revision_Refinanciamintos_30Oct26.xlsx` (hoja "Data Tabla" =
salida de Fabric con columnas Validacion/Revisar; hoja "Data Reporte" = salida de KNIME, 927 filas, encabezado
en la fila 2) y las fuentes/destino exportadas de Fabric: `desembolsos_canal.csv` (1.602), `PROD_AGENCIAS_LIQUIDACION.csv`
(9.188), `TASA_CAMBIO_COMPRA.csv`, `HOLIDAY_v01.csv`, `refinanciamiento.csv` (895 filas, `Fecha_Proceso` 2026-10-30).
Estructura del notebook: la base es `desembolsos_canal` ya filtrada (una fila por préstamo) y los pagos se
enganchan por left join desde `PROD_AGENCIAS_LIQUIDACION`; un préstamo sin pagos queda igual en la salida, con
las columnas de pago vacías.

Cruce por `Numero_Prestamo`: 890 comunes, 37 solo en el reporte, 5 solo en la tabla (coincide con Leidy).

| Hallazgo de Leidy | Causa verificada con datos |
|---|---|
| Columnas de pago vacías | `PROD_AGENCIAS_LIQUIDACION` solo trae `FECHA_VALIDA` 2026-06-30, 07-31 y 09-24 (anclas 6/30, 7/31, 9/24): **0 de los 895 préstamos de la salida (aperturas de octubre) tienen una sola fila de pago**. El reporte de KNIME sí trae pagos (766 con `CREDITO_CUENTA_LPS`, 195 con `Pagos Ficohsa`). Es un problema de la fuente (falta cargar octubre), no del notebook. |
| 200 con `Fondos Nuevos Neto` distinto (mido 201) | 182 = exactamente el `Pagos Ficohsa` del reporte que a la tabla le falta (misma causa de arriba). 19 = diferencia de tasa USD en `Monto_Lps`, ver abajo. |
| 37 en reporte y no en tabla | 25 son `Canal = 'Banca Privada'` (29 en el reporte): el notebook filtra por `'BANCA PRIVADA'` en mayúsculas y la tabla ahora trae `'Banca Privada'`; 6 son `Banca Mas` y existen en `desembolsos_canal` pero no en la salida (ver abajo); 3 son `XXXX`; 3 no existen en `desembolsos_canal`. |
| 5 en tabla y no en reporte | 5 préstamos de `Agencias` abiertos del 13 al 31 de octubre (`21-459-471709`, `21-459-471960`, `21-459-471996`, `21-459-472224`, `21-657-471039`). KNIME no los tiene; sin causa confirmada (probable insumo de KNIME con fecha de extracción anterior). |

- **Defecto del notebook (confirmado):** `CANALES_INCLUIDOS` compara con `isin` sensible a mayúsculas. Con el export actual
  `desembolsos_canal` tiene 26 `Banca Privada` y la salida 0. Corrección propuesta: comparar en minúsculas
  (`lower(trim(Canal))` contra la lista en minúsculas). **Aplicada el 2026-11-26** en la celda 20 (`lower` agregado al
  import de la celda 3); copia previa `nb_refinanciamiento_before_filtro_canal_20261126_231143.bak`. El usuario subió
  primero la versión de Fabric: solo difería de la local en `fechaProceso_p = "2026-10-30"`. Simulado con el export actual de
  `desembolsos_canal`, el filtro deja 927 préstamos (Agencias 660, CAT 127, Fico Auto 58, Banca Mas 56, Banca Privada 26), igual al
  reporte de Leidy. Quedan 6 diferencias en cada sentido (3 `XXXX` + 3 ausentes de `desembolsos_canal` contra los 5 de
  `Agencias` solo en tabla + 1). Sin ejecutar en Fabric.
- **19 `Monto_Lps` distintos:** todos USD, razón constante 0,99947. La tabla usa 26,908 y el reporte 26,8937. Viene
  de `desembolsos_canal` (columna `Monto_Lps` calculada aguas arriba), no del notebook. La tasa de `TASA_CAMBIO_COMPRA`
  más reciente es 26,9080 (2026-11-03) y la del 2026-10-30 es 26,9107.
- **`TASA_USD_LPS` dinámica (cambio del 2026-11-20):** no influye en estos hallazgos, porque `PAGO_PTAMO_USD` está vacío
  en toda la salida y `Pago_Ptmo_Dolares_Lps` da 0.
- **7 `Banca Mas` presentes en `desembolsos_canal` y ausentes de la salida** (aperturas del 5 al 31 de octubre; 6 de ellos están en
  el reporte). El filtro de canal los dejaría pasar, así que la salida de Fabric se generó con una versión anterior de
  `desembolsos_canal` o con otro valor de `Canal`. **Hipótesis sin confirmar:** volver a correr el notebook con el export actual
  y comprobar si aparecen.
- **Codex:** se lanzó una validación en segundo plano (`task-mwybym1x-duvv3t`); su informe no se consultó. Todo lo anterior se midió directamente.

#### Movimientos Banca Más — validación contra el reporte de Leidy (2026-11-17 a 2026-11-20)

**Contexto.** Leidy Flores comparó la salida de Fabric contra su reporte de KNIME (corte 2026-10-30)
y reportó: 9 registros en tabla y no en reporte, 4 clientes con DAO distinto, 4 con usuario perfil
distinto, 24.064 con diferencia de saldo distinta y 24.651 con flag Aumento/Disminucion distinto.
Archivos en `Movimiento_Banca_Mas/`:

| Archivo | Qué es |
|---|---|
| `banca_mas_fabric.csv` | Entrada del notebook: `cartera_bca_mas` con los 3 cortes (2026-08-31, 09-30, 10-30), 443.291 filas. |
| `movimientos_saldos_por_ejecutivo.csv` | Salida del notebook en Fabric (72.114 filas). Es lo que compara Leidy. |
| `Revision_Movimiento_Ejecutivo_30Oct26.xlsx` | Revisión de Leidy. Hoja "Data Tabla" = salida de Fabric + columnas Validacion/Revision; hoja "Base reporte" = salida de KNIME (72.105 filas). |
| `cartera_bca_mas_26ago_sep(in).csv` | Recarga propuesta de los cortes 8/31 y 9/30 (294.209 filas). |

**Veredicto: el notebook y el `.knwf` están correctos; no hay nada que corregir en la lógica.**
Reproduje la lógica del notebook en pandas con `banca_mas_fabric.csv` y coincide al 100% con la hoja
"Data Tabla" (72.114 cuentas: saldo anterior, actual y flag). Las reglas del KNIME (filtros Banca Mas /
Target 14 / no PLANILLA, join full outer por `Cuenta`/`Cuenta_Anterior`, GroupBy First, diferencia =
actual − anterior, flag `>= 0` = Aumento, exclusión de 4 usuarios) son las mismas del notebook. El nodo
`#2266` del KNIME está huérfano (sin configuración ni conexiones).

**Causa raíz: los cortes 8/31 y 9/30 de `cartera_bca_mas` tienen el saldo dañado.**
Confirmado con SQL en Fabric (2026-11-18, `Spark SQL`):

| Corte | Filas | `Saldo_Total_Lps` nulo | Mínimo | Máximo |
|---|---|---|---|---|
| 2026-08-31 | 146.387 | 101.523 (69,4%) | -18 | 1.000 |
| 2026-09-30 | 147.822 | 102.172 (69,1%) | -18 | 1.000 |
| 2026-10-30 | 149.082 | 0 | -1.551,48 | 90.000.000 |

- `Saldo_Total` y `Saldo_Total_Lps` son `decimal(32,6)` (`DESCRIBE TABLE`), así que **no es el tipo de la
  columna** (una hipótesis inicial de tipo numérico chico quedó descartada). Los saldos de 1.000 o más
  llegaron nulos y los menores llegaron redondeados a entero: es un problema de cómo se cargaron esos dos
  cortes. Spark no tiene `INFORMATION_SCHEMA`; usar `DESCRIBE TABLE` con el nombre completo.
- El notebook toma el saldo nulo como 0. Con eso, 52.065 cuentas tienen anterior 0 en la tabla y > 0 en el
  reporte; explica 20.246 de los 24.651 flags distintos. El resto es por el redondeo a entero.
- Ejemplo (perfil 899646): cuenta 5286678 tiene 7.480,35 en el reporte y nulo en Fabric 9/30; el
  notebook calcula diferencia 0 → "Aumento", el reporte dice "Disminucion".
- Con el saldo anterior del reporte y el actual de Fabric, el flag da 1 diferencia en 72.105 cuentas.

**Los demás hallazgos de Leidy.**
- *9 registros en tabla y no en reporte*: cuentas `200013272149`, `200018950862`, `200025141268`,
  `200025167421`, `200025168991`, `200025171445`, `200025194097`, `200025212591`, `200025217704`.
  Siete se abrieron entre el 21 y el 29 de octubre. Fabric 10/30 las tiene y el insumo de Leidy no
  (probable fecha de extracción anterior; sin confirmar). **La recarga no los arregla.**
- *DAO y usuario perfil distintos*: comparando por `Cuenta` hay 0 diferencias en las 72.105 cuentas
  comunes. En el Excel aparecen 7 filas de 3 perfiles (2143400, 5064332, 5026956), todas cuentas con saldo
  actual 0; probablemente el cruce en el Excel fue por `Perfil` y no por `Cuenta`. **Sin confirmar con Leidy.**
- *Diferencia de saldo*: Leidy reporta 24.064; yo mido 52.065 con diferencia > 1 Lps. No sé qué criterio
  o tolerancia usó ella.
- *Nombre_Cliente*: 4 cuentas con nombre distinto entre tabla y reporte. No revisadas.
- *2 cuentas con atributo distinto*: `200003875608` y `200011096157` (perfil 1206964) tienen en Fabric
  10/30 `Codigo_Target` 1 y `Banca_Estructura` nulo, pero en el reporte son Target 14 con saldo actual
  (20.044 y 245.564,17). Origen distinto entre las dos fuentes; falta saber cuál es el correcto.
- *`Banca_Estructura` nulo*: el corte 10/30 tiene 39.902 filas con ese campo nulo y los otros cortes
  ninguna. El filtro `Banca_2 = "Banca Mas"` las deja fuera (igual que el KNIME). Pendiente preguntar a
  quien carga la tabla si es correcto.

**Validación de la recarga `cartera_bca_mas_26ago_sep(in).csv` (2026-11-20, versión de las 12:54).**
Una versión anterior del mismo archivo (12:50) NO servía: `Cuenta`, `Codigo_Agencia`,
`Codigo_Ejecutivo` e `Identidad` venían en notación científica (239.457 de 294.209 filas) por haberse
guardado desde Excel. La versión de las 12:54 sí sirve:
- Mismas 23 columnas que la tabla; 148.918 cuentas completas; 0 duplicados de `Cuenta`+`Fecha_Proceso`.
- Contra Fabric: 0 cuentas solo en uno de los dos; perfil, target, banca, tipo de cuenta, ejecutivo,
  usuario, agencia, fecha de apertura, moneda y producto coinciden al 100%. Saldos sin nulos.
- Codificación **Windows-1252** (no UTF-8); fechas `m/d/aaaa`. Leer con `encoding='cp1252'`.
- Simulando el notebook con este archivo como mes anterior y Fabric 10/30 como actual:

| Diferencia contra el reporte | Con Fabric hoy | Con el archivo nuevo |
|---|---|---|
| Saldo anterior distinto (> 0,01) | 66.912 | 47 |
| Diferencia de saldo distinta | 66.951 | 49 |
| Flag distinto | 24.651 | 272 |
| DAO / usuario distinto | 0 | 0 |
| Solo en tabla | 9 | 9 |

- Residuales: 47 saldos anteriores de cuentas > 1 millón en las que el **reporte de Leidy** está
  redondeado a 3 cifras (ej. 11.800.000 vs 11.750.000,00 del archivo); aquí el archivo parece el
  correcto. 267 de los 272 flags son cuentas con saldos de centavos (casi todas USD): el archivo trae
  2–3 decimales y el reporte 6 (3,23 vs 3,227244), y con diferencias de menos de un centavo el signo
  cambia. Fabric 10/30 llega a 6 decimales; el archivo tiene solo 21% de los saldos USD con más de
  2 decimales. Si se quiere eliminar este residual hay que pedir el archivo exportado con 6 decimales.

**Estado y qué falta (al 2026-11-20).**
1. La tabla `cartera_bca_mas` en Fabric **sigue dañada** (la consulta por corte lo confirma); la recarga
   aún no se ha escrito. No tengo conexión a Fabric: la escritura la corre el usuario.
2. Antes de escribir en `cartera_bca_mas` (tabla productiva) confirmar con Carlos Felipe Murcia.
   Reemplazar solo `Fecha_Proceso IN ('2026-08-31','2026-09-30')` con `replaceWhere`, convirtiendo
   `Fecha_Proceso` a fecha, los saldos a `decimal(32,6)` y leyendo el CSV como cp1252. Dejar intacto 10/30.
3. Después: correr de nuevo el notebook y repetir la comparación contra el reporte de Leidy.
4. Preguntas abiertas: ¿por qué se dañaron esos dos cortes en la carga original?; `Banca_Estructura`
   nulo en 10/30; las 2 cuentas con Target distinto; el criterio de Leidy para los 24.064; cómo cruzó
   DAO/usuario; la fecha de extracción de su insumo (9 registros).

**Resultado tras la recarga (2026-11-26).** Se cargó `cartera_bca_mas_26ago_sep.csv` en Fabric (copia
idéntica a la `(in)`, mismo tamaño) y se volvió a correr el notebook. Salida: `Movimiento_Banca_Mas/
movimiento_bca_mas_actualizado.csv` (72.114 filas, UTF-8, 21 columnas, sin nulos, sin cuentas duplicadas,
`Fecha_Proceso` 2026-10-30). Comparada contra la hoja "Base reporte" (KNIME de Leidy), cruzando por `Cuenta`:

| Control | Antes (Fabric dañado) | Después | Coincide con lo simulado el 11-20 |
|---|---|---|---|
| Saldo anterior distinto | 66.912 | 47 | sí |
| Saldo actual distinto | — | 2 | las 2 cuentas Target 1 (`200003875608`, `200011096157`) |
| Diferencia de saldo distinta | 66.951 | 49 | sí |
| Flag distinto | 24.651 | 272 | sí |
| Perfil, usuario, ejecutivo, target, moneda, tipo cuenta | 0 | 0 | sí |
| Solo en salida nueva | 9 | 9 | sí (las mismas 9 cuentas) |
| Nombre_Cliente distinto | 4 | 1 (`200025237713` LIAM MATTHEW / MATHEW) | — |
| Saldo anterior en 0 | 56.883 | 3.559 (igual que el reporte) | — |

Los 272 flags: 268 tienen |diferencia| < 0,01 (centavos USD, el archivo trae 2-3 decimales y el reporte 6),
4 son cuentas USD de más de 10 millones donde el reporte tiene el anterior redondeado a 3 cifras
(`200020934758`, `200023268573`, `200024541885`) o la cuenta con Target distinto (`200011096157`).
Conclusión: la recarga funcionó; lo que queda es insumo de Leidy, no del notebook.

**Consultas de verificación (Spark SQL, nombre completo de tabla).**
```sql
DESCRIBE TABLE lh_canales_productividadAgencia_gold.RE_NAP_THU_G.cartera_bca_mas

SELECT Fecha_Proceso, COUNT(*) AS filas,
       SUM(CASE WHEN Saldo_Total_Lps IS NULL THEN 1 ELSE 0 END) AS saldo_lps_nulos,
       ROUND(100.0 * SUM(CASE WHEN Saldo_Total_Lps IS NULL THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_nulos,
       MIN(Saldo_Total_Lps) AS minimo, MAX(Saldo_Total_Lps) AS maximo
FROM lh_canales_productividadAgencia_gold.RE_NAP_THU_G.cartera_bca_mas
GROUP BY Fecha_Proceso ORDER BY Fecha_Proceso
```
Tras la recarga, los tres cortes deben mostrar 0% de nulos y máximos de millones.

**Lecciones de método.** (a) Al exportar CSV desde Fabric y abrirlos/guardarlos en Excel, `Cuenta`,
`Codigo_Agencia` y `Codigo_Ejecutivo` se corrompen (notación científica) y los saldos pueden quedar
multiplicados por 1.000.000 por el formato regional; comprobar siempre que el archivo conserve las cuentas
completas antes de cruzar. (b) Contrastar siempre contra la tabla real de salida (`movimientos_saldos_por_ejecutivo`)
y no solo contra la entrada. (c) Excel de Leidy, hoja "Data Tabla": columna "Validacion" = valor
del reporte de KNIME; columna "Revision" = fórmula de comparación (en saldo: columna de la tabla menos
"Validacion"; en DAO, usuario y flag: "Igual"/"Diferente").

### Declinaciones D�bitos Autom�ticos � notebook inicial construido, pendiente de mapeo Fabric

Se construy� `Declinaciones_Debitos_Automaticos/nb_declinaciones_debitos_automaticos.ipynb`
desde el `.knwf` real el 2026-09-23. La validaci�n local contra `Declinacion_DAU.xlsx` reprodujo
646 filas contra la hoja `Node 2126`; todas quedaron con `Penalizar = "Dejar"`. La l�gica incluye
el bloque completo de `fechaProceso_p`/`ancla` con respaldo contra
`RE_NAP_THU_F.CARTERA_BANCA_SEGUROS`, y agrega `Fecha_Proceso = fechaProceso_p` antes de
persistir.

Pendientes abiertos:
- Confirmar las tablas reales de Fabric que reemplazan los tres CSV de KNIME (`Mes Anterior -
  DAU.csv`, `Declinaciones II.csv`, `RPS.csv`).
- Confirmar el nombre/schema definitivo de la tabla de salida.
- Confirmar si la columna `Peso` debe conservar el missing de KNIME como `"?"` o quedar como
  `NULL` en Delta.

## 5. Documentación cruzada (no específica de un flujo)

- `C:\Users\CAA4746\Documents\SETI\flujos\nuevo_gps_migracion.md`: bitácora semanal que cruza
  varios flujos en la misma semana (a diferencia de los `gps.md` de cada carpeta, que solo cubren
  la semana de construcción inicial de ESE flujo). Reglas de estilo explícitas y ya aplicadas:
  sin comillas/backticks/símbolos raros (debe leerse como si lo hubiera escrito una persona, no
  una IA), estructura Mañana/Tarde por día, y la línea recurrente "Daily, Checkpoint,
  Transferencia KN Reportes Productividad" en la mañana de cada día hábil (no fines de semana).
- Este archivo (`BLUEPRINT.md`) — mantenerlo actualizado cuando se resuelva alguno de los
  pendientes críticos listados en la sección 4, o cuando se agregue un flujo nuevo a la
  migración.

## 6. Qué hacer al retomar este trabajo

1. Leer este documento completo primero.
2. Identificar el flujo relevante y leer su `pendientestecnicos.md` completo (no solo los
   títulos) antes de tocar el notebook.
3. Si hay que confirmar una regla de negocio: ir al `.knwf` real (sección 2.8), no confiar
   ciegamente en `Instrucciones.md` si algo no cuadra con datos reales — ya pasó más de una vez
   que la documentación transcrita tenía un error que el `.knwf` original no tenía.
4. Si hay que diagnosticar "no llegan datos" o un resultado inesperado: pedir al usuario que
   corra un chequeo de conteos por nodo en Fabric (no se puede ejecutar Spark real desde acá) y
   comparar contra lo que la lógica esperaría; si se sospecha un problema de datos de origen (no
   de código), pedir muestras reales o la tabla completa vía SQL antes de concluir nada.
5. Nunca asumir un mapeo o una causa — o se valida con datos reales, o se convierte en una
   pregunta puntual para el usuario (sección 2.11).
