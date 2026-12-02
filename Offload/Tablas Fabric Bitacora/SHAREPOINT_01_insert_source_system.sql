/* ============================================================================
   TABLA   : [metadata].[source_system]
   OBJETIVO: dar de alta el sistema fuente SHAREPOINT (id 27) para las tablas
             CAT_PROCESSING_CODE, CAT_CODIGO_RESPUESTA y CAT_RED_EMISOR
   ORIGEN  : Archivo_Control.xlsx, hoja "Detalle Tablas Migradas" (filas BD = sharepoint)
             - Nombre conexion = cnx_sharepoint_offload_dev
             - id conexion     = 4ce1d899-afc7-4ac4-b601-da7de04a0888
             - Esquema Destino = SHAREPOINT
   IDS     : Source_System_Id = 27 (las tres tablas comparten el mismo sistema)
   ORDEN   : ejecutar 01 -> 02 -> 03 -> 04 (cada tabla depende de la anterior)
   NOTA    : se puede ejecutar mas de una vez; si el id ya existe, no inserta.
   ADVERTENCIA: Engine_Name = 'sharepoint' NO tiene caso en el Switch del pipeline
             PL_SQL_DAT_BRZ (solo oracle, sqlserver, googlebigquery, mysql, postgresql,
             sybase). Con este motor el pipeline no cargara nada hasta agregar el caso.
   ============================================================================ */

DECLARE @Source_System_Id INT           = 27;
DECLARE @Source_System    NVARCHAR(100) = N'SHAREPOINT';
DECLARE @Country          NVARCHAR(10)  = N'HND';                                   -- igual que SARA, TENGO y SQL_POOL
DECLARE @Connection_Id    NVARCHAR(100) = N'4ce1d899-afc7-4ac4-b601-da7de04a0888';  -- cnx_sharepoint_offload_dev
DECLARE @Engine_Name      NVARCHAR(50)  = N'sharepoint';

IF NOT EXISTS (SELECT 1 FROM [metadata].[source_system] WHERE [Source_System_Id] = @Source_System_Id)
BEGIN
    INSERT INTO [metadata].[source_system]
        ([Source_System_Id], [Source_System], [Country], [Connection_Id], [Engine_Name])
    VALUES
        (@Source_System_Id, @Source_System, @Country, @Connection_Id, @Engine_Name);
END
ELSE
    PRINT 'Ya existe Source_System_Id = 27 en [metadata].[source_system]; no se inserto nada.';

-- Verificacion
SELECT * FROM [metadata].[source_system] WHERE [Source_System_Id] = @Source_System_Id;
