/* ============================================================================
   TABLA   : [metadata].[audit_config]
   OBJETIVO: crear la configuracion de auditoria de la tabla HN_T24_HO_DWH_F.USER
   ORDEN   : ejecutar despues de 02 (Logic_Id debe existir en [metadata].[ingestion_logic])
   ID      : Audit_Id = Logic_Id = 2500 para la primera tabla del esquema.
             Si se agrega otra tabla: 2501, 2502... (mismo valor en Audit_Id y Logic_Id,
             como en 2303, 2400 y 2401 de los registros existentes).
   ============================================================================ */

DECLARE @Audit_Id              INT          = 2500;
DECLARE @Logic_Id              INT          = 2500;                 -- = logic_id de 02_insert_ingestion_logic.sql
DECLARE @Configuration_Version INT          = 1;
DECLARE @Approval_Status       NVARCHAR(50) = N'PENDING';           -- igual que los registros existentes
DECLARE @Priority              INT          = 1;

IF NOT EXISTS (SELECT 1 FROM [metadata].[audit_config] WHERE [Audit_Id] = @Audit_Id)
BEGIN
    INSERT INTO [metadata].[audit_config]
        ([Audit_Id], [Logic_Id], [Configuration_Version], [Approval_Status], [Approved_By],
         [Is_Active], [Watermark_Value], [Is_Reprocess], [Priority], [Created_Date], [Modified_Date])
    VALUES
        (@Audit_Id, @Logic_Id, @Configuration_Version, @Approval_Status, NULL,
         1, NULL, 0, @Priority, SYSDATETIME(), SYSDATETIME());
END
ELSE
    PRINT 'Ya existe Audit_Id = 2500 en [metadata].[audit_config]; no se inserto nada.';

-- Verificacion
SELECT * FROM [metadata].[audit_config] WHERE [Audit_Id] = @Audit_Id;
