-- CREATE de las tablas del reporte ATM (Spark SQL, Fabric)
-- Ejecutar en un notebook con lh_canales_offload_silver_dev como lakehouse PREDETERMINADO
-- (alli quedan las tablas) y lh_canales_offload_bronze_dev agregado (de alli se lee swt_hnd).
-- Requiere un lakehouse con esquemas habilitados.

-- 1. Esquema
CREATE SCHEMA IF NOT EXISTS CAN_OFF_MOV_ATM;

-- 2. SWITCH_HND (10 columnas) --------------------------------------------------------------
-- 2a. Solo la estructura (vacia)
CREATE TABLE IF NOT EXISTS CAN_OFF_MOV_ATM.SWITCH_HND (
  issinst       STRING,
  acqinst       STRING,
  acc_termid    STRING,
  status        STRING,
  capdate       STRING,
  prcode        STRING,
  respcode      STRING,
  txnamt        DECIMAL(24,6),
  acceptorname  STRING,
  acc_ident     STRING
) USING DELTA;

-- 2b. Estructura + datos (reemplaza la tabla completa; es lo que hace nb_switch_minima_ATM.py)
CREATE OR REPLACE TABLE CAN_OFF_MOV_ATM.SWITCH_HND USING DELTA AS
SELECT
  trim(crdfiid)                                                   AS issinst,
  trim(termfiid)                                                  AS acqinst,
  termid                                                          AS acc_termid,
  lpad(trim(typ), 4, '0')                                         AS status,
  trim(autposdate)                                                AS capdate,
  concat(trim(t_cde), trim(tran_t), trim(t_from), trim(tran_c))   AS prcode,
  concat(trim(respbyte1), trim(respbyte2))                        AS respcode,
  try_cast(trim(ttran_amt) AS DECIMAL(24,6)) / 100                AS txnamt,
  crdaccptid                                                      AS acceptorname,
  substring(termnamelo, 1, 22)                                    AS acc_ident
FROM lh_canales_offload_bronze_dev.swt_hnd.tm_c2_ptlfx
UNION ALL
SELECT
  trim(crd_fiid), trim(term_fiid), term_id, lpad(trim(typ), 4, '0'),
  concat(trim(postyy), trim(postmm), trim(postdd)),
  concat(trim(t_cde), trim(t_from), trim(t_to)),
  concat(trim(resp_byte1), trim(resp_byte2)),
  try_cast(trim(ttran_amt) AS DECIMAL(24,6)) / 100,
  crd_accpt, term_owner
FROM lh_canales_offload_bronze_dev.swt_hnd.tm_c2_tlfplus;

-- 3. MOV_ATM_HND (resultado del reporte; lo escribe nb_reporte_atm.py) -----------------------------
CREATE TABLE IF NOT EXISTS CAN_OFF_MOV_ATM.MOV_ATM_HND (
  FECHA          DATE,
  EMISOR         STRING,
  ACCEPTORNAME   STRING,
  CAJERO         STRING,
  RED            STRING,
  TRANSACCIONES  STRING,
  CANTIDAD       BIGINT,
  MONTO          DECIMAL(28,0)      -- con MONTO_COMO_NUMERIC = False el notebook produce DECIMAL(34,6)
) USING DELTA;

-- 4. Comprobacion
SELECT 'SWITCH_HND' AS tabla, COUNT(*) AS filas FROM CAN_OFF_MOV_ATM.SWITCH_HND
UNION ALL
SELECT 'MOV_ATM_HND', COUNT(*) FROM CAN_OFF_MOV_ATM.MOV_ATM_HND;
