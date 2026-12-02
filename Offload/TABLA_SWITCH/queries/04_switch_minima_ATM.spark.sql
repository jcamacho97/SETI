-- SWITCH minima: solo las 10 columnas que consume "3- QUERY ATM.sql" (segunda consulta, YSERA.SWITCH.SWITCH)
-- Fuentes (esquema swt_hnd del Lakehouse): tm_c2_ptlfx (POS) UNION ALL tm_c2_tlfplus (terminales/ATM)
-- Spark SQL. Texto en todos los codigos para no perder ceros. Sin filtros: los de la consulta ATM
-- (capdate, status 0210, respcode 000/001, acqinst 8000) se aplican en el reporte, no en la tabla.
--
-- Columna        PTLFX                                   TLFPLUS                          Certeza
-- issinst        crdfiid                                 crd_fiid                         inferido (emisor)
-- acqinst        termfiid                                term_fiid                        inferido (adquirente)
-- acc_termid     termid                                  term_id                          inferido
-- status         typ (4 digitos)                         typ (4 digitos)                  directo
-- capdate        autposdate                              postyy+postmm+postdd             HIPOTESIS (fecha de posteo)
-- prcode         t_cde+tran_t+t_from+tran_c              t_cde+t_from+t_to                POS: cuadra 20/20 con la referencia;
--                                                                                         ATM: cuadra con los codigos de la consulta (101100, 100100...)
-- respcode       respbyte1+respbyte2                     resp_byte1+resp_byte2            '0'+'01' -> '001'
-- txnamt         ttran_amt / 100                         ttran_amt / 100                  HIPOTESIS (2 decimales)
-- acceptorname   crdaccptid                              crd_accpt                        inferido
-- acc_ident      primeros 22 de termnamelo               term_owner                       POS: patron de la referencia; ATM: da BANRED/FICORED/CREDOMATIC

CREATE OR REPLACE TEMP VIEW switch_min_atm AS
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
FROM swt_hnd.tm_c2_ptlfx
UNION ALL
SELECT
  trim(crd_fiid),
  trim(term_fiid),
  term_id,
  lpad(trim(typ), 4, '0'),
  concat(trim(postyy), trim(postmm), trim(postdd)),
  concat(trim(t_cde), trim(t_from), trim(t_to)),
  concat(trim(resp_byte1), trim(resp_byte2)),
  try_cast(trim(ttran_amt) AS DECIMAL(24,6)) / 100,
  crd_accpt,
  term_owner
FROM swt_hnd.tm_c2_tlfplus;

-- Para materializarla (ajustar el esquema destino: swt_hnd contiene shortcuts y puede ser de solo lectura):
-- CREATE OR REPLACE TABLE <esquema>.ysera_switch_switch_min USING DELTA AS SELECT * FROM switch_min_atm;

-- Revision rapida: filas por rama y por filtros de la consulta ATM
SELECT acqinst, status, respcode, COUNT(*) AS filas, SUM(txnamt) AS monto
FROM switch_min_atm
WHERE capdate BETWEEN '260201' AND '260228'
  AND status = '0210'
  AND respcode IN ('001', '000')
  AND acqinst = '8000'
GROUP BY acqinst, status, respcode;
