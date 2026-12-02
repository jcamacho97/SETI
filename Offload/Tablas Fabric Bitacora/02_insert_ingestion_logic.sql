/* ============================================================================
   TABLA   : [metadata].[ingestion_logic]
   OBJETIVO: registrar la tabla HN_T24_HO_DWH_F.USER como tabla a ingestar (carga Full)
   ORIGEN  : Archivo_Control.xlsx, hoja "Detalle Tablas Migradas"
             - Esquema Origen   = HN_T24_HO_DWH_F.USER  -> source_schema / source_table
             - Esquema Destino  = HN_T24_HO_DWH_F       -> target_schema
             - Nombre Tabla Dest. = USER
   ORDEN   : ejecutar despues de 01 y antes de 03
   ID      : logic_id = 2500 (= Audit_Id de [metadata].[audit_config]).
             Si se agrega otra tabla de este esquema: logic_id 2501, 2502...
   ============================================================================ */

DECLARE @logic_id          INT           = 2500;
DECLARE @source_system_id  INT           = 25;                                -- ver 01_insert_source_system.sql
DECLARE @source_schema     NVARCHAR(128) = N'HN_T24_HO_DWH_F';                -- parte antes del punto de "HN_T24_HO_DWH_F.USER"
DECLARE @source_table      NVARCHAR(128) = N'USER';                           -- parte despues del punto
DECLARE @target_lakehouse  NVARCHAR(128) = N'lh_canales_offload_bronze_dev';  -- SUPUESTO: el mismo de TENGO (2400/2401). Cambiar a ..._prd si corresponde
DECLARE @target_schema     NVARCHAR(128) = N'HN_T24_HO_DWH_F';                -- "Esquema Destino" del archivo de control
DECLARE @created_by        NVARCHAR(200) = N'juan.camacho@ficohsa.com';       -- igual que 2400/2401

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
    PRINT 'Ya existe logic_id = 2500 en [metadata].[ingestion_logic]; no se inserto nada.';

-- Verificacion
SELECT * FROM [metadata].[ingestion_logic] WHERE [logic_id] = @logic_id;

/* ----------------------------------------------------------------------------
   PLANTILLA para la siguiente tabla del esquema (copiar y cambiar los 3 valores):
     @logic_id = 2501, @source_table = N'<NOMBRE_TABLA>'
   y repetir 03 con Audit_Id = Logic_Id = 2501.
   ---------------------------------------------------------------------------- */
