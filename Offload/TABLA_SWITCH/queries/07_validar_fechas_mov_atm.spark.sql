-- 1. Año y mes que trae MOV_ATM_HND (la fila con año NULL son los capdate que no se pudieron convertir)
SELECT
  year(FECHA)                    AS anio,
  month(FECHA)                   AS mes,
  COUNT(DISTINCT FECHA)          AS dias_con_datos,
  MIN(FECHA)                     AS primera_fecha,
  MAX(FECHA)                     AS ultima_fecha,
  SUM(CANTIDAD)                  AS transacciones,
  SUM(MONTO)                     AS monto
FROM CAN_OFF_MOV_ATM.MOV_ATM_HND
GROUP BY year(FECHA), month(FECHA)
ORDER BY anio, mes;

-- 2. Cuadre contra SWITCH_HND: las transacciones de cada mes deben ser iguales en ambas tablas
WITH origen AS (
  SELECT
    CASE WHEN trim(capdate) RLIKE '^[0-9]{6}$' THEN substring(trim(capdate), 1, 4) END AS yymm,
    COUNT(*) AS filas_switch
  FROM CAN_OFF_MOV_ATM.SWITCH_HND
  WHERE status = '0210' AND respcode IN ('001', '000') AND acqinst = '8000'
  GROUP BY 1
),
reporte AS (
  SELECT date_format(FECHA, 'yyMM') AS yymm, SUM(CANTIDAD) AS filas_reporte
  FROM CAN_OFF_MOV_ATM.MOV_ATM_HND
  GROUP BY 1
)
SELECT
  COALESCE(o.yymm, r.yymm)                     AS yymm,
  o.filas_switch,
  r.filas_reporte,
  CASE WHEN o.filas_switch = r.filas_reporte THEN 'OK' ELSE 'NO COINCIDE' END AS estado
FROM origen o
FULL OUTER JOIN reporte r ON o.yymm = r.yymm
ORDER BY yymm;

-- 3. Fechas fuera de lo esperado (futuras o anteriores a 2020)
SELECT FECHA, SUM(CANTIDAD) AS transacciones
FROM CAN_OFF_MOV_ATM.MOV_ATM_HND
WHERE FECHA > current_date() OR FECHA < DATE'2020-01-01'
GROUP BY FECHA
ORDER BY FECHA;

-- 4. Tipo de la columna FECHA (debe decir date)
DESCRIBE CAN_OFF_MOV_ATM.MOV_ATM_HND;
