# Colocación — Pipeline BASE_AL_CIERRE y sus históricos

Documentación de continuidad: si cambia el agente que trabaja este flujo, este archivo
resume las fuentes, la configuración de los Copy activities y el diagnóstico del problema
de duplicados en los históricos.

## 1. Fuentes

| Archivo | Qué es |
|---|---|
| `fuentes/base_al_cierre_origen.sql` | Query T-SQL **original** que dio el equipo de datos (usa tabla temporal `#APORTES` y `INSERT INTO MIS_PENSIONES.MIS_PENSIONES.BASE_AL_CIERRE`). Es la fuente de la lógica de negocio, no corre tal cual en Fabric — sirve como referencia para armar la query de Fabric. |
| `fuentes/base_al_cierre.sql` | Traducción a CTEs (`PARAMETROS`, `APORTES`, `APORTES_TOTAL`) equivalente a la anterior, sin `INTO`/`DROP TABLE`. **Esta es la query real que va en el Source del Copy activity de BASE_AL_CIERRE en Fabric.** |
| `fuentes/segundos_aportes.sql` | **Vacío todavía** — falta escribir la query equivalente para el copy de SEGUNDOS_APORTES. |
| `fuentes/comisiones.sql` | **Vacío todavía** — falta escribir la query equivalente para el copy de COMISIONES. |
| `fuentes/BASE 1(in) (1).csv` | Muestra de la salida esperada de BASE_AL_CIERRE (`TIPO_APORTE = 'PRIMER_APORTE'`). Mismas columnas que el SELECT final de `base_al_cierre.sql`/`base_al_cierre_origen.sql`. |
| `fuentes/SEGUNDO APORTES CIERRE 1(in) (1).csv` | Misma estructura de columnas que BASE_AL_CIERRE, pero `TIPO_APORTE = 'SEGUNDO_APORTE'`. Llave natural: `CUENTA`. |
| `fuentes/COMI 1(in) (1).csv` | Estructura **distinta**: `COD_CUENTA;COMI_S;COMI_A;COMISION_T_M;COMISION_T_HNL`. Llave natural: `COD_CUENTA` (por eso el key column del copy de comisiones usa `COD_CUENTA` y no `CUENTA` — no es una inconsistencia, es un source distinto). |

`base_al_cierre.sql` calcula el período de proceso una sola vez por corrida, en el CTE `PARAMETROS`:

```sql
ParamFecha  = MAX(VUNFECIERRE) de TENE_VALORES_UNIDAD   -- último cierre cargado en el origen
ParamFechaI = primer día del mes de ParamFecha
ParamFechaF = ParamFecha
```

Todo el SELECT final usa `P.ParamFechaI`/`P.ParamFechaF` como `FECHA_INICIO_PROCESO`/`FECHA_FIN_PROCESO`, así que dentro de una misma ejecución esas dos columnas son consistentes para todas las filas.

## 2. Arquitectura actual del pipeline (según capturas)

Para cada dominio (BASE_AL_CIERRE, SEGUNDOS_APORTES, COMISIONES) hay **dos Copy activities
independientes que leen de la misma query fuente**:

1. **Copy → tabla "actual"** (`BASE_AL_CIERRE`, `SEGUNDO_APORTES`/`SEGUNDOS_APORTES`, `COMISIONES`)
   Table action: **Overwrite**.
2. **Copy → tabla "histórico"** (`BASE_AL_CIERRE_HISTORICO`, `SEGUNDOS_APORTES_HISTORICO`, `COMISIONES_HISTORICO`)
   Table action: **Upsert**, mismo Source query que el copy #1.

Destino: Lakehouse `lh_canales_productividadAgencia_silver` (conexión "juan.camacho"), schema `ARCHIVOS_KNIME`.

Key columns configuradas por tabla histórico:

| Tabla destino | Key columns |
|---|---|
| `BASE_AL_CIERRE_HISTORICO` | `CUENTA`, `FECHA_INICIO_PROCESO`, `FECHA_FIN_PROCESO` |
| `SEGUNDOS_APORTES_HISTORICO` | `CUENTA`, `FECHA_INICIO_PROCESO`, `FECHA_FIN_PROCESO` (última corrida en captura: **Failed**) |
| `COMISIONES_HISTORICO` | `COD_CUENTA`, `FECHA_INICIO_PROCESO`, `FECHA_FIN_PROCESO` |

## 3. Diagnóstico — por qué se duplica

El Upsert de un Copy activity contra una tabla Lakehouse se traduce en un `MERGE` de Delta
usando las key columns. Un `MERGE` de Delta:

- Si el batch de origen trae **dos o más filas con la misma llave** y ninguna de esas llaves
  existe todavía en destino → las inserta todas (el `MERGE` no compara filas del origen entre
  sí, solo origen vs. destino). Esto explica que la primera carga "duplique" en vez de fallar.
- Si el batch de origen trae dos o más filas con la misma llave y **esa llave ya existe** en
  destino → Delta lanza `DeltaUnsupportedOperationException: multiple source rows matched...`,
  es decir, **falla**. Esto coincide con el estado "Failed" que se ve en la captura de
  SEGUNDOS_APORTES_HISTORICO.

O sea: los dos síntomas (duplicación en un caso, falla en otro) tienen la **misma causa raíz**:
`base_al_cierre.sql` (y previsiblemente las queries que faltan de segundos_aportes/comisiones)
no garantiza una sola fila por `(CUENTA, FECHA_INICIO_PROCESO, FECHA_FIN_PROCESO)`. El `SELECT
DISTINCT` no alcanza a deduplicar si hay columnas que varían entre las filas "duplicadas" de
una misma cuenta.

Candidatos a producir ese fan-out en `base_al_cierre.sql` (revisar en ese orden):

1. `T7` (`TASA_CAMBIO_COMPRA`, LEFT JOIN por `DATE_TIME = ParamFecha AND MONEDA='USD'`) — si la
   tabla de tasas tiene más de una fila por fecha (ej. varias tomas del día), cada cuenta en
   USD se multiplica por esa cantidad de filas.
2. `T5` (`AGENCIAS`, LEFT JOIN por `CODIGO_AGENCIA`) — si el maestro de agencias tiene códigos
   repetidos (p. ej. una agencia con más de una fila histórica), también fan-out.
3. `T10` (`ASESORES`, LEFT JOIN por `COD_OFICIAL`) — mismo riesgo si `COD_OFICIAL` no es único
   en esa tabla.

`T6` (`APORTES_TOTAL`) no es sospechoso: ya viene agrupado por `COD_CUENTA` antes del join.

## 4. Recomendación

**No es "usar el copy desde BASE_AL_CIERRE" *en vez de* la query actual, ni al revés — son dos
arreglos distintos y hace falta el primero sí o sí:**

1. **Arreglar la query para que sea única por llave.** Cambiar el `SELECT DISTINCT` por algo
   determinístico, por ejemplo:
   ```sql
   QUALIFY ROW_NUMBER() OVER (
       PARTITION BY T1.CUEID
       ORDER BY <criterio de desempate, ej. T7.DATE_TIME DESC>
   ) = 1
   ```
   (o el equivalente sin `QUALIFY` si el motor no lo soporta: subquery + `WHERE rn = 1`).
   Esto es necesario **sin importar** de dónde lea el copy del histórico, porque también evita
   que la tabla "actual" (Overwrite) tenga cuentas duplicadas silenciosamente.

2. **Una vez la query es única por llave, sí conviene encadenar el histórico desde la tabla
   "actual" (`BASE_AL_CIERRE`) en vez de repetir la query pesada contra el origen:**
   - Evita pegarle dos veces a las tablas transaccionales del origen (T24/pensiones) por
     corrida.
   - Garantiza que el histórico sea *exactamente* lo que se cargó en la tabla actual — si las
     dos queries corren en momentos distintos, `MAX(VUNFECIERRE)` o los joins con
     `TASA_CAMBIO_COMPRA`/movimientos podrían capturar un estado ligeramente distinto y el
     histórico dejaría de cuadrar con lo "oficial" del día.
   - Es más simple: el segundo copy queda como `SELECT * FROM ARCHIVOS_KNIME.BASE_AL_CIERRE`
     (ya materializada) con Upsert, sin repetir los CTEs.

   Aplicar el mismo patrón a SEGUNDOS_APORTES y COMISIONES cuando se completen sus queries.

## 5. Pendiente

Ver [pendientestecnicos.md](pendientestecnicos.md).
