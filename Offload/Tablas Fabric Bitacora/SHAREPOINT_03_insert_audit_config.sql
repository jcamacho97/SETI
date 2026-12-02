/* ============================================================================
   TABLA   : [metadata].[audit_config]
   OBJETIVO: crear la configuracion de auditoria de las tres tablas de SharePoint
               Audit_Id = Logic_Id = 2700, 2701, 2702
   ORDEN   : ejecutar despues de 02 (Logic_Id debe existir en [metadata].[ingestion_logic])
   ============================================================================ */

DECLARE @Configuration_Version INT          = 1;
DECLARE @Approval_Status       NVARCHAR(50) = N'PENDING';           -- igual que los registros existentes
DECLARE @Priority              INT          = 1;

INSERT INTO [metadata].[audit_config]
    ([Audit_Id], [Logic_Id], [Configuration_Version], [Approval_Status], [Approved_By],
     [Is_Active], [Watermark_Value], [Is_Reprocess], [Priority], [Created_Date], [Modified_Date])
SELECT v.id, v.id, @Configuration_Version, @Approval_Status, NULL,
       1, NULL, 0, @Priority, SYSDATETIME(), SYSDATETIME()
FROM (VALUES (2700), (2701), (2702)) AS v(id)
WHERE NOT EXISTS (SELECT 1 FROM [metadata].[audit_config] a WHERE a.[Audit_Id] = v.id);

-- Verificacion: deben salir 3 filas
SELECT * FROM [metadata].[audit_config] WHERE [Audit_Id] IN (2700, 2701, 2702);
