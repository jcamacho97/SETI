/* ============================================================================
   TABLA   : [metadata].[ingestion_logic]
   OBJETIVO: quitar los corchetes del NOMBRE DESTINO (carpeta y tabla en el Lakehouse).
   PROBLEMA: source_table = [USER] / [SC_VENTAS] hace que el pipeline cree las carpetas
             Files/tmp/sql_pool/[user] y [sc_ventas]. En Spark los corchetes de una ruta
             son un comodin, el notebook no encuentra los archivos y devuelve NO_DATA.
   SOLUCION: - SC_VENTAS no es palabra reservada: source_table sin corchetes.
             - USER si lo es: el corchete se queda SOLO en el origen; el nombre destino
               lo da onelake_path (el pipeline usa onelake_path cuando no esta vacio).
   NOTA    : target_schema queda en SQL_POOL (como esta hoy). Ese esquema debe existir
             en el Lakehouse (o crearlo el notebook); hoy Tables solo tiene dbo, sar, tengo.
   ============================================================================ */

-- 1) RESPALDO
SELECT [logic_id], [source_schema], [source_table], [onelake_path], [target_schema], [load_type]
FROM   [metadata].[ingestion_logic]
WHERE  [logic_id] IN (2500, 2600);

-- 2) UPDATE (solo actua si todavia tiene los valores con corchetes)
UPDATE [metadata].[ingestion_logic]
SET    [source_table] = N'SC_VENTAS',
       [onelake_path] = N'sc_ventas',
       [modified_at]  = SYSDATETIME(),
       [modified_by]  = N'juan.camacho@ficohsa.com'
WHERE  [logic_id] = 2600 AND [source_table] = N'[SC_VENTAS]';

UPDATE [metadata].[ingestion_logic]
SET    [source_table] = N'[USER]',
       [onelake_path] = N'user',
       [modified_at]  = SYSDATETIME(),
       [modified_by]  = N'juan.camacho@ficohsa.com'
WHERE  [logic_id] = 2500 AND [source_table] = N'[USER]';

-- 3) Verificacion
SELECT [logic_id], [source_schema], [source_table], [onelake_path], [target_schema]
FROM   [metadata].[ingestion_logic]
WHERE  [logic_id] IN (2500, 2600);

/* 4) REVERSA
UPDATE [metadata].[ingestion_logic] SET [source_table] = N'[SC_VENTAS]', [onelake_path] = N'' WHERE [logic_id] = 2600;
UPDATE [metadata].[ingestion_logic] SET [onelake_path] = N'' WHERE [logic_id] = 2500;
*/

/* DESPUES DE EJECUTAR (a mano en el Lakehouse lh_canales_offload_bronze_dev):
   borrar las carpetas Files/tmp/sql_pool/[user] y Files/tmp/sql_pool/[sc_ventas]
   (la actividad Delete del pipeline las trataria con los corchetes y puede fallar). */
