-- Validar acc_termid / CAJERO en las filas que entran al reporte ATM (Spark SQL, solo lectura)
-- Ejecutar en un notebook con lh_canales_offload_silver_dev como lakehouse predeterminado
-- y lh_canales_offload_bronze_dev agregado.

-- 1. Largo de acc_termid en las filas del reporte, y cuántas dejan CAJERO vacío
SELECT
  length(acc_termid)                                         AS largo,
  COUNT(*)                                                   AS filas,
  SUM(CASE WHEN trim(substring(acc_termid, 6, 3)) = '' THEN 1 ELSE 0 END) AS cajero_vacio,
  MIN(acc_termid)                                            AS ejemplo_min,
  MAX(acc_termid)                                            AS ejemplo_max
FROM CAN_OFF_MOV_ATM.SWITCH_HND
WHERE status = '0210' AND respcode IN ('001', '000') AND acqinst = '8000'
GROUP BY length(acc_termid)
ORDER BY filas DESC;

-- 2. Ejemplos de cada largo, con el CAJERO que resulta
SELECT length(acc_termid) AS largo, acc_termid, substring(acc_termid, 6, 3) AS cajero, acc_ident, COUNT(*) AS filas
FROM CAN_OFF_MOV_ATM.SWITCH_HND
WHERE status = '0210' AND respcode IN ('001', '000') AND acqinst = '8000'
GROUP BY length(acc_termid), acc_termid, substring(acc_termid, 6, 3), acc_ident
ORDER BY largo, filas DESC
LIMIT 60;

-- 3. Los mismos datos en la fuente de cajeros (tlfplus): term_id
SELECT length(trim(term_id)) AS largo, COUNT(*) AS filas, MIN(term_id) AS ejemplo_min, MAX(term_id) AS ejemplo_max
FROM lh_canales_offload_bronze_dev.swt_hnd.tm_c2_tlfplus
WHERE trim(term_fiid) = '8000'
GROUP BY length(trim(term_id))
ORDER BY filas DESC;

-- 4. Fuente POS (ptlfx): qué columna parece el identificador de terminal de 8 dígitos
--    (en la referencia histórica de la SWITCH, acc_termid de POS es un número de 8 dígitos, p. ej. 32264950)
SELECT termid, rtl_termid, termnamelo, termownern, crdaccptid, COUNT(*) AS filas
FROM lh_canales_offload_bronze_dev.swt_hnd.tm_c2_ptlfx
WHERE trim(termfiid) = '8000'
GROUP BY termid, rtl_termid, termnamelo, termownern, crdaccptid
ORDER BY filas DESC
LIMIT 30;
