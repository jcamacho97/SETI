/* ============================================================================
   TABLA   : [metadata].[ingestion_logic]
   OBJETIVO: corregir el error del pipeline "Incorrect syntax near '.'" al leer
             HN_T24_HO_DWH_F.USER. USER es palabra reservada de T-SQL y debe ir
             entre corchetes: [HN_T24_HO_DWH_F].[USER]
   FILA    : logic_id = 2500
   ESTRATEGIA: se guardan los corchetes en el dato, porque el pipeline arma la
             consulta como  FROM <source_schema>.<source_table>  sin ponerlos el.
   RIESGO  : si el pipeline usa source_table tambien para NOMBRAR la tabla destino
             en el Lakehouse, esta podria quedar creada como "[USER]". Si pasa,
             ejecutar el bloque 4 (reversa) y corregir el pipeline en su lugar.
   ============================================================================ */

DECLARE @logic_id INT = 2500;

-- 1) RESPALDO: valores actuales (guardar el resultado)
SELECT [logic_id], [source_schema], [source_table], [target_schema], [modified_at], [modified_by]
FROM   [metadata].[ingestion_logic]
WHERE  [logic_id] = @logic_id;

-- 2) UPDATE (recomendado): solo source_table.
--    Resultado de la consulta del pipeline:  FROM HN_T24_HO_DWH_F.[USER]   (sintaxis valida)
UPDATE [metadata].[ingestion_logic]
SET    [source_table] = N'[USER]',
       [modified_at]  = SYSDATETIME(),
       [modified_by]  = N'juan.camacho@ficohsa.com'
WHERE  [logic_id]     = @logic_id
  AND  [source_table] = N'USER';          -- solo actua si todavia no esta corregido

/* 2b) VARIANTE (opcional): corchetes tambien en el esquema, para que la consulta quede
       literalmente  FROM [HN_T24_HO_DWH_F].[USER].  Usar solo si se quiere ese texto exacto.
UPDATE [metadata].[ingestion_logic]
SET    [source_schema] = N'[HN_T24_HO_DWH_F]',
       [source_table]  = N'[USER]',
       [modified_at]   = SYSDATETIME(),
       [modified_by]   = N'juan.camacho@ficohsa.com'
WHERE  [logic_id]      = @logic_id;
*/

-- 3) Verificacion
SELECT [logic_id], [source_schema], [source_table], [target_schema], [modified_at], [modified_by]
FROM   [metadata].[ingestion_logic]
WHERE  [logic_id] = @logic_id;

/* 4) REVERSA: volver al valor original
UPDATE [metadata].[ingestion_logic]
SET    [source_schema] = N'HN_T24_HO_DWH_F',
       [source_table]  = N'USER',
       [modified_at]   = SYSDATETIME(),
       [modified_by]   = N'juan.camacho@ficohsa.com'
WHERE  [logic_id]      = @logic_id;
*/
