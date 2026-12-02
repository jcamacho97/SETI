/* ============================================================================
   TABLA   : [metadata].[load_scheduling]
   OBJETIVO: programar la carga del sistema fuente 27 (SHAREPOINT)
   ORDEN   : ejecutar al final (Source_System_Id debe existir en [metadata].[source_system])
   NOTA    : la programacion es POR SISTEMA FUENTE, no por tabla; una sola fila sirve
             para las tres tablas (2700, 2701, 2702).
   MODELO  : programacion de TENGO y de los sistemas 25 y 26: diaria, todos los dias,
             ventana 00:00:00 a 23:59:59.
   ============================================================================ */

-- SUPUESTO: el siguiente Schedule_Id libre (MAX+1). Si Schedule_Id es columna IDENTITY,
-- quitar [Schedule_Id] y @Schedule_Id del INSERT.
DECLARE @Schedule_Id       INT           = (SELECT ISNULL(MAX([Schedule_Id]), 0) + 1 FROM [metadata].[load_scheduling]);
DECLARE @Source_System_Id  INT           = 27;
DECLARE @Frequency_Type    NVARCHAR(50)  = N'Daily';
DECLARE @Allowed_Days      NVARCHAR(50)  = N'1,2,3,4,5,6,7';
DECLARE @Window_Start      TIME(6)       = '00:00:00';          -- SUPUESTO: igual que TENGO
DECLARE @Window_End        TIME(6)       = '23:59:59';

IF NOT EXISTS (SELECT 1 FROM [metadata].[load_scheduling] WHERE [Source_System_Id] = @Source_System_Id)
BEGIN
    INSERT INTO [metadata].[load_scheduling]
        ([Schedule_Id], [Source_System_Id], [Frequency_Type], [Allowed_Days], [Exclude_Holidays],
         [Window_Start], [Window_End], [Sequence_Order], [Window_Number], [Readiness_Query])
    VALUES
        (@Schedule_Id, @Source_System_Id, @Frequency_Type, @Allowed_Days, 1,
         @Window_Start, @Window_End, 1, 1, NULL);
END
ELSE
    PRINT 'Ya existe una programacion para Source_System_Id = 27; no se inserto nada.';

-- Verificacion
SELECT * FROM [metadata].[load_scheduling] WHERE [Source_System_Id] = @Source_System_Id;
