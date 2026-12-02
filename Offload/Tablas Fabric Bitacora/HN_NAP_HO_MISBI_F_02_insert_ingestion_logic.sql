/* ============================================================================
   TABLA   : [metadata].[ingestion_logic]
   OBJETIVO: registrar HN_NAP_HO_MISBI_F.SC_VENTAS como tabla a ingestar (carga Full)
   ORIGEN  : Archivo_Control.xlsx, hoja "Detalle Tablas Migradas"
             - BD origen        = sqlpooldwhandr02
             - Esquema Origen   = HN_NAP_HO_MISBI_F.SC_VENTAS -> source_schema / source_table
             - Esquema Destino  = HN_NAP_HO_MISBI_F            -> target_schema
   IDS     : logic_id = 2600 (= Audit_Id de [metadata].[audit_config]).
             Si se agrega otra tabla de este esquema: 2601, 2602...
   ORDEN   : ejecutar despues de 01 y antes de 03
   NOMBRE  : SC_VENTAS no es palabra reservada de T-SQL, asi que NO necesita corchetes
             (a diferencia de USER). Dejar source_table SIN corchetes: el pipeline usa este
             mismo valor para nombrar la carpeta y la tabla destino.
   ============================================================================ */

DECLARE @logic_id          INT           = 2600;
DECLARE @source_system_id  INT           = 26;                                -- ver HN_NAP_HO_MISBI_F_01_insert_source_system.sql
DECLARE @source_schema     NVARCHAR(128) = N'HN_NAP_HO_MISBI_F';
DECLARE @source_table      NVARCHAR(128) = N'SC_VENTAS';
DECLARE @target_lakehouse  NVARCHAR(128) = N'lh_canales_offload_bronze_dev';  -- el mismo que ya uso el pipeline con la tabla USER (2500)
DECLARE @target_schema     NVARCHAR(128) = N'HN_NAP_HO_MISBI_F';
DECLARE @created_by        NVARCHAR(200) = N'juan.camacho@ficohsa.com';

IF NOT EXISTS (SELECT 1 FROM [metadata].[ingestion_logic] WHERE [logic_id] = @logic_id)
BEGIN
    INSERT INTO [metadata].[ingestion_logic]
        ([logic_id], [source_system_id], [source_schema], [source_table], [business_description],
         [target_lakehouse], [target_schema], [onelake_path], [load_type], [watermark_column],
         [partition_column], [window_days], [filter_column], [filter_value], [merge_key_columns],
         [country_query], [created_at], [created_by], [modified_at], [modified_by], [logic_file_id])
    VALUES
        (@logic_id, @source_system_id, @source_schema, @source_table, NULL,
         @target_lakehouse, @target_schema, N'', N'Full', NULL,
         NULL, NULL, NULL, NULL, NULL,
         NULL, SYSDATETIME(), @created_by, SYSDATETIME(), @created_by, NULL);
END
ELSE
    PRINT 'Ya existe logic_id = 2600 en [metadata].[ingestion_logic]; no se inserto nada.';

-- Verificacion
SELECT * FROM [metadata].[ingestion_logic] WHERE [logic_id] = @logic_id;

/* ----------------------------------------------------------------------------
   PLANTILLA para la siguiente tabla del esquema (copiar y cambiar):
     @logic_id = 2601, @source_table = N'<NOMBRE_TABLA>'
   y repetir 03 con Audit_Id = Logic_Id = 2601.
   ---------------------------------------------------------------------------- */
