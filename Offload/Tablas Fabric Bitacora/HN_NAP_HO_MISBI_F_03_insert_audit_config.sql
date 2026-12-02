/* ============================================================================
   TABLA   : [metadata].[audit_config]
   OBJETIVO: crear la configuracion de auditoria de la tabla HN_NAP_HO_MISBI_F.SC_VENTAS
   ORDEN   : ejecutar despues de 02 (Logic_Id debe existir en [metadata].[ingestion_logic])
   IDS     : Audit_Id = Logic_Id = 2600 para la primera tabla del esquema.
             Si se agrega otra tabla: 2601, 2602... (mismo valor en Audit_Id y Logic_Id).
   ============================================================================ */

DECLARE @Audit_Id              INT          = 2600;
DECLARE @Logic_Id              INT          = 2600;                 -- = logic_id de HN_NAP_HO_MISBI_F_02_insert_ingestion_logic.sql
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
    PRINT 'Ya existe Audit_Id = 2600 en [metadata].[audit_config]; no se inserto nada.';

-- Verificacion
SELECT * FROM [metadata].[audit_config] WHERE [Audit_Id] = @Audit_Id;
