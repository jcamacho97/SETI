/* ============================================================================
   TABLA   : [metadata].[ingestion_logic]
   OBJETIVO: cargar SC_VENTAS (logic_id 2600) solo con los ultimos N dias,
             filtrando por la columna ANCLA (formato yyyyMMdd, ej. 20260920).
   COMO    : la tabla sigue como Full (caso full_sqlserver del pipeline). Se llenan
             filter_column y window_days; el Copy del pipeline debe leerlos
             (ver cambio en PL_SQL_DAT_BRZ al final de este archivo).
   OJO     : con Full el destino se REEMPLAZA en cada corrida. Quedara solo con la
             ventana pedida; no acumula historia mas vieja.
   ============================================================================ */

DECLARE @Logic_Id    INT          = 2600;
DECLARE @Columna     NVARCHAR(128) = N'ANCLA';
DECLARE @Window_Days INT          = 60;      -- dos meses aprox.; cambiar a gusto (30, 90, ...)

-- 1) RESPALDO
SELECT [logic_id], [source_schema], [source_table], [load_type],
       [filter_column], [filter_value], [window_days], [watermark_column]
FROM   [metadata].[ingestion_logic]
WHERE  [logic_id] = @Logic_Id;

-- 2) UPDATE
UPDATE [metadata].[ingestion_logic]
SET    [filter_column] = @Columna,
       [window_days]   = @Window_Days,
       [modified_at]   = SYSDATETIME(),
       [modified_by]   = N'juan.camacho@ficohsa.com'
WHERE  [logic_id] = @Logic_Id;

-- 3) Verificacion
SELECT [logic_id], [source_table], [load_type], [filter_column], [window_days]
FROM   [metadata].[ingestion_logic]
WHERE  [logic_id] = @Logic_Id;

/* 4) REVERSA: volver a carga completa sin filtro
UPDATE [metadata].[ingestion_logic]
SET [filter_column] = NULL, [window_days] = NULL
WHERE [logic_id] = 2600;
*/

/* ============================================================================
   CAMBIO EN EL PIPELINE (PL_SQL_DAT_BRZ) - hacerlo una sola vez
   Ruta: fe_iterar_tablas > sw_tipo_de_carga > caso full_sqlserver >
         actividad cd_full_load_sqlserver > Origen > Consulta (Use query = Query)
   Reemplazar la consulta actual:
       SELECT *
       FROM @{item().Source_Schema}.@{item().Source_Table}
   por esta expresion dinamica:

@concat(
  'SELECT * FROM ', item().Source_Schema, '.', item().Source_Table,
  if(
    and(not(empty(coalesce(item().Filter_Column, ''))), greater(int(coalesce(item().Window_Days, 0)), 0)),
    concat(' WHERE ', item().Filter_Column, ' >= ''',
           formatDateTime(addDays(addHours(utcnow(), -6), mul(-1, item().Window_Days)), 'yyyyMMdd'), ''''),
    ''
  )
)

   Si Filter_Column viene NULL/vacio, o Window_Days viene NULL o es 0, no se agrega
   WHERE y queda el SELECT * de siempre (no afecta a USER, ft_billpay ni
   FT_RETIROS_FICOHSA). Se necesitan AMBOS valores para que filtre.
   Resultado para SC_VENTAS (hoy 2026-10-26, 60 dias):
       SELECT * FROM HN_NAP_HO_MISBI_F.SC_VENTAS WHERE ANCLA >= '20260827'
   ============================================================================ */
