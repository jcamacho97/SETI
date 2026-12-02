/* ============================================================================
   TABLA   : [metadata].[load_scheduling]
   OBJETIVO: programar la carga del sistema fuente 25 (esquema HN_T24_HO_DWH_F)
   ORDEN   : ejecutar al final (Source_System_Id debe existir en [metadata].[source_system])
   NOTA    : la programacion es POR SISTEMA FUENTE, no por tabla; una sola fila sirve
             para todas las tablas del esquema (2500, 2501, ...).
   MODELO  : se copia la programacion de TENGO (Schedule_Id 30): diaria, todos los dias,
             ventana 00:00:00 a 23:59:59.
   ============================================================================ */

DECLARE @Schedule_Id       INT           = 31;                  -- SUPUESTO: siguiente a 29 y 30 (los existentes). Verificar con: SELECT MAX(Schedule_Id) FROM [metadata].[load_scheduling]
DECLARE @Source_System_Id  INT           = 25;
DECLARE @Frequency_Type    NVARCHAR(50)  = N'Daily';
DECLARE @Allowed_Days      NVARCHAR(50)  = N'1,2,3,4,5,6,7';
DECLARE @Window_Start      TIME(6)       = '00:00:00';          -- SUPUESTO: igual que TENGO. SARA usa 02:00 a 03:00
DECLARE @Window_End        TIME(6)       = '23:59:59';

IF NOT EXISTS (SELECT 1 FROM [metadata].[load_scheduling] WHERE [Source_System_Id] = @Source_System_Id)
BEGIN
    -- Si Schedule_Id es columna IDENTITY, quitar [Schedule_Id] y @Schedule_Id de la lista de columnas y valores.
    INSERT INTO [metadata].[load_scheduling]
        ([Schedule_Id], [Source_System_Id], [Frequency_Type], [Allowed_Days], [Exclude_Holidays],
         [Window_Start], [Window_End], [Sequence_Order], [Window_Number], [Readiness_Query])
    VALUES
        (@Schedule_Id, @Source_System_Id, @Frequency_Type, @Allowed_Days, 1,
         @Window_Start, @Window_End, 1, 1, NULL);
END
ELSE
    PRINT 'Ya existe una programacion para Source_System_Id = 25; no se inserto nada.';

-- Verificacion
SELECT * FROM [metadata].[load_scheduling] WHERE [Source_System_Id] = @Source_System_Id;
