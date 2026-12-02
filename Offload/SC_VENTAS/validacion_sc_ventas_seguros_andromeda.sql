/* =====================================================================================================
   VALIDACION de SC_VENTAS (rama SEGUROS) en ANDROMEDA para una fecha.
   Es el SELECT del INSERT de SC_VENTAS.SQL SIN la linea "INSERT INTO ...SC_VENTAS" (no escribe nada),
   con @ParamFecha declarado. La logica no cambia; solo se agregaron dos alias (ANCLA y CANAL_ASESOR)
   para poder leer el resultado.  Compara el resultado con la salida de nb_sc_ventas.ipynb (FECHA_PARAM).

   Sin confirmar: el tipo de @ParamFecha. Se declara DATE; si GetPrimerDiaMes espera otro tipo (p. ej. DATETIME), cambialo.
   ===================================================================================================== */

DECLARE @ParamFecha DATE = '2025-12-31';      -- <<< la fecha a validar (equivale a ANCLA = 20251231 y a FECHA_PARAM del notebook)

/* ---------- 1) El SELECT del INSERT (filas que cargaria SC_VENTAS para esa fecha) ---------- */
  SELECT CONVERT(CHAR(8),@ParamFecha,112) AS ANCLA
       ,CAST(SE.[FECHA_PRIMER_PAGO] AS DATE) AS [FECHA_PRIMER_PAGO]
     ,YEAR(SE.[FECHA_PRIMER_PAGO]) AS ANIO
     ,MONTH(SE.[FECHA_PRIMER_PAGO]) AS MES
     ,DAY(SE.[FECHA_PRIMER_PAGO]) AS DIA
     ,CUS.CUSTOMER_ID                AS PERFIL
     ,CO.OTHER_OFFICER              AS [CODIGO_AGENCIA_CLIENTE]
     ,CUS.ACCOUNT_OFFICER           AS [OFICIAL_CLIENTE]
       ,BAN.BANCA                     AS [BANCA_CLIENTE]
     ,SE.[NUMERO_CUENTA]            AS COD_PRODUCTO
     ,SE.[ENTIDAD2]                 AS CODIGO_AGENCIA_PRODUCTO
     ,STAGE2_ETL.[LibPrevia].[GetStringSplit](SE.[EMPLEADO],'-',2) AS OFICIAL_PRODUCTO
     ,DAOEJ.NAME                    AS BANCA_OFICIAL
     ,'SEGUROS'              AS PRODUCTO
     ,SE.[DESCRIPCION_PRODUCTO]     AS [SUBPRODUCTO]
     ,SE.[NUMERO_CERTIFICADO]       AS [COD_SUBPRODUCTO_2]
     ,SE.[DESCRIPCION_PLAN]         AS [SUBPRODUCTO_2]
     ,CASE WHEN SE.[MONEDA_POLIZA] = 'DOLAR' THEN 'USD' WHEN SE.[MONEDA_POLIZA] = 'LEMPIRA' THEN 'HNL' END AS MONEDA
     ,0                          AS MONTO_LPS
     ,0              AS MONTO_ORIGINAL
     ,0              AS SALDO_PROM_LPS
     ,0              AS SALDO_PROM_ORIG
     ,0              AS MONTO_DESEMBOLSO
     ,CASE WHEN SE.[DESC_ESTADO_CERT]  = 'Activo' then 'VIGENTE' ELSE 'CANCELADO' END AS [STATUS]
     ,STAGE2_ETL.[LibPrevia].[GetStringSplit](SE.[EMPLEADO],'-',1) AS CODIGO_EMPLEADO
     ,SE.[ENTIDAD2]                 AS [CODIGO_AGENCIA_ACTUAL_PRODUCTO]
     ,0              AS [FACTOR_CAMBIO]
     ,CASE WHEN STAGE2_ETL.LIBPREVIA.GETSTRINGSPLIT(SE.SUCURSAL,'-',1) = '0001' THEN STAGE2_ETL.LIBPREVIA.GETSTRINGSPLIT(SE.SUCURSAL,'-',2)
           WHEN STAGE2_ETL.LIBPREVIA.GETSTRINGSPLIT(SE.SUCURSAL,'-',1) = '6000' THEN STAGE2_ETL.LIBPREVIA.GETSTRINGSPLIT(SE.SUCURSAL,'-',2)
       WHEN M.PERFIL = '' THEN 'SIN ASIGNAR'
       WHEN M.PERFIL = NULL THEN 'SIN ASIGNAR'
       ELSE 'AGENCIA'
       END AS CANAL_ASESOR
     ,BAN.TARGET_ID
  FROM [YSERA].[HNBNK_SEGUROS].[HN_SC_SEGUROS]                  AS SE
   LEFT JOIN   [YSERA].[HNBNK_T24].[CUSTOMER_LEGAL_ID_MV]       AS LEG ON SE.[IDENTIFICACION] = LEG.[LEGAL_ID]
   LEFT JOIN   [YSERA].[HNBNK_T24].[CUSTOMER]              AS CUS ON LEG.[CUSTOMER_ID] = CUS.[CUSTOMER_ID]
   LEFT JOIN   [YSERA].[EROS].[V_DEPT_ACCT_OFFICER_DIMENSION]  AS DAOEJ ON CAST(LEFT(CUS.ACCOUNT_OFFICER,4)AS VARCHAR(4))+'00000000'  = daoej.DEPT_ACCT_OFFICER_ID    AND daoej.STATUS = 'A'
   LEFT JOIN   [MIS_BI].[MIS_BI].[SC_BANCA_PASIVOS]            AS BAN ON cus.[TARGET]  = BAN.TARGET_ID  AND BAN.CORRELATIVO = 1
   LEFT JOIN   [YSERA].[HNBNK_T24].[CUSTOMER_OTHER_OFFICER_MV]  AS CO  ON cus.CUSTOMER_ID = CO.CUSTOMER_ID AND CO.CORRELATIVO = 1
   LEFT JOIN  [MIS_BI].[MIS_BI].[MAESTRO_CONSOLIDADO]           AS M ON M.PERFIL = STAGE2_ETL.LIBPREVIA.GETSTRINGSPLIT(SE.EMPLEADO,'-',1)
  WHERE CONVERT(date,[FECHA_PRIMER_PAGO],111) BETWEEN (STAGE2_ETL.[LibPrevia].[GetPrimerDiaMes] (@paramfecha)) AND @paramfecha;


/* ---------- 2) Resumen para comparar con el notebook (mismo WHERE y mismos joins; solo agrupa) ----------
   El notebook (FECHA_PARAM = 2025-12-31, con la muestra de la vista) dio 954 polizas: 923 VIGENTE y 31 CANCELADO.
   Aqui la fuente es HN_SC_SEGUROS de Andromeda: si los numeros no coinciden, esa diferencia es lo que hay que investigar. */
SELECT
     COUNT(*)                                                         AS POLIZAS
    ,SUM(CASE WHEN SE.[DESC_ESTADO_CERT] = 'Activo' THEN 1 ELSE 0 END) AS VIGENTE
    ,SUM(CASE WHEN SE.[DESC_ESTADO_CERT] = 'Activo' THEN 0 ELSE 1 END) AS CANCELADO
    ,SUM(CASE WHEN SE.[MONEDA_POLIZA] = 'DOLAR' THEN 1 ELSE 0 END)     AS USD
    ,SUM(CASE WHEN SE.[MONEDA_POLIZA] = 'LEMPIRA' THEN 1 ELSE 0 END)   AS HNL
    ,SUM(CASE WHEN SE.[MONEDA_POLIZA] IS NULL THEN 1 ELSE 0 END)       AS SIN_MONEDA
    ,MIN(CAST(SE.[FECHA_PRIMER_PAGO] AS DATE))                       AS PRIMERA_FECHA
    ,MAX(CAST(SE.[FECHA_PRIMER_PAGO] AS DATE))                       AS ULTIMA_FECHA
  FROM [YSERA].[HNBNK_SEGUROS].[HN_SC_SEGUROS] AS SE
  WHERE CONVERT(date,[FECHA_PRIMER_PAGO],111) BETWEEN (STAGE2_ETL.[LibPrevia].[GetPrimerDiaMes] (@paramfecha)) AND @paramfecha;

/* Polizas por dia (para comparar con el notebook dia por dia) */
SELECT CAST(SE.[FECHA_PRIMER_PAGO] AS DATE) AS FECHA, COUNT(*) AS POLIZAS
  FROM [YSERA].[HNBNK_SEGUROS].[HN_SC_SEGUROS] AS SE
  WHERE CONVERT(date,[FECHA_PRIMER_PAGO],111) BETWEEN (STAGE2_ETL.[LibPrevia].[GetPrimerDiaMes] (@paramfecha)) AND @paramfecha
  GROUP BY CAST(SE.[FECHA_PRIMER_PAGO] AS DATE)
  ORDER BY FECHA;


/* ---------- 3) Lo que YA esta cargado en SC_VENTAS para esa ANCLA (estado al momento de la carga) ----------
   Solo se usan columnas que la query 2.1.1 ya lee de SC_VENTAS: ANCLA, PRODUCTO, STATUS y FECHA_APERTURA.
   Si no devuelve filas, esa ANCLA no existe en la tabla: mira cuales hay con la consulta 4. */
SELECT STATUS, COUNT(*) AS POLIZAS, MIN(FECHA_APERTURA) AS PRIMERA_FECHA, MAX(FECHA_APERTURA) AS ULTIMA_FECHA
  FROM [MIS_BI].[MIS_BI].[SC_VENTAS]
  WHERE ANCLA = CONVERT(CHAR(8), @ParamFecha, 112) AND PRODUCTO = 'SEGUROS'
  GROUP BY STATUS;

/* ---------- 4) Que ANCLA y que productos existen en SC_VENTAS ---------- */
SELECT ANCLA, PRODUCTO, STATUS, COUNT(*) AS FILAS
  FROM [MIS_BI].[MIS_BI].[SC_VENTAS]
  GROUP BY ANCLA, PRODUCTO, STATUS
  ORDER BY ANCLA DESC, PRODUCTO, STATUS;
