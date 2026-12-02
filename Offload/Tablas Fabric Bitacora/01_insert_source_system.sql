/* ============================================================================
   TABLA   : [metadata].[source_system]
   OBJETIVO: dar de alta el sistema fuente del esquema HN_T24_HO_DWH_F
   ORIGEN  : Archivo_Control.xlsx, hoja "Detalle Tablas Migradas" (fila HN_T24_HO_DWH_F.USER)
   ORDEN   : ejecutar 01 -> 02 -> 03 -> 04 (cada tabla depende de la anterior)
   NOTA    : el script se puede ejecutar mas de una vez; si el id ya existe, no inserta.
   ============================================================================ */

DECLARE @Source_System_Id INT           = 25;                                       -- id del esquema HN_T24_HO_DWH_F
DECLARE @Source_System    NVARCHAR(100) = N'SQL_POOL';                              -- nombre comun a los esquemas 25 y 26 (cambio del 2026-10-26; antes HN_T24_HO_DWH_F). Si ya inserto con el nombre anterior, usar 06_update_source_system_name_SQL_POOL.sql
DECLARE @Country          NVARCHAR(10)  = N'HND';                                   -- igual que SARA y TENGO
DECLARE @Connection_Id    NVARCHAR(100) = N'733b7877-1a61-44ed-a3a6-5730cc158279';  -- id de conexion de cnx_sqlpool_prd_dwh_sqladminuser
DECLARE @Engine_Name      NVARCHAR(50)  = N'sqlserver';                             -- igual que TENGO

IF NOT EXISTS (SELECT 1 FROM [metadata].[source_system] WHERE [Source_System_Id] = @Source_System_Id)
BEGIN
    INSERT INTO [metadata].[source_system]
        ([Source_System_Id], [Source_System], [Country], [Connection_Id], [Engine_Name])
    VALUES
        (@Source_System_Id, @Source_System, @Country, @Connection_Id, @Engine_Name);
END
ELSE
    PRINT 'Ya existe Source_System_Id = 25 en [metadata].[source_system]; no se inserto nada.';

-- Verificacion
SELECT * FROM [metadata].[source_system] WHERE [Source_System_Id] = @Source_System_Id;
