-- Ejecutar DESPUES de 01, en la misma sesion Spark de Fabric.
-- Son consultas de diagnostico; no publican tablas ni muestran PAN/cuentas.

-- Debe ser la suma de ambas fuentes, si no cambian durante la lectura.
SELECT 'tm_c2_ptlfx' AS origen, count(*) AS filas FROM swt_hnd.tm_c2_ptlfx
UNION ALL
SELECT 'tm_c2_tlfplus', count(*) FROM swt_hnd.tm_c2_tlfplus
UNION ALL
SELECT 'candidata', count(*) FROM ysera_switch_switch_candidata;

-- Conciliar por moneda: no sumar indiscriminadamente lempiras y dolares.
SELECT terminal, capdate, status, respcode, cur_tran,
       count(*) AS cantidad, sum(txnamt) AS monto_candidato
FROM ysera_switch_switch_candidata
GROUP BY terminal, capdate, status, respcode, cur_tran
ORDER BY terminal, capdate, status, respcode, cur_tran;

-- Debe dar cero en las muestras. Una regla de negocio puede requerir otro formato.
SELECT
    sum(CASE WHEN status IS NULL OR status NOT RLIKE '^[0-9]{4}$' THEN 1 ELSE 0 END) AS status_invalido,
    sum(CASE WHEN respcode IS NULL OR respcode NOT RLIKE '^[0-9]{3}$' THEN 1 ELSE 0 END) AS respcode_invalido,
    sum(CASE WHEN prcode IS NULL OR prcode NOT RLIKE '^[0-9]{6}$' THEN 1 ELSE 0 END) AS prcode_invalido,
    sum(CASE WHEN capdate IS NULL OR capdate NOT RLIKE '^[0-9]{6}$' THEN 1 ELSE 0 END) AS capdate_formato_invalido,
    sum(CASE WHEN txnamt IS NULL THEN 1 ELSE 0 END) AS txnamt_nulo
FROM ysera_switch_switch_candidata;

-- Estos cuatro campos siguen sin regla de reconstruccion.
SELECT terminal, count(*) AS filas,
       sum(CASE WHEN datein IS NULL THEN 1 ELSE 0 END) AS datein_sin_regla,
       sum(CASE WHEN timein IS NULL THEN 1 ELSE 0 END) AS timein_sin_regla,
       sum(CASE WHEN curn_cdb IS NULL THEN 1 ELSE 0 END) AS curn_cdb_sin_regla,
       sum(CASE WHEN cdbamt IS NULL THEN 1 ELSE 0 END) AS cdbamt_sin_regla
FROM ysera_switch_switch_candidata
GROUP BY terminal;

-- La muestra contiene seq_num repetido. Esto NO autoriza a eliminar registros.
SELECT count(*) AS grupos_seq_num_repetidos
FROM (
    SELECT seq_num FROM swt_hnd.tm_c2_tlfplus
    GROUP BY seq_num HAVING count(*) > 1
) d;

-- Perfil para validar la etiqueta ATM asignada provisionalmente a esta rama.
SELECT term_typ, term_fiid, count(*) AS cantidad
FROM swt_hnd.tm_c2_tlfplus
GROUP BY term_typ, term_fiid
ORDER BY term_typ, term_fiid;
