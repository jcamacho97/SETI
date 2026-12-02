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
--FECHA,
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
--UserId,
--CreatedDate,
--LastLoginDate,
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
--UserId,
--CreatedDate,
COUNT(DISTINCT Users.UserID) cant_usuarios_migrados_primer_login,
CAST(GETDATE() AS DATE)AS FECHA

FROM Users 
INNER JOIN Sites ON (Users.SiteId=Sites.SiteId)
INNER JOIN Subsidiaries ON (Sites.MainSubsidiaryId=Subsidiaries.SubsidiaryId)
LEFT JOIN SiteTypes ON Sites.SiteTypeId = SiteTypes.SiteTypeId

WHERE /*Users.MigrationState IN (0,1)
AND*/ LastLoginDate IS NOT NULL
AND CreatedDate BETWEEN @StartDate AND @EndDate

GROUP BY SiteTypes.Description,Subsidiaries.SubsidiaryName--,UserId,
--CreatedDate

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
--Users.UserId,
--CreatedDate,
--LastLoginDate,
COUNT(DISTINCT Users.UserID) AS  cant_usuarios_migrados_primer_login,
AuditLog.ChannelId,
CAST(GETDATE() AS DATE)AS FECHA

FROM Users 
LEFT JOIN [HN_Ficohsa_ICBanking_WP4_Logging].[dbo].[AuditLog] as AuditLog ON Users.UserID=AuditLog.UserID
INNER JOIN Sites ON (Users.SiteId=Sites.SiteId)
INNER JOIN Subsidiaries ON (Sites.MainSubsidiaryId=Subsidiaries.SubsidiaryId)
LEFT JOIN SiteTypes ON Sites.SiteTypeId = SiteTypes.SiteTypeId

WHERE /*Users.MigrationState IN (0,1)
AND*/ Users.LastLoginDate IS NOT NULL
AND Users.CreatedDate BETWEEN @StartDate AND @EndDate 

GROUP BY
SiteTypes.Description,
Subsidiaries.SubsidiaryName,
AuditLog.ChannelId
--Users.UserId,
--CreatedDate,
--LastLoginDate

--ORDER BY Subsidiaries.SubsidiaryName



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
--UserId,
--CreatedDate,
--LastLoginDate,
Subsidiaries.SubsidiaryName AS PAIS,
SiteTypes.Description AS TIPO_CLIENTE,
COUNT(*) cant_usuarios_migrados_falta_login,
CAST(GETDATE() AS DATE)AS FECHA

FROM Users
INNER JOIN Sites ON (Users.SiteId=Sites.SiteId)
INNER JOIN Subsidiaries ON (Sites.MainSubsidiaryId=Subsidiaries.SubsidiaryId)
LEFT JOIN SiteTypes ON Sites.SiteTypeId = SiteTypes.SiteTypeId

WHERE /*Users.MigrationState IN (0,1)
--AND CAST(LastLoginDate as VARCHAR) IN ('%N&')
AND */LastLoginDate IS NULL
AND CreatedDate BETWEEN @StartDate AND  @EndDate

GROUP BY SiteTypes.Description,Subsidiaries.SubsidiaryName--,UserId,
--CreatedDate,


------------------------------------------------------------------------------------------------------------------------------------
--4. De los usuarios migrados que ya hicieron login. ¿ Qué transacciones hicieron y por que canal (web o móvil)?
------------------------------------------------------------------------------------------------------------------------------------
/*
USE HN_Ficohsa_ICBanking_wp4
DECLARE @StartDate DATE
DECLARE @EndDate DATE

--Periodo
SET @StartDate = '2017-03-01'
SET @EndDate= '2017-04-30'

--Canales
DECLARE @Web INT = 1 
DECLARE @Mobile INT = 5 

SELECT --top 100
BackendLog.ServiceOperation AS Servicio,
Channels.Description AS Canal,
COUNT(*) as Total

FROM BackendLog
INNER JOIN AuditLog ON BackendLog.correlation = AuditLog.correlation 
INNER JOIN Channels ON AuditLog.ChannelId = Channels.ChannelId
--INNER JOIN Users ON Users.UserId = AuditLog.UserId 

WHERE 
CAST(BackendLog.LogDate AS DATE) BETWEEN @StartDate AND @EndDate
AND AuditLog.ChannelId IN (@Web,@Mobile)
AND BackendLog.ServiceOperation NOT LIKE '%ConsultaActivosPasivosCliente%'
--AND Users.MigrationState=1 
--AND Users.LastLoginDate IS NOT NULL


GROUP BY  BackendLog.ServiceOperation,Channels.Description

ORDER BY BackendLog.ServiceOperation ASC
*/
------------------------------------------------------------------------------------------------------------------------------------
--5 Cantidad de usuarios con TouchID activado
------------------------------------------------------------------------------------------------------------------------------------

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
--Users.UserId,
--TermsAndConditions.Activated,
COUNT(*) Count_TouchID_Active,
CAST(GETDATE() AS DATE)AS FECHA
--aux.Last_Update

FROM TermsAndConditions
INNER JOIN (SELECT UserId, MAX([Date]) Last_Update FROM TermsAndConditions GROUP BY UserId) AUX
ON TermsAndConditions.UserId = aux.UserId and TermsAndConditions.[Date] = aux.Last_Update and TermsAndConditions.Activated = 1 -- TOUCHID
INNER JOIN Users ON TermsAndConditions.UserId = Users.UserId
INNER JOIN Sites ON Users.SiteId=Sites.SiteId
INNER JOIN Subsidiaries ON Sites.MainSubsidiaryId=Subsidiaries.SubsidiaryId
LEFT JOIN SiteTypes ON Sites.SiteTypeId = SiteTypes.SiteTypeId
	
GROUP BY SiteTypes.Description,Subsidiaries.SubsidiaryName--,
--Users.UserId,
--TermsAndConditions.Activated--,aux.Last_Update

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
--AuditLog.UserId,
Subsidiaries.SubsidiaryName AS País,
SiteTypes.Description AS Tipo_Cliente,
--Actions.ActionDescription, 
--AuditLog.ChannelId, 
--AuditLog.ActionId,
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
--AuditLog.UserId,
--Actions.ActionDescription, 
--AuditLog.ChannelId, 
--AuditLog.ActionId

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
--#TASK.StatusId,
#TASK.Description,
SUM(#TASK.Total) AS TOTAL,
#TASK.FECHA AS FECHA_TXN,
CAST(GETDATE() AS DATE)AS FECHA

FROM #TASK
INNER JOIN Users ON #TASK.CreatedBatchUserId = Users.UserId
INNER JOIN Sites ON Users.SiteId=Sites.SiteId
INNER JOIN Subsidiaries ON Sites.MainSubsidiaryId=Subsidiaries.SubsidiaryId

GROUP BY 
--#TASK.StatusId,
Subsidiaries.SubsidiaryName,
#TASK.Description,
#TASK.FECHA

DROP TABLE #TASK
------------------------------------------------------------------------------------------------------------------------------------
--8 -Cantidad de errores y exitosas por categoria --***************DON'T RUN***************
------------------------------------------------------------------------------------------------------------------------------------
/*
USE HN_Ficohsa_ICBanking_wp4

DECLARE @StartDate DATE
DECLARE @EndDate DATE
DECLARE @Con_ERROR INT
DECLARE @Sin_ERROR INT

--Periodo
SET @StartDate = '2017-09-01'
SET @EndDate= '2017-09-13'

SET @Sin_ERROR = 1
SET @Con_ERROR = 2

--Canales
DECLARE @Web INT = 1 
DECLARE @Mobile INT = 5 

SELECT 
Subsidiaries.SubsidiaryName AS PAIS,
BackendLog.ServiceOperation AS Servicio, 
Channels.Description AS Canal, 

CASE WHEN BackendLog.BackendLogStatusId=1 THEN 'Sin_ERROR' 	
	ELSE 'Con_ERROR' END AS Estado,

COUNT(*) AS Total,

CONVERT(VARCHAR,BackendLog.LogDate,111) 

FROM BackendLog
INNER JOIN AuditLog ON BackendLog.correlation = AuditLog.correlation 
INNER JOIN Channels ON AuditLog.ChannelId = Channels.ChannelId
INNER JOIN Sites ON AuditLog.SiteId=Sites.SiteId
INNER JOIN Subsidiaries ON Sites.MainSubsidiaryId=Subsidiaries.SubsidiaryId


WHERE  CAST(BackendLog.LogDate AS DATE) BETWEEN @StartDate AND @EndDate
AND AuditLog.ChannelId IN (@Web,@Mobile)				
--AND BackendLog.BackendLogStatusId IN (@Con_ERROR, @Sin_ERROR)
--AND BackendLog.ServiceOperation NOT LIKE '%ConsultaActivosPasivosCliente%'
--AND Subsidiaries.SubsidiaryName = 'Honduras'

GROUP BY 
Subsidiaries.SubsidiaryName,
BackendLog.ServiceOperation, 
Channels.Description, 
BackendLog.BackendLogStatusId,
CONVERT(VARCHAR,BackendLog.LogDate,111) 

ORDER BY 
BackendLog.ServiceOperation, 
Canal, 
BackendLogStatusId ASC

*/
------------------------------------------------------------------------------------------------------------------------------------
--8.a Cantidad de errores por categoria 
------------------------------------------------------------------------------------------------------------------------------------

/*
USE HN_Ficohsa_ICBanking_wp4

DECLARE @StartDate DATE
DECLARE @EndDate DATE
DECLARE @Con_ERROR INT
--DECLARE @Sin_ERROR INT

--Periodo
SET @StartDate = '2017-03-01'
SET @EndDate = '2017-03-29'
--SET @Sin_ERROR = 1
SET @Con_ERROR = 2

--Canales
DECLARE @Web INT = 1 
DECLARE @Mobile INT = 5 

SELECT 
BackendLog.serviceoperation AS Servicio,
Channels.Description AS Canal, 
BackendLog.BackendLogStatusId AS Estado, 
COUNT(*) AS Total

FROM BackendLog 
INNER JOIN AuditLog ON BackendLog.Correlation = AuditLog.Correlation 
INNER JOIN Channels ON AuditLog.ChannelId = Channels.ChannelId

WHERE  
CAST(BackendLog.LogDate AS DATE) BETWEEN @StartDate AND @EndDate 
AND AuditLog.ChannelId IN (@Web,@Mobile)				
AND BackendLog.BackendLogStatusId IN (@Con_ERROR) --, @Sin_ERROR)
AND BackendLog.ServiceOperation NOT LIKE  '%ConsultaActivosPasivosCliente%'

GROUP BY 
BackendLog.ServiceOperation,
Channels.Description, 
BackendLog.BackendLogStatusId


ORDER BY 
BackendLog.ServiceOperation,
Canal,
BackendLogStatusId ASC

*/

------------------------------------------------------------------------------------------------------------------------------------
--9 -Cantidad de usuarios totales: migrados + nuevos --- CHECK!! CANT MATCH!!
------------------------------------------------------------------------------------------------------------------------------------

--SELECT 
--SUM(MigrationBinnacle.totalusertomigrate) AS Total_Usuarios_Migrados,
--SUM(MigrationBinnacle.UserMigrationSucced) AS Total_Usuarios_Migrados_Exitosos,
--SUM(MigrationBinnacle.UserMIgrationFail) AS Total_Usuarios_Migrados_Fallido 

--FROM MigrationBinnacle
  
--WHERE [EndExecutionDate] BETWEEN '2017-03-01' AND '2017-03-31'*

SELECT
--TOTAL USUARIOS MIGRADOS **CAN'T MATCH CON PAIS**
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
AND Users.CreatedDate /*< @EndDate*/BETWEEN @StartDate AND @EndDate

GROUP BY 
SiteTypes.Description,
Subsidiaries.SubsidiaryName,
UserStatus.[Description]--,
--Users.Userid


------------------------------------------------------------------------------------------------------------------------------------
--11 SO por que ingresaron el APP
------------------------------------------------------------------------------------------------------------------------------------

--USE HN_Ficohsa_ICBanking_wp4

----DECLARE @StartDate DATE
----DECLARE @EndDate DATE

----Periodo
----SET @StartDate = '2021-09-01'
----SET @EndDate= '2021-10-01'

----DECLARE @Mobile INT = 5 

--SELECT
--DISTINCT AuditLog.UserId, 
--Subsidiaries.SubsidiaryName AS PAIS,
--SiteTypes.Description AS Tipo_Cliente,
--AuditLog.ChannelId,
--AuditLog.ActionId,
--Users.UserName,
--UserStatus.Description AS Status,
--Users.[Name],
--Users.LastName,
--SUBSTRING(BrowserUserAgents.UserAgent,10,50) AS Plataforma,
----BrowserUserAgents.UserAgent AS Plataforma_Detalle,
--Users.Mail


--FROM [HN_Ficohsa_ICBanking_WP4_Logging].[dbo].[AuditLog] AS AuditLog
--INNER JOIN Actions ON AuditLog.ActionId = Actions.ActionId 
--INNER JOIN Channels ON AuditLog.ChannelId = Channels.ChannelId --AND Channels.ChannelId = @Mobile
--INNER JOIN Users ON AuditLog.UserId = Users.UserId
--INNER JOIN BrowserUserAgents ON AuditLog.BrowserUserAgentId = BrowserUserAgents.BrowserUserAgentId
--INNER JOIN Sites ON Users.SiteId=Sites.SiteId
--INNER JOIN Subsidiaries ON Sites.MainSubsidiaryId=Subsidiaries.SubsidiaryId
--LEFT JOIN SiteTypes ON Sites.SiteTypeId = SiteTypes.SiteTypeId
--LEFT JOIN UserStatus ON Users.UserStatusId = UserStatus.UserStatusId

--WHERE AuditLog.ActionId = 1 --152
----AND AuditLog.[DateTime] BETWEEN CONVERT(DATETIME,@StartDate,103) AND CONVERT(DATETIME,@EndDate,103) 
--	 -- agregar fechas

--ORDER BY 
--Subsidiaries.SubsidiaryName,ChannelId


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
--CAST(AuditLog.[DateTime] AS DATE) AS DATE,
Subsidiaries.SubsidiaryName AS PAIS,
SiteTypes.Description AS Tipo_Cliente,
--Actions.actiondescription,
Channels.Description Channel,
AuditLog.ChannelId,
AuditLog.ActionId,
UserStatus.Description AS Status,
Users.[Name],
Users.LastName,
--Users.CellPhone,
--au.BrowserUserAgentId, --SI SE DESCOMENTA ESTE CAMPO APARECERAN REGISTROS DE LOGIN REPETIDOS PARA UN MISMO USUARIO PERO CON DISTINTOS BROWSER
SUBSTRING(BUA.UserAgent,10,50) AS Plataforma, --SI SE DESCOMENTA ESTE CAMPO APARECERAN REGISTROS DE LOGIN REPETIDOS PARA UN MISMO USUARIO PERO CON DISTINTOS BROWSER
--BUA.UserAgent AS Plataforma_Detalle, --SI SE DESCOMENTA ESTE CAMPO APARECERAN REGISTROS REPETIDOS DE LOGIN PARA UN MISMO USUARIO PERO CON DISTINTOS BROWSER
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
--WHERE [PAIS] = 'Honduras'
--WHERE [PAIS] not like '%Honduras%'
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
--12 Usuarios con Agencia y Oficial
------------------------------------------------------------------------------------------------------------------------------------
/*
Select U.Name, U.LastName, U.CreatedDate, A.AgenncyName, O.OfficerName 
From users U
Inner join sites S on u.SiteId = S.SiteId
Inner join BackOffice.Agencies A on S.AgencyCode = A.AgencyCode
Inner join BackOffice.Officers O on S.OfficerCode = O.OfficerCode
-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
--13 Logon de usuarios mediante la App y fecha del mismo para poder consultar rangos
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
Select U.Name, U.LastName, A.DateTime as FechaLogOn
From users U
Inner join auditlog A on U.userid = A.ResponseMessage.value('(//UserId)[1]', 'nvarchar(max)')
Where A.ServiceOperationId = -1299572922
And A.channelid = 5
*/

---------------------------------------------------------------------------------------------------------------------------------------------------
--14 Total Clientes Nuevos/ Viejos - para cruce con data de Andromeda (BASE SEMANAL DE USUARIOS  Lunes y Jueves)
---------------------------------------------------------------------------------------------------------------------------------------------------
USE HN_Ficohsa_ICBanking_wp4

DECLARE @StartDate DATE
DECLARE @EndDate DATE

--Periodo
--SET @StartDate = '2020-05-01'
--SET @EndDate= '2020-05-31'

SELECT
Subsidiaries.SubsidiaryName AS PAIS,
Users.SiteId, 
Users.UserId,
SiteTypes.Description AS TIPO_CLIENTE,
CONVERT(DATE,Users.CreatedDate,103) AS CreatedDate,
CONVERT(DATE,Users.LastLoginDate,103) AS LastLoginDate,
Users.MigrationState,
CASE WHEN Users.SiteId IN (SELECT SiteId FROM SelfRegistrations) /*WHERE CAST(SelfRegistrations.Date AS date) BETWEEN @StartDate AND @EndDate)*/ THEN 1 ELSE 0 END AS 'Autoenrolado',
UserStatus.Description AS Status,
SecurityDevices.Description,
BackOffice.Agencies.AgenncyName,
BackOffice.Officers.OfficerName,
REPLACE(Users.Mail,',',' ') AS Mail,
Users.WorkPhone,
Users.CellPhone,
CASE WHEN Sites.SiteTypeId = 2 THEN REPLACE(Sites.Name,'Ñ','N') ELSE '' END AS Empresa,
REPLACE(Users.UserName,',',' ') AS UserName,
REPLACE(Users.Name,'	','') AS Name,
REPLACE(Users.LastName,'	','') AS LastName,
-- (CASE WHEN (Sites.[DeviceFingerprint] = 1 AND Sites.[FraudAnalysis] = 1) THEN 1 ELSE 0 END) AS DeviceFingerprint
Sites.[DeviceFingerprint],
Sites.FraudAnalysis,
Users.ActiveVUMobileSeed					-- TOKEN INTEGRADO  MAY2025
INTO #Users1
FROM Users
INNER JOIN Sites ON Users.SiteId=Sites.SiteId
LEFT JOIN Subsidiaries ON Sites.MainSubsidiaryId=Subsidiaries.SubsidiaryId
LEFT JOIN UserStatus ON Users.UserStatusId = UserStatus.UserStatusId
LEFT JOIN SiteTypes ON Sites.SiteTypeId = SiteTypes.SiteTypeId
LEFT JOIN UserSecurityDevicesByChannel ON Users.UserId = UserSecurityDevicesByChannel.UserId
LEFT JOIN SecurityDevices ON UserSecurityDevicesByChannel.[SecurityDeviceId] = SecurityDevices.[SecurityDeviceId]
LEFT JOIN BackOffice.Agencies ON Sites.AgencyCode = BackOffice.Agencies.AgencyCode
LEFT JOIN BackOffice.Officers ON Sites.OfficerCode = BackOffice.Officers.OfficerCode
where Users.[UserStatusId] NOT IN (10)
GROUP BY 
Subsidiaries.SubsidiaryName,
Users.SiteId,
Users.UserId,
SiteTypes.Description,
Users.CreatedDate,
Users.LastLoginDate,
Users.MigrationState,
Users.SiteId,
UserStatus.Description,
SecurityDevices.Description,
BackOffice.Agencies.AgenncyName,
BackOffice.Officers.OfficerName,
Users.Mail,
Users.WorkPhone,
Users.CellPhone,
Sites.SiteTypeId,
Sites.Name,
Users.UserName,
Users.Name,
Users.LastName,
Sites.DeviceFingerprint,
Sites.FraudAnalysis,
Users.ActiveVUMobileSeed
ORDER BY Users.CreatedDate
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

SELECT 
PAIS, 
SiteId,
UserId,
TIPO_CLIENTE,
CreatedDate,
LastLoginDate,
MigrationState,
Autoenrolado,
Status,
Description,
REPLACE(Mail,'	','') AS Mail,
WorkPhone,
CellPhone,
REPLACE(UserName,'	','') AS UserName,
Name,
LastName,
REPLACE(AgenncyName,'	','') AS AgenncyName,
REPLACE(OfficerName,'	','') AS OfficerName,
--REPLACE(Empresa,',',' ') AS Empresa
Empresa,
DeviceFingerprint,
FraudAnalysis,
ActiveVUMobileSeed				-- TOKEN INTEGRADO MAY2025
INTO #Users2
FROM #Users1
GROUP BY 
PAIS, 
SiteId,
UserId,
TIPO_CLIENTE,
CreatedDate,
LastLoginDate,
MigrationState,
Autoenrolado,
Status,
Description,
AgenncyName,
OfficerName,
Mail,
WorkPhone,
CellPhone,
Empresa,
UserName,
Name,
LastName,
DeviceFingerprint,
FraudAnalysis,
ActiveVUMobileSeed

-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

SELECT
SiteId,
[UserId],
COUNT (AuditLogId) as Web
--[ActionId]
INTO #WEB
FROM [HN_Ficohsa_ICBanking_WP4_Logging].[dbo].[AuditLog]
WHERE [ChannelId] = 1
--AND [DateTime] BETWEEN '20190301' AND '20190531' 
GROUP BY  SiteId, [UserId]
ORDER BY [UserId]

--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

SELECT
SiteId,
[UserId],
COUNT (AuditLogId) as App
--[ActionId]
INTO #MOBILE
FROM [HN_Ficohsa_ICBanking_WP4_Logging].[dbo].[AuditLog]
WHERE [ChannelId] = 5
--AND [DateTime] BETWEEN '20190301' AND '20190531' 
GROUP BY 
SiteId,
[UserId]
ORDER BY [UserId]


--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
SELECT 
#Users2.*,
     CASE WHEN #WEB.Web IS NULL THEN 0 ELSE #WEB.Web END AS Web,
     CASE WHEN #MOBILE.App IS NULL THEN 0 ELSE #MOBILE.App END AS App
INTO #CHANNEL
FROM #Users2
FULL OUTER JOIN #WEB ON #Users2.UserId=#WEB.UserId AND #Users2.SiteId=#WEB.SiteId
FULL OUTER JOIN #MOBILE ON #Users2.UserId=#MOBILE.UserId AND #Users2.SiteId=#MOBILE.SiteId

--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
SELECT 
#CHANNEL.PAIS, 
#CHANNEL.SiteId, 
#CHANNEL.UserId,
#CHANNEL.TIPO_CLIENTE,
#CHANNEL.CreatedDate,
#CHANNEL.LastLoginDate,
#CHANNEL.MigrationState,
#CHANNEL.Autoenrolado,
#CHANNEL.Status,
#CHANNEL.Description,
CASE WHEN App > 0 THEN 'Usuario Movil' ELSE '' END AS Usuario_Movil_30días,
CASE WHEN (App = 0 AND Web = 0) THEN 'Ninguno'
	 WHEN Web = 0 THEN 'Solo App'
	 WHEN App = 0 THEN 'Solo Web'
	 WHEN App = Web THEN 'Indiferente'
	 WHEN (App > 0 AND Web>0) THEN 'Indiferente'
	 ELSE '' END AS Canales_30días,
CASE WHEN Web > App THEN 'Web'
	 WHEN App > Web THEN 'App'
	 WHEN (App = 0 AND Web = 0) THEN 'Ninguno'
	 WHEN (App = Web) THEN 'Ambos'
	 WHEN (App>0 AND Web>0) THEN 'Ambos'
	 ELSE '' END AS Canal_Mas_Utilizado_30días,
#CHANNEL.Mail,
#CHANNEL.WorkPhone,
#CHANNEL.CellPhone,
#CHANNEL.UserName,
#CHANNEL.Name,
#CHANNEL.LastName,
#CHANNEL.AgenncyName,
#CHANNEL.OfficerName,
#CHANNEL.Empresa,
#CHANNEL.DeviceFingerprint,
#CHANNEL.FraudAnalysis,
#CHANNEL.ActiveVUMobileSeed						-- TOKEN INTEGRADO MAY2025
INTO #CHANNEL1
FROM #CHANNEL
WHERE PAIS IS NOT NULL


--- 14.B ---->> PARA TRAER LA ÚLTIMA PLATAFORMA DE USO DEL CLIENTE
-------------------------------------------------------------------------------------------------------------------------------------------------------------------
-- drop table #1;
select 
DISTINCT AuditLog.UserId,
Subsidiaries.SubsidiaryName AS PAIS,
Channels.Description Channel,
AuditLog.ChannelId,
AuditLog.ActionId,
UserStatus.Description AS Status,
SUBSTRING(BUA.UserAgent,10,50) AS Plataforma, --SI SE DESCOMENTA ESTE CAMPO APARECERAN REGISTROS DE LOGIN REPETIDOS PARA UN MISMO USUARIO PERO CON DISTINTOS BROWSER
CAST(GETDATE() AS DATE)AS FECHA,
AuditLog.DateTime as FECF
INTO #1
FROM [HN_Ficohsa_ICBanking_WP4_Logging].[dbo].[AuditLog] 
INNER JOIN Users WITH (NOLOCK) ON AuditLog.UserId = Users.UserId
LEFT JOIN UserStatus ON Users.UserStatusId = UserStatus.UserStatusId
INNER JOIN Channels WITH (NOLOCK) ON AuditLog.ChannelId = Channels.ChannelId --AND c.ChannelId = @Mobile
INNER JOIN Sites WITH (NOLOCK) on Users.SiteId = Sites.SiteId
INNER JOIN SiteTypes WITH (NOLOCK) on Sites.SiteTypeId = SiteTypes.SiteTypeId
INNER JOIN Subsidiaries WITH (NOLOCK) on Sites.MainSubsidiaryId = Subsidiaries.SubsidiaryId
LEFT JOIN [HN_Ficohsa_ICBanking_WP4_Logging].[dbo].BrowserUserAgents BUA ON AuditLog.BrowserUserAgentId = BUA.BrowserUserAgentId
WHERE AuditLog.ActionId = 1 --> Ingreso al sistema      152
--AND AuditLog.DateTime BETWEEN @StartDate AND @EndDate 
ORDER BY Subsidiaries.SubsidiaryName,ChannelId;

--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
-- DROP TABLE #TEMP_PLA;
 SELECT pais,
 UserId,
 Status,
 PLATAFORMA,
 (CASE WHEN ChannelId = 1 THEN 'WEB'
	   WHEN ChannelId = 5 THEN 'APP' ELSE 'OTRO' END) AS CHANNELID,
 (CASE WHEN Plataforma LIKE '%iPhone%' THEN 'iPhone'
	  WHEN Plataforma LIKE '%iPad%' THEN 'iPad'
	  WHEN Plataforma LIKE '%%Android%' THEN 'Android'
	  WHEN Plataforma LIKE '%%Linux%' THEN 'Web'
	  WHEN Plataforma LIKE '%%Mac%' THEN 'Web'
	  WHEN Plataforma LIKE '%%Window%' THEN 'Web'
	  ELSE Plataforma END) AS PLATAFORMA_FINAL,
FECF AS FECHA
INTO #TEMP_PLA
 FROM #1
 WHERE PAIS = 'Honduras'
 GROUP BY  Pais, UserId, Status, Plataforma, ChannelId, FECF
 ORDER BY UserId

 -- DROP TABLE #TEM2;
 SELECT 
 PAIS, [USERID], [STATUS], CHANNELID, -- PLATAFORMA_FINAL, 
 PLATAFORMA, FECHA
 INTO #TEM2
 FROM #TEMP_PLA
 GROUP BY 
 PAIS, [USERID], [STATUS], CHANNELID, -- PLATAFORMA_FINAL, 
 PLATAFORMA, FECHA
 ORDER BY UserId ASC, FECHA DESC

 -- drop table #TEM3;
 SELECT 
 PAIS, USERID, MAX(FECHA) AS FECHA
 INTO #TEM3
 FROM #TEM2
 GROUP BY
 PAIS, USERID
 ORDER BY USERID ASC, FECHA DESC

-- drop table #PLATF;
 SELECT 
	A.PAIS, A.USERID, A.FECHA, B.CHANNELID, B.PLATAFORMA
 INTO #PLATF
 from #TEM3 A 
 LEFT JOIN #TEM2 B ON A.PAIS = B.PAIS AND A.USERID = B.USERID AND A.FECHA=B.FECHA
 GROUP BY A.PAIS, A.USERID, A.FECHA, B.CHANNELID, B.PLATAFORMA
 ORDER BY USERID ASC
 
 ----------------------------------------------------------------------------------------
--- 14.C ---->>  TRAER EL TOKENID PUSH NOTIFICATIONS
 SELECT U.UserId, U.UserName, PNS.TokenId, SU.SubsidiaryName
 INTO  #Push1
 FROM PushNotificationsTokens PNS
      INNER JOIN Users U ON PNS.UserIdentifier = U.UserId
      INNER JOIN Sites S ON S.SiteId = U.SiteId
      INNER JOIN Subsidiaries SU ON SU.SubsidiaryId = S.MainSubsidiaryId
 ORDER BY U.UserId DESC;

 
 select UserID, UserName, max(TokenId) as TokenId, subsidiaryName as PAIS
 into #PUSH
 from #Push1
 group by UserID, UserName, subsidiaryName
 order by userId asc

 -----------------------------------------------------------------------------------------
 -- +++++++++++++++++    BASE FINAL DE USUARIOS  +++++++++++++++
 -----------------------------------------------------------------------------------------
 -- DROP TABLE #INTERB;
SELECT a.*, (CASE WHEN c.TokenID IS NULL THEN 'NO' ELSE 'SI' END) as TokenID,
(Case when b.PLATAFORMA is NULL THEN '' else b.PLATAFORMA end) as Plataforma
INTO #INTERB
FROM #CHANNEL1 a
LEFT JOIN #PLATF b on a.UserId =b.USERID and a.PAIS = b.PAIS
LEFT JOIN #PUSH c on a.UserId = c.UserId and a.UserName = c.UserName and a.PAIS = c.Pais
--WHERE Status not in ('Deleted')
GROUP BY 
	a.PAIS,
	a.SiteId,
	a.UserId,
	a.TIPO_CLIENTE,
	a.CreatedDate,
	a.LastLoginDate,
	a.MigrationState,
	a.Autoenrolado,
	a.Status,
	a.Description,
	a.Usuario_Movil_30días,
	a.Canales_30días,
	a.Canal_Mas_Utilizado_30días,
	a.Mail,
	a.WorkPhone,
	a.CellPhone,
	a.UserName,
	a.Name,
	a.LastName,
	a.AgenncyName,
	a.OfficerName,
	a.Empresa,
	a.DeviceFingerprint,
	a.FraudAnalysis,
	a.ActiveVUMobileSeed,	 -- TOKEN INTEGRADO MAY2025
	c.TokenId,
	b.Plataforma
	

	SELECT * FROM #INTERB

-- 28Jul25:  1,327,911  (sin TokenId)

DROP TABLE #Users1
DROP TABLE #Users2
DROP TABLE #WEB
DROP TABLE #MOBILE
DROP TABLE #CHANNEL
DROP TABLE #CHANNEL1
DROP TABLE #INTERB

	-- SELECT * FROM #INTERB WHERE TOKENID = 'SI' ORDER BY USERID ASC                    -- 62,584  vs. 62,569
	-- SELECT * FROM #INTERB WHERE TOKENID = 'SI' AND PAIS Like '%Panam%' ORDER BY USERID ASC   

------------------------------------------------------------------------------------------------------------------------------------
--15 Total Clientes Nuevos Autoenrolados
------------------------------------------------------------------------------------------------------------------------------------
USE HN_Ficohsa_ICBanking_wp4

DECLARE @StartDate DATE
DECLARE @EndDate DATE

--Periodo
SET @StartDate = '2026-05-01'
SET @EndDate  = '2026-05-31 23:59'
--SET @EndDate= '2024-11-30'  --UN DIA MAS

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


-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------






















------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
--TODOS LOS USUARIOS EN LA TABLA CON SU PAIS
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
SELECT
Subsidiaries.SubsidiaryName AS PAIS, 
Users.UserId,
REPLACE(Users.UserName,',',' ') AS UserName,
--ReservedUserInformation.DocumentNumber,
CONVERT(DATE,Users.CreatedDate,103) AS CreatedDate,
CONVERT(DATE,Users.LastLoginDate,103) AS LastLoginDate,
GETDATE() as FECHA_ACTUAL,
Users.MigrationState,
UserStatus.Description AS Status,
REPLACE(Users.Name,'	','') AS Name,
REPLACE(Users.LastName,'	','') AS LastName,
users.mail,
users.[workphone],
users.cellphone

INTO #TEMP1
FROM Users
INNER JOIN Sites ON Users.SiteId=Sites.SiteId
LEFT JOIN Subsidiaries ON Sites.MainSubsidiaryId=Subsidiaries.SubsidiaryId
--LEFT JOIN ReservedUserInformation ON Users.UserName=ReservedUserInformation.UserName
LEFT JOIN UserStatus ON Users.UserStatusId = UserStatus.UserStatusId
WHERE [dbo].[Subsidiaries].[SubsidiaryName] LIKE '%Honduras%'

ORDER BY Users.CreatedDate

------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
-- CONVIERTO FECHA ACTUAL
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

SELECT PAIS,
UserId,
REPLACE(UserName,',',' ') AS UserName,
CreatedDate,
LastLoginDate,
CONVERT(DATE,FECHA_ACTUAL,103) AS FECHA_ACTUAL,
MigrationState,
#TEMP1.Status,
REPLACE(Name,'	','') AS Name,
REPLACE(LastName,'	','') AS LastName,
mail,
workphone,
cellphone
into #TEMP2
FROM #TEMP1

------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
-- CLIENTES QUE NUNCA HAN HECHO LOGIN
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

SELECT * FROM #TEMP2
WHERE LASTLOGINDATE IS NULL
AND CreatedDate <> FECHA_ACTUAL
AND STATUS NOT LIKE ('Deleted')
ORDER BY CreatedDate

------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
-- CLIENTES SIN LOGIN EN 60+ DIAS
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

SELECT PAIS,
UserId,
REPLACE(UserName,',',' ') AS UserName,
CreatedDate,
LastLoginDate,
CONVERT(DATE,FECHA_ACTUAL,103) AS FECHA_ACTUAL,
DATEDIFF(DAY,LastLoginDate,FECHA_ACTUAL) AS DIAS_DIF,
MigrationState,
#TEMP2.Status,
Name,
LastName,
mail,
workphone,
cellphone

INTO #TEMP3
FROM #TEMP2
WHERE LASTLOGINDATE IS NOT NULL
AND CreatedDate <> FECHA_ACTUAL
AND STATUS NOT LIKE ('Deleted')
ORDER BY CreatedDate
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
SELECT * FROM #TEMP3
WHERE DIAS_DIF>=60
ORDER BY CREATEDDATE


------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
--USUARIOS CREADOS POR OFICIAL Y AGENCIA
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

Select Subsidiaries.SubsidiaryName AS PAIS,
REPLACE(U.UserName,',',' ') AS UserName,
REPLACE(U.Name,'	','') AS Name,
REPLACE(U.LastName,'	','') AS LastName,
cast(U.CreatedDate as date) as CreatedDate /*U.CreatedDate*/,
CONVERT(DATE,U.LastLoginDate,103) AS LastLoginDate,
U.MigrationState,
UserStatus.Description AS Status,
u.mail,
u.[workphone],
u.cellphone,
A.AgenncyName,
O.OfficerName 

From users U

Inner join sites S on u.SiteId = S.SiteId
Inner join BackOffice.Agencies A on S.AgencyCode = A.AgencyCode
Inner join BackOffice.Officers O on S.OfficerCode = O.OfficerCode
LEFT JOIN Subsidiaries ON S.MainSubsidiaryId=Subsidiaries.SubsidiaryId
LEFT JOIN UserStatus ON U.UserStatusId = UserStatus.UserStatusId

where cast(U.CreatedDate as date) BETWEEN '2020-03-01' AND '2020-03-31'
and [dbo].[Subsidiaries].[SubsidiaryName] LIKE '%Panam%'


DROP TABLE #TEMP1
DROP TABLE #TEMP2
DROP TABLE #TEMP3

------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
--USUARIOS DESBLOQUEADOS
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

SELECT
Subsidiaries.SubsidiaryName,
BO_AuditLog.UserIpAddress,
BO_AuditLog.UserName AS Usuario_BackOffice,
Actions.ActionName,
BO_AuditLog.DateTime AS Fecha_Desbloqueo,
Users.LastLoginDate,
Users.UserName AS Usuario_Cliente,
REPLACE(Users.Name,'	','') AS Name,
REPLACE(Users.LastName,'	','') AS LastName

FROM BackOffice.AuditLog AS BO_AuditLog
INNER JOIN Actions ON BO_AuditLog.ActionId = Actions.ActionId AND Actions.ActionId=37
INNER JOIN Users ON BO_AuditLog.RequestMessage.value('(.//UserId)[1]', 'nvarchar(max)') = Users.UserId
INNER JOIN Sites ON Users.SiteId = Sites.SiteId
INNER JOIN Subsidiaries ON Subsidiaries.SubsidiaryId = Sites.MainSubsidiaryId

WHERE CAST(BO_AuditLog.DateTime AS DATE) BETWEEN '2020-01-01' AND '2020-01-31'
AND [dbo].[Subsidiaries].[SubsidiaryName] LIKE '%Guatemala%'






