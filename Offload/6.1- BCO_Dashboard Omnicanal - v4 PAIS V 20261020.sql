------------------------------------------------------------------------------------------------------------------------------------
--1.a CANTIDAD DE USUARIOS MIGRADOS  / NO EJEC
------------------------------------------------------------------------------------------------------------------------------------
USE HN_Ficohsa_ICBanking_WP4
DECLARE 
@StartDate DATE,
@EndDate DATE


--Periodo
SET @StartDate = '2021-01-01'
SET @EndDate=  '2021-09-01'

SELECT
Subsidiaries.SubsidiaryName AS PAIS,
CAST(Users.CreatedDate AS DATE) FECHA,  
COUNT(*) CANT_MIGRACION

FROM Users
INNER JOIN Sites ON (Users.SiteId=Sites.SiteId)
INNER JOIN Subsidiaries ON (Sites.MainSubsidiaryId=Subsidiaries.SubsidiaryId)

WHERE Users.MigrationState = 1 --Migrados
AND CAST(Users.CreatedDate AS DATE) BETWEEN @StartDate AND @EndDate

GROUP BY 
CAST(Users.CreatedDate AS DATE),
Subsidiaries.SubsidiaryName

ORDER BY 1;


------------------------------------------------------------------------------------------------------------------------------------
--1.b CANTIDAD DE USUARIOS NUEVOS
------------------------------------------------------------------------------------------------------------------------------------
USE HN_Ficohsa_ICBanking_WP4

DECLARE 
@StartDate DATETIME,
@EndDate DATETIME


--Periodo
SET @StartDate = '2026-05-01 00:00'
SET @EndDate  = '2026-05-31 23:59'


SELECT 
Subsidiaries.SubsidiaryName AS PAIS,
SiteTypes.Description AS TIPO_CLIENTE,
CAST(Users.CreatedDate AS DATE) FECHA,  
COUNT(*) CANT_MIGRACION

INTO #NUEVOS
FROM Users 
INNER JOIN Sites ON (Users.SiteId=Sites.SiteId)
INNER JOIN Subsidiaries ON (Sites.MainSubsidiaryId=Subsidiaries.SubsidiaryId)
LEFT JOIN SiteTypes ON Sites.SiteTypeId = SiteTypes.SiteTypeId

WHERE Users.MigrationState = 0 --Nuevos
AND Users.CreatedDate BETWEEN @StartDate AND @EndDate 

GROUP BY 
Subsidiaries.SubsidiaryName,
CAST(Users.CreatedDate AS DATE),
SiteTypes.Description

ORDER BY 1; 

-----------------------------------
SELECT 
#NUEVOS.PAIS,
TIPO_CLIENTE,

SUM(CANT_MIGRACION) AS USUARIOS_NUEVOS,
CAST(GETDATE() AS DATE)AS FECHA
FROM #NUEVOS
GROUP BY TIPO_CLIENTE,#NUEVOS.PAIS   --,FECHA

------------------------------------------------------------------------------------------------------------------------------------
--2.a TOTAL USUARIOS CON LOGIN (Total Login)
------------------------------------------------------------------------------------------------------------------------------------
SELECT
Subsidiaries.SubsidiaryName AS PAIS,
SiteTypes.Description AS TIPO_CLIENTE,

COUNT(DISTINCT userid) Cant_Usuarios_Login,
CAST(GETDATE() AS DATE)AS FECHA

FROM Users 
INNER JOIN Sites ON (Users.SiteId=Sites.SiteId)
INNER JOIN Subsidiaries ON (Sites.MainSubsidiaryId=Subsidiaries.SubsidiaryId)
LEFT JOIN SiteTypes ON Sites.SiteTypeId = SiteTypes.SiteTypeId

WHERE LastLoginDate IS NOT NULL
AND UserStatusId = 1
GROUP BY SiteTypes.Description,Subsidiaries.SubsidiaryName

------------------------------------------------------------------------------------------------------------------------------------
--2.b DE LOS REGISTRADOS, CUANTOS HICIERON LOGIN? (NUEVOS CON LOGIN)
------------------------------------------------------------------------------------------------------------------------------------

USE HN_Ficohsa_ICBanking_WP4 

DECLARE 
@StartDate DATETIME,
@EndDate DATETIME


--Periodo
SET @StartDate = '2026-05-01 00:00'
SET @EndDate  = '2026-05-31 23:59'

SELECT
Subsidiaries.SubsidiaryName AS PAIS,
SiteTypes.Description AS TIPO_CLIENTE,

COUNT(DISTINCT Users.UserID) cant_usuarios_migrados_primer_login,
CAST(GETDATE() AS DATE)AS FECHA

FROM Users 
INNER JOIN Sites ON (Users.SiteId=Sites.SiteId)
INNER JOIN Subsidiaries ON (Sites.MainSubsidiaryId=Subsidiaries.SubsidiaryId)
LEFT JOIN SiteTypes ON Sites.SiteTypeId = SiteTypes.SiteTypeId

WHERE LastLoginDate IS NOT NULL
AND CreatedDate BETWEEN @StartDate AND @EndDate

GROUP BY SiteTypes.Description,Subsidiaries.SubsidiaryName

------------------------------------------------------------------------------------------------------------------------------------
--2.c DE LOS MIGRADOS/CREADOS, CUANTOS HICIERON LOGIN y POR QUE CANAL?
------------------------------------------------------------------------------------------------------------------------------------

USE HN_Ficohsa_ICBanking_WP4 

DECLARE 
@StartDate DATETIME,
@EndDate DATETIME

--Periodo
SET @StartDate = '2026-05-01 00:00'
SET @EndDate  = '2026-05-31 23:59'

SELECT
Subsidiaries.SubsidiaryName AS PAIS,
SiteTypes.Description AS TIPO_CLIENTE,

COUNT(DISTINCT Users.UserID) AS  cant_usuarios_migrados_primer_login,
AuditLog.ChannelId,
CAST(GETDATE() AS DATE)AS FECHA

FROM Users 
LEFT JOIN [HN_Ficohsa_ICBanking_WP4_Logging].[dbo].[AuditLog] as AuditLog ON Users.UserID=AuditLog.UserID
INNER JOIN Sites ON (Users.SiteId=Sites.SiteId)
INNER JOIN Subsidiaries ON (Sites.MainSubsidiaryId=Subsidiaries.SubsidiaryId)
LEFT JOIN SiteTypes ON Sites.SiteTypeId = SiteTypes.SiteTypeId

WHERE Users.LastLoginDate IS NOT NULL
AND Users.CreatedDate BETWEEN @StartDate AND @EndDate 

GROUP BY
SiteTypes.Description,
Subsidiaries.SubsidiaryName,
AuditLog.ChannelId




------------------------------------------------------------------------------------------------------------------------------------
--3. DE LOS NUEVOS, CUANTOS NO HICIERON LOGIN?
------------------------------------------------------------------------------------------------------------------------------------

USE HN_Ficohsa_ICBanking_WP4 

DECLARE 
@StartDate DATETIME,
@EndDate DATETIME

--Periodo
SET @StartDate = '2026-05-01 00:00'
SET @EndDate  = '2026-05-31 23:59'

SELECT

Subsidiaries.SubsidiaryName AS PAIS,
SiteTypes.Description AS TIPO_CLIENTE,
COUNT(*) cant_usuarios_migrados_falta_login,
CAST(GETDATE() AS DATE)AS FECHA

FROM Users
INNER JOIN Sites ON (Users.SiteId=Sites.SiteId)
INNER JOIN Subsidiaries ON (Sites.MainSubsidiaryId=Subsidiaries.SubsidiaryId)
LEFT JOIN SiteTypes ON Sites.SiteTypeId = SiteTypes.SiteTypeId

WHERE LastLoginDate IS NULL
AND CreatedDate BETWEEN @StartDate AND  @EndDate

GROUP BY SiteTypes.Description,Subsidiaries.SubsidiaryName


USE HN_Ficohsa_ICBanking_wp4

DECLARE 
@StartDate DATETIME,
@EndDate DATETIME

--Periodo
SET @StartDate = '2026-05-01 00:00'
SET @EndDate  = '2026-05-31 23:59'

--Cantidad de usuarios con TouchID activado
SELECT
Subsidiaries.SubsidiaryName AS PAIS,
SiteTypes.Description AS TIPO_CLIENTE,

COUNT(*) Count_TouchID_Active,
CAST(GETDATE() AS DATE)AS FECHA


FROM TermsAndConditions
INNER JOIN (SELECT UserId, MAX([Date]) Last_Update FROM TermsAndConditions GROUP BY UserId) AUX
ON TermsAndConditions.UserId = aux.UserId and TermsAndConditions.[Date] = aux.Last_Update and TermsAndConditions.Activated = 1 -- TOUCHID
INNER JOIN Users ON TermsAndConditions.UserId = Users.UserId
INNER JOIN Sites ON Users.SiteId=Sites.SiteId
INNER JOIN Subsidiaries ON Sites.MainSubsidiaryId=Subsidiaries.SubsidiaryId
LEFT JOIN SiteTypes ON Sites.SiteTypeId = SiteTypes.SiteTypeId
	
GROUP BY SiteTypes.Description,Subsidiaries.SubsidiaryName--,


------------------------------------------------------------------------------------------------------------------------------------
--6 -Cuantos de los que descargaron el App hicieron login
------------------------------------------------------------------------------------------------------------------------------------

USE HN_Ficohsa_ICBanking_wp4

DECLARE 
@StartDate DATETIME,
@EndDate DATETIME

--Periodo
SET @StartDate = '2026-05-01 00:00'
SET @EndDate  = '2026-05-31 23:59'

DECLARE @Mobile INT = 5 

SELECT 
COUNT(DISTINCT AuditLog.UserId) AS Usuarios, 

Subsidiaries.SubsidiaryName AS País,
SiteTypes.Description AS Tipo_Cliente,

CAST(GETDATE() AS DATE)AS FECHA

FROM [HN_Ficohsa_ICBanking_WP4_Logging].[dbo].[AuditLog] AS AuditLog
INNER JOIN Actions ON AuditLog.ActionId = Actions.ActionId 
INNER JOIN Channels ON AuditLog.ChannelId = Channels.ChannelId and Channels.ChannelId = @Mobile
INNER JOIN Sites ON AuditLog.SiteId=Sites.SiteId
INNER JOIN Subsidiaries ON Sites.MainSubsidiaryId=Subsidiaries.SubsidiaryId
LEFT JOIN SiteTypes ON Sites.SiteTypeId = SiteTypes.SiteTypeId

WHERE AuditLog.ActionId = 152    --- Administración - Sincronización de productos
AND AuditLog.[DateTime] BETWEEN @StartDate AND @EndDate
-- agregar fechas
GROUP BY 
SiteTypes.Description,
Subsidiaries.SubsidiaryName


-------------------	-----------------------------------------------------------------------------------------------------------------
--7 -Cantidad de transacciones al cierre del día por categoria y por canal: Consultas, Pagos de TC 
------------------------------------------------------------------------------------------------------------------------------------

USE HN_Ficohsa_ICBanking_wp4

DECLARE 
@StartDate DATETIME,
@EndDate DATETIME

--Periodo
SET @StartDate = '2026-05-01 00:00'
SET @EndDate  = '2026-05-31 23:59' 

--Estado Transaccion
DECLARE @Exitoso INT = 7 
DECLARE @ConErrores INT = 12 
DECLARE @UsuarioNoCompletoTransaccion INT = 14 

--Query  
SELECT
StatusId,
TaskBatches.CreatedBatchUserId,
Features.Description,
COUNT(*) AS Total,
CONVERT(VARCHAR,TaskBatches.CreationDate,101) AS FECHA


INTO #TASK
FROM TaskBatches,TaskStatus,Features

WHERE TaskBatches.CreationDate BETWEEN @StartDate AND @EndDate 
AND TaskBatches.StatusId = TaskStatus.TaskStatusId 
AND TaskBatches.FeatureId= Features.FeatureId				
AND StatusId IN (@Exitoso,@ConErrores,@UsuarioNoCompletoTransaccion) --Incluir los estados que se deseen filtrar		 		

GROUP BY
StatusId,
TaskBatches.CreatedBatchUserId, 
Features.Description,
TaskBatches.CreationDate

-----------------------------------
SELECT 
Subsidiaries.SubsidiaryName AS PAIS,

#TASK.Description,
SUM(#TASK.Total) AS TOTAL,
#TASK.FECHA AS FECHA_TXN,
CAST(GETDATE() AS DATE)AS FECHA

FROM #TASK
INNER JOIN Users ON #TASK.CreatedBatchUserId = Users.UserId
INNER JOIN Sites ON Users.SiteId=Sites.SiteId
INNER JOIN Subsidiaries ON Sites.MainSubsidiaryId=Subsidiaries.SubsidiaryId

GROUP BY 

Subsidiaries.SubsidiaryName,
#TASK.Description,
#TASK.FECHA

DROP TABLE #TASK


SELECT

CAST(MigrationBinnacle.endexecutiondate AS DATE),
SUM(MigrationBinnacle.totalusertomigrate) Total_Usuarios_Migrados,
SUM(MigrationBinnacle.UserMigrationSucced) Total_Usuarios_Migrados_Exitosos,
SUM(MigrationBinnacle.UserMIgrationFail) Total_Usuarios_Migrados_Fallido  

FROM MigrationBinnacle

GROUP BY 
CAST(MigrationBinnacle.endexecutiondate AS DATE)

------------------------------------------------------------------------------------------------------------------------------------
--10 -Cantidad de usuarios activos (Usuarios por estatus)
------------------------------------------------------------------------------------------------------------------------------------

USE HN_Ficohsa_ICBanking_WP4

DECLARE 
@StartDate DATETIME,
@EndDate DATETIME

--Periodo
SET @StartDate = '2026-05-01 00:00'
SET @EndDate  = '2026-05-31 23:59'

SELECT
--Users.Userid,
Subsidiaries.SubsidiaryName AS PAIS,
SiteTypes.Description AS Tipo_Cliente,
UserStatus.[Description] AS [Status],
COUNT(1) Cantidad_Usuarios_x_Status,
CAST(GETDATE() AS DATE)AS FECHA

FROM UserStatus, Users ----(min CreatedDate 05/11/2016 12:00:23 a.m.	max CreatedDate30/01/2017 09:22:07 p.m.)
INNER JOIN Sites ON Users.SiteId=Sites.SiteId
INNER JOIN Subsidiaries ON Sites.MainSubsidiaryId=Subsidiaries.SubsidiaryId
LEFT JOIN SiteTypes ON Sites.SiteTypeId = SiteTypes.SiteTypeId


WHERE UserStatus.UserStatusId = Users.UserStatusId
and Sites.[SiteStatusId] = 1
AND Users.CreatedDate BETWEEN @StartDate AND @EndDate

GROUP BY 
SiteTypes.Description,
Subsidiaries.SubsidiaryName,
UserStatus.[Description]--,



--------------------SISTEMA OPERATIVO CORREGIDO POR INFOCORP EN OCT 2021----------------------------------------------
 drop table #1;
--SE AGREGAN LAS CLAUSULAS WITH (NOLOCK) A LOS SELECT PARA EVITAR TIMEOUT
--SE MODIFICA INNER POR LEFT EN TABLA BrowserUserAgents PARA EVITAR POSIBLE ERROR DE MAPEO DE DICHA TABLA.

USE HN_Ficohsa_ICBanking_wp4

DECLARE 
@StartDate DATETIME,
@EndDate DATETIME

--Periodo
SET @StartDate = '2026-05-01 00:00'
SET @EndDate  = '2026-05-31 23:59' --HASTA INCLUSIVO

DECLARE @Mobile INT = 5

select 
DISTINCT AuditLog.UserId,

Subsidiaries.SubsidiaryName AS PAIS,
SiteTypes.Description AS Tipo_Cliente,

Channels.Description Channel,
AuditLog.ChannelId,
AuditLog.ActionId,
UserStatus.Description AS Status,
Users.[Name],
Users.LastName,
SUBSTRING(BUA.UserAgent,10,50) AS Plataforma, --SI SE DESCOMENTA ESTE CAMPO APARECERAN REGISTROS DE LOGIN REPETIDOS PARA UN MISMO USUARIO PERO CON DISTINTOS BROWSER
Users.Mail,
CAST(GETDATE() AS DATE)AS FECHA
INTO #1
FROM [HN_Ficohsa_ICBanking_WP4_Logging].[dbo].[AuditLog] 
INNER JOIN Users WITH (NOLOCK) ON AuditLog.UserId = Users.UserId
LEFT JOIN UserStatus ON Users.UserStatusId = UserStatus.UserStatusId
INNER JOIN Channels WITH (NOLOCK) ON AuditLog.ChannelId = Channels.ChannelId --AND c.ChannelId = @Mobile
INNER JOIN Sites WITH (NOLOCK) on Users.SiteId = Sites.SiteId
INNER JOIN SiteTypes WITH (NOLOCK) on Sites.SiteTypeId = SiteTypes.SiteTypeId
INNER JOIN Subsidiaries WITH (NOLOCK) on Sites.MainSubsidiaryId = Subsidiaries.SubsidiaryId
LEFT JOIN [HN_Ficohsa_ICBanking_WP4_Logging].[dbo].BrowserUserAgents BUA ON AuditLog.BrowserUserAgentId = BUA.BrowserUserAgentId
WHERE AuditLog.ActionId = 1 --152  (1 = LogOn -> ingreso al sistema)
AND AuditLog.DateTime BETWEEN @StartDate AND @EndDate 
ORDER BY Subsidiaries.SubsidiaryName,ChannelId;

SELECT UserId,
PAIS,
Tipo_Cliente,
Channel,
ChannelId,
ActionId,
Status,
Name,
LastName,
Plataforma,
Mail,
FECHA
FROM #1
GROUP BY  
UserId,
PAIS,
Tipo_Cliente,
Channel,
ChannelId,
ActionId,
Status,
Name,
LastName,
Plataforma,
Mail,
FECHA


------------------------------------------------------------------------------------------------------------------------------------
--15 Total Clientes Nuevos Autoenrolados
------------------------------------------------------------------------------------------------------------------------------------
USE HN_Ficohsa_ICBanking_wp4

DECLARE @StartDate DATE
DECLARE @EndDate DATE

--Periodo
SET @StartDate = '2026-05-01'
SET @EndDate  = '2026-05-31 23:59'


SELECT 
Subsidiaries.SubsidiaryName AS PAIS,
SiteTypes.Description AS Tipo_Cliente,
--SelfRegistrations.SiteId,
--date,
COUNT(*) AS Autoregistrados,
CAST(GETDATE() AS DATE) AS FECHA
--Date

FROM SelfRegistrations
INNER JOIN Sites ON SelfRegistrations.SiteId=Sites.SiteId
INNER JOIN Subsidiaries ON Sites.MainSubsidiaryId=Subsidiaries.SubsidiaryId
LEFT JOIN SiteTypes ON Sites.SiteTypeId = SiteTypes.SiteTypeId

WHERE /*DATE BETWEEN @StartDate AND @EndDate
AND*/ SelfRegistrations.SiteId IS NOT NULL  -- null son los fallidos, agregar en base

GROUP BY SiteTypes.Description,Subsidiaries.SubsidiaryName   --,date
--SelfRegistrations.SiteId--,date



