/* ============================================================================
   TABLA   : [metadata].[source_system]
   OBJETIVO: renombrar los sistemas fuente 25 (HN_T24_HO_DWH_F) y 26 (HN_NAP_HO_MISBI_F)
             a un nombre comun: SQL_POOL
   EFECTO  : ambos sistemas fuente quedan con el mismo nombre (ids distintos: 25 y 26).
             Los esquemas destino NO cambian (siguen en [metadata].[ingestion_logic].target_schema).

   ANTES DE EJECUTAR - REVISAR:
   1) PIPELINE: el Lookup llama a [metadata].[sp_master_query_ingestion_logic] con el parametro
      Source_System = 'HN_T24_HO_DWH_F'. Despues de este UPDATE hay que pasar 'SQL_POOL'; con el
      valor viejo el Lookup no devolvera filas.
   2) UNA SOLA EJECUCION CARGA LAS DOS: con Source_System = 'SQL_POOL' el procedimiento
      probablemente devolvera las tablas de los sistemas 25 y 26 (USER y SC_VENTAS) juntas.
   3) UNICIDAD: si [metadata].[source_system] tiene restriccion o indice UNICO sobre
      Source_System, el segundo UPDATE fallara. En ese caso usar nombres distintos
      (por ejemplo SQL_POOL_T24 y SQL_POOL_MISBI) o ajustar el procedimiento.
   ============================================================================ */

-- 1) RESPALDO: valores actuales (guardar el resultado)
SELECT [Source_System_Id], [Source_System], [Country], [Connection_Id], [Engine_Name]
FROM   [metadata].[source_system]
WHERE  [Source_System_Id] IN (25, 26);

-- 2) UPDATE (solo actua sobre los nombres anteriores, asi que se puede repetir sin efecto)
UPDATE [metadata].[source_system]
SET    [Source_System]    = N'SQL_POOL'
WHERE  [Source_System_Id] IN (25, 26)
  AND  [Source_System]    IN (N'HN_T24_HO_DWH_F', N'HN_NAP_HO_MISBI_F');

-- 3) Verificacion: deben salir 2 filas con Source_System = SQL_POOL
SELECT [Source_System_Id], [Source_System], [Country], [Connection_Id], [Engine_Name]
FROM   [metadata].[source_system]
WHERE  [Source_System_Id] IN (25, 26);

/* 4) REVERSA: volver a los nombres anteriores
UPDATE [metadata].[source_system] SET [Source_System] = N'HN_T24_HO_DWH_F'   WHERE [Source_System_Id] = 25;
UPDATE [metadata].[source_system] SET [Source_System] = N'HN_NAP_HO_MISBI_F' WHERE [Source_System_Id] = 26;
*/
