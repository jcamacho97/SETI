 DECLARE @FECHA NUMERIC

 SET @FECHA = 202604
 
 select *,
     CASE 
        WHEN ag_name IN ('Usuarios GO', 'Tarjeta Recargable', 'Tengo Honduras') --Tengo honduras no incluir**
        THEN 'APP TENGO'  ELSE 'KIOSKOS TENGO' END AS IDENTIFICADOR_APP,
	CASE   WHEN (biller_ref in ('ENEE') and ag_name in ('Kioskos')) or 
         biller_ref IN ('elga','elga-deposito','elga-prestamo','dnvt','ficohsa-deprefer',
							  'rap','tarjetaficohsa','tarjetaficohsausd','hondutel','matricula-unah','admision-unah',
							  'ficohsa-depositos','ficohsa-deporef','ficohsa-prestamos','tigo-movil','tigo-casa','ficohsaretiros',
							  'bieinm-amsps','serpub-amsps','indcom-amsps','reco','argos','volumenven-amdc','dnvt',
							  'multa-transito','loto','aguas-de-san-pedro','sanaa-tgu' )
        OR Biller_name IN ( 'Ficohsa Depositos','Ficohsa Prestamos','Ficohsa Retiros','Tarjeta Ficohsa','Tarjeta Ficohsa USD','Remesas','Ficohsa-Deprefer')
        THEN 'INCLUIR FICOHSA'
        ELSE 'NO INCLUIR FICOHSA'
		END AS SERVICIOS_FICOHSA
INTO #TEMP1
from BITENGO.ASTRADTS.[dbo].ft_billpay
where aniomes = @FECHA

-- select top 10 * from #Temp1

SELECT *
INTO #TEMP3
FROM #TEMP1
WHERE SERVICIOS_FICOHSA = 'INCLUIR FICOHSA'

SELECT *,
     CASE 
     WHEN ag_name IN ('Usuarios GO', 'Tarjeta Recargable', 'Tengo Honduras') --Tengo honduras no incluir**
            THEN 'APP TENGO'    ELSE 'KIOSKOS TENGO'  END AS IDENTIFICADOR_APP
INTO #TEMP2
FROM BITENGO.ASTRADTS.[dbo].FT_RETIROS_FICOHSA
where aniomes = @FECHA


SELECT 
trans_id
,tr_id
,tr_type
,tr_state
,tr_last_modified
,fecha
,semana_filtro
,Anio
,anio_semana
,AnioMes
,Datecode
,Nombre_Mes
,Semana
,agent_reference
,Agente
,Biller_ref
,Biller_name
,reference1
,reference2
,telefono
,Biller
,nombre
,NULL AS id_beneficiario
,NULL AS ref_ficohsa
,tp_type
,tp_amount
,taza_cambio
,taza_cambio_diaria
,Rango_transaccion_usuario
,Costo_transaccion_usuario
,rango_comision_agente
,factor_comision_agente
,comision_agente
,rango_comision_biller
,factor_comision_biller
,comision_biller
,ag_name
,Costo_adicional
,Dia
,numusu
,service_tr_id
,IDENTIFICADOR_APP
,SERVICIOS_FICOHSA
INTO #BASEFINAL
FROM #TEMP3

UNION ALL

SELECT 
trans_id
,tr_id
,tr_type
,tr_state
,tr_last_modified
,fecha
,semana_filtro
,Anio
,anio_semana
,AnioMes
,Datecode
,Nombre_Mes
,Semana
,agent_reference COLLATE SQL_Latin1_General_CP1_CI_AS
,Agente COLLATE SQL_Latin1_General_CP1_CI_AS
,Biller_ref COLLATE SQL_Latin1_General_CP1_CI_AS
,Biller_name COLLATE SQL_Latin1_General_CP1_CI_AS
,reference1 COLLATE SQL_Latin1_General_CP1_CI_AS
,reference2 COLLATE SQL_Latin1_General_CP1_CI_AS
,telefono
,Biller COLLATE SQL_Latin1_General_CP1_CI_AS
,nombre COLLATE SQL_Latin1_General_CP1_CI_AS
,id_beneficiario
,ref_ficohsa
,tp_type
,tp_amount
,taza_cambio
,taza_cambio_diaria
,Rango_transaccion_usuario
,Costo_transaccion_usuario
,rango_comision_agente
,factor_comision_agente
,comision_agente
,NULL AS rango_comision_biller
,factor_comision_biller
,comision_biller
,ag_name
,Costo_adicional
,Dia
,NULL AS numusu
,NULL AS service_tr_id
,IDENTIFICADOR_APP
,'INCLUIR FICOHSA' AS SERVICIOS_FICOHSA
FROM #TEMP2




-- INSERT INTO BI.DBO.BASE_CORRESPONSAL_FICOHSA_TENGO
SELECT *,
(tp_amount/taza_cambio) AS MONTO_USD
FROM #BASEFINAL
--where biller_name like '%Retiro%'







