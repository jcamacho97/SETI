-- =====================================================================================================
-- QUE FECHAS TRAEN LOS DATOS EN FABRIC (Spark SQL).  Solo lee. Pegar cada bloque en una celda de un notebook de Fabric.
-- Sirve para decirle a Kurt de que fecha pedir la muestra: la fecha sale de los datos, no esta escrita a mano.
-- Lakehouse predeterminado del notebook: el BRONZE (t24_hnd).
-- =====================================================================================================


-- CELDA 1: SEGUROS / SC_VENTAS  ->  ANCLA sugerida y cuantas polizas tiene esa ventana
-- Regla: si la ultima fecha con datos es el ultimo dia de su mes, esa es la ANCLA; si no, la ANCLA es el ultimo dia del MES ANTERIOR
-- (el mes de la ultima fecha esta incompleto). La ventana de SC_VENTAS es del dia 1 del mes de la ANCLA hasta la ANCLA.
WITH f AS (
  SELECT to_date(substring(cast(fechaprimerpago AS STRING), 1, 10), 'yyyy-MM-dd') AS d
  FROM lh_canales_offload_silver_dev.inx_hnd.vw_movs_banco_inxxu
  WHERE fechaprimerpago IS NOT NULL
),
r AS (SELECT min(d) AS primera_fecha, max(d) AS ultima_fecha FROM f),
a AS (
  SELECT primera_fecha, ultima_fecha,
         CASE WHEN ultima_fecha = last_day(ultima_fecha) THEN ultima_fecha
              ELSE date_sub(trunc(ultima_fecha, 'MM'), 1) END AS ancla
  FROM r
)
SELECT a.primera_fecha,
       a.ultima_fecha,
       a.ancla                                  AS ancla_sugerida,
       date_format(a.ancla, 'yyyyMMdd')         AS ancla_para_kurt,
       trunc(a.ancla, 'MM')                     AS ventana_desde,
       (SELECT count(*) FROM f WHERE f.d BETWEEN trunc(a.ancla, 'MM') AND a.ancla) AS polizas_en_la_ventana
FROM a;


-- CELDA 2: SEGUROS  ->  polizas por mes (ultimos 6) y por dia (ultimos 12 con datos): para ver si el ultimo dia/mes viene incompleto
SELECT date_format(d, 'yyyy-MM') AS mes, count(*) AS polizas
FROM (SELECT to_date(substring(cast(fechaprimerpago AS STRING), 1, 10), 'yyyy-MM-dd') AS d
      FROM lh_canales_offload_silver_dev.inx_hnd.vw_movs_banco_inxxu WHERE fechaprimerpago IS NOT NULL)
GROUP BY 1 ORDER BY 1 DESC LIMIT 6;

SELECT d AS dia, count(*) AS polizas
FROM (SELECT to_date(substring(cast(fechaprimerpago AS STRING), 1, 10), 'yyyy-MM-dd') AS d
      FROM lh_canales_offload_silver_dev.inx_hnd.vw_movs_banco_inxxu WHERE fechaprimerpago IS NOT NULL)
GROUP BY 1 ORDER BY 1 DESC LIMIT 12;


-- CELDA 3: TXNS CAJA  ->  rango y conteo por dia de TELLER y de FUNDS_TRANSFER (date_time llega en dos formatos: yyMMddHHmm y yyyy-MM-dd HH:mm:ss...)
-- Para los scripts 01 a 04 la fecha a pedir es un rango que este en AMBAS tablas.
WITH t AS (
  SELECT 'TELLER' AS tabla,
         CASE WHEN length(date_time) = 10 THEN to_timestamp(date_time, 'yyMMddHHmm')
              ELSE to_timestamp(substring(date_time, 1, 19), 'yyyy-MM-dd HH:mm:ss') END AS fh
  FROM t24_hnd.teller
  UNION ALL
  SELECT 'FUNDS_TRANSFER',
         CASE WHEN length(date_time) = 10 THEN to_timestamp(date_time, 'yyMMddHHmm')
              ELSE to_timestamp(substring(date_time, 1, 19), 'yyyy-MM-dd HH:mm:ss') END
  FROM t24_hnd.funds_transfer
)
SELECT tabla, count(*) AS filas, count(fh) AS con_fecha_valida,
       min(fh) AS primera_fecha, max(fh) AS ultima_fecha
FROM t GROUP BY tabla ORDER BY tabla;

-- Filas por dia de cada tabla (para ver los dias que tienen las dos y si el primero o el ultimo viene incompleto)
WITH t AS (
  SELECT 'TELLER' AS tabla,
         CASE WHEN length(date_time) = 10 THEN to_timestamp(date_time, 'yyMMddHHmm')
              ELSE to_timestamp(substring(date_time, 1, 19), 'yyyy-MM-dd HH:mm:ss') END AS fh
  FROM t24_hnd.teller
  UNION ALL
  SELECT 'FUNDS_TRANSFER',
         CASE WHEN length(date_time) = 10 THEN to_timestamp(date_time, 'yyMMddHHmm')
              ELSE to_timestamp(substring(date_time, 1, 19), 'yyyy-MM-dd HH:mm:ss') END
  FROM t24_hnd.funds_transfer
)
SELECT to_date(fh) AS dia,
       sum(CASE WHEN tabla = 'TELLER' THEN 1 ELSE 0 END)         AS teller,
       sum(CASE WHEN tabla = 'FUNDS_TRANSFER' THEN 1 ELSE 0 END) AS funds_transfer,
       min(CASE WHEN tabla = 'TELLER' THEN fh END)               AS teller_primera_hora,
       max(CASE WHEN tabla = 'TELLER' THEN fh END)               AS teller_ultima_hora
FROM t
WHERE fh IS NOT NULL AND fh >= date_sub(current_date(), 400)
GROUP BY to_date(fh)
HAVING sum(CASE WHEN tabla = 'TELLER' THEN 1 ELSE 0 END) > 0
ORDER BY dia;
