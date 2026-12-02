/* ============================================================================
   TABLA   : [metadata].[ingestion_logic]
   OBJETIVO: registrar las tres tablas de SharePoint como tablas a ingestar (carga Full)
               2700 = CAT_PROCESSING_CODE
               2701 = CAT_CODIGO_RESPUESTA
               2702 = CAT_RED_EMISOR
   ORIGEN  : Archivo_Control.xlsx, hoja "Detalle Tablas Migradas"
             - Esquema Origen  = solo el nombre de la tabla (el archivo no trae esquema)
             - Esquema Destino = SHAREPOINT -> target_schema
   IDS     : logic_id = Audit_Id (tabla audit_config). Source_System_Id = 27 para las tres.
   ORDEN   : ejecutar despues de 01 y antes de 03
   NOMBRES : ninguno es palabra reservada de T-SQL; source_table va SIN corchetes
             (el pipeline usa este valor para nombrar la carpeta y la tabla destino).
   SUPUESTO: source_schema = N'' porque el archivo de control no indica esquema/sitio/lista
             de SharePoint. Confirmar con quien creo la conexion cnx_sharepoint_offload_dev
             y reemplazar @source_schema (columna posiblemente NOT NULL: por eso va vacio, no NULL).
   ============================================================================ */

DECLARE @source_system_id  INT           = 27;                                -- ver SHAREPOINT_01_insert_source_system.sql
DECLARE @source_schema     NVARCHAR(128) = N'';                               -- SUPUESTO: por confirmar (ver nota)
DECLARE @target_lakehouse  NVARCHAR(128) = N'lh_canales_offload_bronze_dev';
DECLARE @target_schema     NVARCHAR(128) = N'SHAREPOINT';
DECLARE @created_by        NVARCHAR(200) = N'juan.camacho@ficohsa.com';

INSERT INTO [metadata].[ingestion_logic]
    ([logic_id], [source_system_id], [source_schema], [source_table], [business_description],
     [target_lakehouse], [target_schema], [onelake_path], [load_type], [watermark_column],
     [partition_column], [window_days], [filter_column], [filter_value], [merge_key_columns],
     [country_query], [created_at], [created_by], [modified_at], [modified_by], [logic_file_id])
SELECT v.logic_id, @source_system_id, @source_schema, v.source_table, NULL,
       @target_lakehouse, @target_schema, N'', N'Full', NULL,
       NULL, NULL, NULL, NULL, NULL,
       NULL, SYSDATETIME(), @created_by, SYSDATETIME(), @created_by, NULL
FROM (VALUES (2700, N'CAT_PROCESSING_CODE'),
             (2701, N'CAT_CODIGO_RESPUESTA'),
             (2702, N'CAT_RED_EMISOR')) AS v(logic_id, source_table)
WHERE NOT EXISTS (SELECT 1 FROM [metadata].[ingestion_logic] i WHERE i.[logic_id] = v.logic_id);

-- Verificacion: deben salir 3 filas
SELECT * FROM [metadata].[ingestion_logic] WHERE [logic_id] IN (2700, 2701, 2702);
