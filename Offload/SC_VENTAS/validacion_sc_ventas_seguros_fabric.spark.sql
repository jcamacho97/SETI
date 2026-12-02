-- =====================================================================================================
-- VALIDACION de SC_VENTAS (rama SEGUROS) EN FABRIC (Spark SQL). Equivalente del SELECT del INSERT de SC_VENTAS.SQL.
-- Pegar cada bloque "-- CELDA n" en una celda de un notebook de Fabric (Spark SQL). Solo lee; no escribe tablas.
-- Lakehouse predeterminado del notebook: el BRONZE (t24_hnd).  Para cambiar la fecha: una sola linea, en la CELDA 1.
-- =====================================================================================================

-- CELDA 0 (opcional): comprueba si dept_acct_officer tiene la columna status. El original filtra DAOEJ.STATUS = 'A'.
-- Si NO aparece "status", borra la condicion "AND DAOEJ.status = 'A'" de la CELDA 1.
DESCRIBE TABLE t24_hnd.dept_acct_officer;


-- CELDA 1: las filas que cargaria SC_VENTAS (SEGUROS) para la fecha. Cambia la fecha en la linea "p".
CREATE OR REPLACE TEMPORARY VIEW sc_ventas_seguros AS
WITH p AS (SELECT DATE'2025-12-31' AS f),                       -- <<< fecha a validar (@ParamFecha / ANCLA / FECHA_PARAM)
seg AS (
  SELECT *, to_date(substring(cast(fechaprimerpago AS STRING), 1, 10), 'yyyy-MM-dd') AS f_pago
  FROM lh_canales_offload_silver_dev.inx_hnd.vw_movs_banco_inxxu
)
SELECT
   date_format(p.f, 'yyyyMMdd')                                        AS ANCLA,
   SE.f_pago                                                           AS FECHA_APERTURA,
   year(SE.f_pago)                                                     AS ANIO,
   month(SE.f_pago)                                                    AS MES,
   day(SE.f_pago)                                                      AS DIA,
   CUS.customer_id                                                     AS PERFIL,
   CO.other_officer                                                    AS CODIGO_AGENCIA_CLIENTE,
   CUS.account_officer                                                 AS OFICIAL_CLIENTE,
   BAN.banca                                                           AS BANCA_CLIENTE,
   SE.numerocuenta                                                     AS COD_PRODUCTO,
   SE.entidad2                                                         AS CODIGO_AGENCIA_PRODUCTO,
   split(SE.empleado, '-')[1]                                          AS OFICIAL_PRODUCTO,          -- GetStringSplit(EMPLEADO,'-',2)
   DAOEJ.name                                                          AS BANCA_OFICIAL,
   'SEGUROS'                                                           AS PRODUCTO,
   SE.descripcionproducto                                              AS SUBPRODUCTO,
   SE.numerocertificado                                                AS COD_SUBPRODUCTO_2,
   SE.descripcionplan                                                  AS SUBPRODUCTO_2,
   CASE WHEN upper(rtrim(SE.monedapoliza)) = 'DOLAR' THEN 'USD'
        WHEN upper(rtrim(SE.monedapoliza)) = 'LEMPIRA' THEN 'HNL' END  AS MONEDA,
   0 AS MONTO_LPS, 0 AS MONTO_ORIGINAL, 0 AS SALDO_PROMEDIO_LPS, 0 AS SALDO_PROMEDIO_ORIGINAL, 0 AS MONTO_DESEMBOLSO,
   CASE WHEN SE.descriestadocert = 'Activo' THEN 'VIGENTE' ELSE 'CANCELADO' END AS STATUS,
   split(SE.empleado, '-')[0]                                          AS CODIGO_EMPLEADO,           -- GetStringSplit(EMPLEADO,'-',1)
   SE.entidad2                                                         AS CODIGO_AGENCIA_ACTUAL_PRODUCTO,
   0                                                                   AS FACTOR_CAMBIO,
   CASE WHEN rtrim(split(SE.sucursal, '-')[0]) = '0001' THEN split(SE.sucursal, '-')[1]
        WHEN rtrim(split(SE.sucursal, '-')[0]) = '6000' THEN split(SE.sucursal, '-')[1]
        WHEN M.CODIGOEMPLEADO = '' THEN 'SIN ASIGNAR'
        ELSE 'AGENCIA' END                                             AS CANAL_ASESOR,              -- el original tambien tiene WHEN M.PERFIL = NULL, que nunca se cumple
   BAN.target_id                                                       AS TARGET_ID
FROM seg AS SE
CROSS JOIN p
LEFT JOIN t24_hnd.customer_legal_id_mv AS LEG ON upper(trim(SE.numeroidentificacion)) = upper(trim(LEG.legal_id))
LEFT JOIN t24_hnd.customer AS CUS ON upper(trim(LEG.customer_id)) = upper(trim(CUS.customer_id))
LEFT JOIN t24_hnd.dept_acct_officer AS DAOEJ
       ON concat(substring(cast(CUS.account_officer AS STRING), 1, 4), '00000000') = DAOEJ.dept_acct_officer_id
      AND DAOEJ.status = 'A'                                                                          -- ver CELDA 0
LEFT JOIN TXNS_CAJA_HND.sc_banca_pasivos AS BAN                                                       -- la que arma nb_sc_banca_pasivos (usa tu DESTINO_ESQUEMA)
       ON upper(trim(CUS.target)) = upper(trim(BAN.target_id)) AND cast(BAN.correlativo AS INT) = 1   -- el original une CORRELATIVO = 1
LEFT JOIN t24_hnd.customer_other_officer_mv AS CO
       ON upper(trim(CUS.customer_id)) = upper(trim(CO.customer_id)) AND cast(CO.multivalue AS INT) = 1
LEFT JOIN lh_canales_offload_silver_dev.ARCHIVOS_KNIME.maestro_consolidado AS M
       ON upper(trim(M.CODIGOEMPLEADO)) = upper(trim(split(SE.empleado, '-')[0]))
WHERE SE.f_pago BETWEEN trunc(p.f, 'MM') AND p.f;


-- CELDA 2: resumen para comparar con la muestra que de Kurt (conteos)
SELECT
   count(*)                                              AS FILAS,
   count(DISTINCT COD_PRODUCTO, COD_SUBPRODUCTO_2)       AS POLIZAS_DISTINTAS,
   sum(CASE WHEN STATUS = 'VIGENTE' THEN 1 ELSE 0 END)   AS VIGENTE,
   sum(CASE WHEN STATUS = 'CANCELADO' THEN 1 ELSE 0 END) AS CANCELADO,
   sum(CASE WHEN MONEDA = 'USD' THEN 1 ELSE 0 END)       AS USD,
   sum(CASE WHEN MONEDA = 'HNL' THEN 1 ELSE 0 END)       AS HNL,
   sum(CASE WHEN MONEDA IS NULL THEN 1 ELSE 0 END)       AS SIN_MONEDA,
   sum(CASE WHEN PERFIL IS NULL THEN 1 ELSE 0 END)       AS SIN_CLIENTE,
   sum(CASE WHEN BANCA_CLIENTE IS NULL THEN 1 ELSE 0 END) AS SIN_BANCA_CLIENTE,
   min(FECHA_APERTURA)                                   AS PRIMERA_FECHA,
   max(FECHA_APERTURA)                                   AS ULTIMA_FECHA
FROM sc_ventas_seguros;


-- CELDA 3: polizas por dia
SELECT FECHA_APERTURA, count(*) AS POLIZAS, sum(CASE WHEN STATUS = 'VIGENTE' THEN 1 ELSE 0 END) AS VIGENTE
FROM sc_ventas_seguros
GROUP BY FECHA_APERTURA
ORDER BY FECHA_APERTURA;


-- CELDA 4: ¿algun cruce multiplica filas? (polizas en la vista para la ventana frente a filas del resultado)
SELECT
   (SELECT count(*) FROM lh_canales_offload_silver_dev.inx_hnd.vw_movs_banco_inxxu v
     WHERE to_date(substring(cast(v.fechaprimerpago AS STRING), 1, 10), 'yyyy-MM-dd')
           BETWEEN trunc(DATE'2025-12-31', 'MM') AND DATE'2025-12-31')    AS POLIZAS_EN_LA_VISTA,    -- <<< misma fecha que en la CELDA 1
   (SELECT count(*) FROM sc_ventas_seguros)                               AS FILAS_DEL_RESULTADO;
-- Si FILAS_DEL_RESULTADO es mayor, algun cruce (cliente, oficial, banca, agencia o maestro) trae varias filas por poliza.
-- El original SQL tampoco las eliminaba; el notebook nb_sc_ventas las deduplica (DEDUPLICAR = True).


-- CELDA 5: muestra de filas
SELECT * FROM sc_ventas_seguros LIMIT 50;
