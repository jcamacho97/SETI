drop table MIS_BI.MIS_BI.TBL_SOLIC_TC

select distinct  
 Numero_Identificacion__c as [IDENTIDAD]
,'SOLICITUD_TC' as [EXCLUSION]
,max(CreatedDate) as CreatedDate
into MIS_BI.MIS_BI.TBL_SOLIC_TC
FROM [SF_HN].[SALES_FORCE].[dbo].[Preventa__c_BI]
where Descripcion_Precalificacion__c = 'Aprobado'
and Respuesta_Precalificacion__c = 'APR'
and Numero_Identificacion__c is not null
and Estatus__c in ('Nuevo')
and CreatedDate BETWEEN GETDATE()-90 AND GETDATE()
group by 
Numero_Identificacion__c

select count(0), count(distinct IDENTIDAD) from MIS_BI.MIS_BI.TBL_SOLIC_TC
select top 10 * from MIS_BI.MIS_BI.TBL_SOLIC_TC

--select top 10 *
--FROM [SVRDBSF.ALCANCE.LOCAL].[SALES_FORCE].[dbo].[Preventa__c_BI]
--where Descripcion_Precalificacion__c = 'Aprobado'
--	and Numero_Identificacion__c = '0801199421368'

