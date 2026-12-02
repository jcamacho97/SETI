-- Reconstruccion CANDIDATA a partir de los tres CSV, sesion 2026-10-27.
-- Ejecutar en una celda %%sql de un notebook Spark de Fabric con el Lakehouse adjunto.
-- No es T-SQL del endpoint SQL. No escribe ni reemplaza una tabla persistente.
-- Resultado: vista temporal de 67 columnas, en el orden del CSV historico.
-- Leer RECONSTRUCCION_SWITCH.md: no hay transacciones coincidentes entre muestras.
-- PENDIENTES: capdate, escala de importes, terminal, fecha_carga y reglas historicas.
-- datein/timein y curn_cdb quedan NULL: no existe una regla demostrable en los CSV.
-- Se conservan todos los registros; los filtros del reporte ATM NO son de construccion.

CREATE OR REPLACE TEMP VIEW ysera_switch_switch_candidata AS
WITH pos AS (
    SELECT
        trim(cast(rec_typ AS STRING)) AS rec_typ,
        trim(cast(crdfiid AS STRING)) AS issinst,
        trim(cast(crdpan AS STRING)) AS pan,
        trim(cast(termfiid AS STRING)) AS acqinst,
        trim(cast(termid AS STRING)) AS acc_termid,
        lpad(trim(cast(typ AS STRING)), 4, '0') AS status,
        trim(cast(rte_stat AS STRING)) AS rte_stat,
        cast(NULL AS STRING) AS datein, -- No confundir aut_enttim con YYMMDD.
        cast(NULL AS STRING) AS timein, -- Requiere decodificar reloj de origen.
        lpad(trim(cast(autposdate AS STRING)), 6, '0') AS capdate, -- HIPOTESIS.
        concat(lpad(trim(cast(trandatyy AS STRING)), 2, '0'),
               lpad(trim(cast(trandatmm AS STRING)), 2, '0'),
               lpad(trim(cast(trandatdd AS STRING)), 2, '0')) AS transdate,
        trim(cast(seqnum AS STRING)) AS refnun,
        lpad(trim(cast(autacqinst AS STRING)), 11, '0') AS iso_acqinst,
        lpad(trim(cast(autrcvinst AS STRING)), 11, '0') AS iso_reqinst,
        concat(lpad(trim(cast(t_cde AS STRING)), 2, '0'),
               trim(cast(tran_t AS STRING)),
               lpad(trim(cast(t_from AS STRING)), 2, '0'),
               trim(cast(tran_c AS STRING))) AS prcode,
        lpad(trim(cast(t_cde AS STRING)), 2, '0') AS t_cde,
        trim(cast(tran_t AS STRING)) AS tran_t,
        lpad(trim(cast(t_from AS STRING)), 2, '0') AS t_from,
        trim(cast(tran_c AS STRING)) AS tran_c,
        cast(NULL AS STRING) AS t_to,
        nullif(trim(cast(from_acct AS STRING)), '') AS acctid1,
        concat(trim(cast(respbyte1 AS STRING)),
               lpad(trim(cast(respbyte2 AS STRING)), 2, '0')) AS respcode,
        trim(cast(amt2 AS STRING)) AS amt_2,
        trim(cast(autaprvcde AS STRING)) AS auth_id,
        substring(cast(termnamelo AS STRING), 1, 22) AS acc_ident, -- Inferido.
        trim(cast(autttycity AS STRING)) AS terminal_city,
        trim(cast(autttypais AS STRING)) AS terminal_country,
        trim(cast(termnamelo AS STRING)) AS terminal_location,
        trim(cast(rtl_ln AS STRING)) AS rtl_ln,
        trim(cast(termln AS STRING)) AS termln,
        trim(cast(aut_origin AS STRING)) AS aut_origin,
        trim(cast(aut_respon AS STRING)) AS aut_respon,
        trim(cast(retlsiccde AS STRING)) AS merchant,
        trim(cast(aut_orig AS STRING)) AS aut_orig,
        trim(cast(aut_dest AS STRING)) AS aut_dest,
        trim(cast(aut_crdtyp AS STRING)) AS aut_crdtyp,
        trim(cast(respbyte1 AS STRING)) AS respbyte1,
        trim(cast(aut_expdat AS STRING)) AS expdate,
        trim(cast(autrvrlcde AS STRING)) AS reavreason, -- Inferido.
        trim(cast(autchrgbck AS STRING)) AS autchrgbck,
        trim(cast(autentrmde AS STRING)) AS pos_entry_mode,
        cast(NULL AS STRING) AS crd_ln, -- Rama POS: NULL en las 20 filas historicas.
        trim(cast(aut_origin AS STRING)) AS originator,
        cast(NULL AS STRING) AS responder,
        cast(NULL AS STRING) AS acctid2,
        cast(NULL AS STRING) AS amt_3,
        cast(NULL AS STRING) AS resp_byte1,
        cast(NULL AS STRING) AS auth_conv,
        cast(NULL AS STRING) AS setl_crncy,
        cast(NULL AS STRING) AS revreason,
        cast(NULL AS STRING) AS pin_ofst,
        cast(NULL AS STRING) AS curn_cdb, -- No equivale siempre a tbill_crncy.
        cast(NULL AS DECIMAL(24,6)) AS cdbamt, -- Regla de moneda/conversion pendiente.
        'POS' AS terminal,
        date_format(cast(ingest_date AS DATE), 'yyyyMMdd') AS fecha_carga, -- HIPOTESIS.
        cast(cast(tbill_amt AS DECIMAL(24,6)) / 100 AS DECIMAL(24,6)) AS tbill_amt,
        nullif(trim(cast(tbill_crncy AS STRING)), '') AS tbill_crncy,
        cast(cast(tsetl_amt AS DECIMAL(24,6)) / 100 AS DECIMAL(24,6)) AS tsetl_amt,
        nullif(trim(cast(tsetl_crncy AS STRING)), '') AS tsetl_crncy,
        cast(cast(ttran_amt AS DECIMAL(24,6)) / 100 AS DECIMAL(24,6)) AS txnamt,
        trim(cast(tcrncy_cde AS STRING)) AS cur_tran,
        trim(cast(crdaccptid AS STRING)) AS acceptorname,
        nullif(trim(cast(payee AS STRING)), '') AS PAYEE,
        nullif(trim(cast(trace AS STRING)), '') AS TRACE,
        nullif(trim(cast(prtl_auth_ind AS STRING)), '') AS PRTL_AUTH_IND,
        cast(NULL AS STRING) AS tlfcomi,
        cast(NULL AS STRING) AS dateread
    FROM swt_hnd.tm_c2_ptlfx
), terminales AS (
    SELECT
        trim(cast(rec_typ AS STRING)) AS rec_typ,
        trim(cast(crd_fiid AS STRING)) AS issinst,
        trim(cast(crd_pan AS STRING)) AS pan,
        trim(cast(term_fiid AS STRING)) AS acqinst,
        trim(cast(term_id AS STRING)) AS acc_termid,
        lpad(trim(cast(typ AS STRING)), 4, '0') AS status,
        trim(cast(rte_stat AS STRING)) AS rte_stat,
        cast(NULL AS STRING) AS datein,
        cast(NULL AS STRING) AS timein,
        concat(lpad(trim(cast(postyy AS STRING)), 2, '0'),
               lpad(trim(cast(postmm AS STRING)), 2, '0'),
               lpad(trim(cast(postdd AS STRING)), 2, '0')) AS capdate, -- HIPOTESIS.
        concat(lpad(trim(cast(tranyy AS STRING)), 2, '0'),
               lpad(trim(cast(tranmm AS STRING)), 2, '0'),
               lpad(trim(cast(trandd AS STRING)), 2, '0')) AS transdate,
        trim(cast(seq_num AS STRING)) AS refnun,
        lpad(trim(cast(acq_id_num AS STRING)), 11, '0') AS iso_acqinst,
        lpad(trim(cast(rcv_id_num AS STRING)), 11, '0') AS iso_reqinst,
        concat(lpad(trim(cast(t_cde AS STRING)), 2, '0'),
               lpad(trim(cast(t_from AS STRING)), 2, '0'),
               lpad(trim(cast(t_to AS STRING)), 2, '0')) AS prcode,
        lpad(trim(cast(t_cde AS STRING)), 2, '0') AS t_cde,
        cast(NULL AS STRING) AS tran_t,
        lpad(trim(cast(t_from AS STRING)), 2, '0') AS t_from,
        cast(NULL AS STRING) AS tran_c,
        lpad(trim(cast(t_to AS STRING)), 2, '0') AS t_to,
        nullif(trim(cast(from_acct AS STRING)), '') AS acctid1,
        concat(trim(cast(resp_byte1 AS STRING)),
               lpad(trim(cast(resp_byte2 AS STRING)), 2, '0')) AS respcode,
        trim(cast(amt_2 AS STRING)) AS amt_2,
        trim(cast(auth_resp AS STRING)) AS auth_id,
        trim(cast(term_owner AS STRING)) AS acc_ident, -- Candidato para RED en Q3.
        trim(cast(term_city AS STRING)) AS terminal_city,
        trim(cast(term_cntry AS STRING)) AS terminal_country,
        trim(cast(term_name AS STRING)) AS terminal_location,
        cast(NULL AS STRING) AS rtl_ln,
        trim(cast(term_ln AS STRING)) AS termln,
        cast(NULL AS STRING) AS aut_origin,
        cast(NULL AS STRING) AS aut_respon,
        cast(NULL AS STRING) AS merchant,
        cast(NULL AS STRING) AS aut_orig,
        cast(NULL AS STRING) AS aut_dest,
        cast(NULL AS STRING) AS aut_crdtyp,
        cast(NULL AS STRING) AS respbyte1,
        cast(NULL AS STRING) AS expdate,
        cast(NULL AS STRING) AS reavreason,
        cast(NULL AS STRING) AS autchrgbck,
        cast(NULL AS STRING) AS pos_entry_mode,
        trim(cast(crd_ln AS STRING)) AS crd_ln,
        trim(cast(originator AS STRING)) AS originator,
        trim(cast(responder AS STRING)) AS responder,
        nullif(trim(cast(to_acct AS STRING)), '') AS acctid2,
        trim(cast(amt_3 AS STRING)) AS amt_3,
        trim(cast(resp_byte1 AS STRING)) AS resp_byte1,
        trim(cast(auth_conv AS STRING)) AS auth_conv,
        trim(cast(setl_crncy AS STRING)) AS setl_crncy,
        trim(cast(rvsl_rsn AS STRING)) AS revreason,
        nullif(trim(cast(pin_ofst AS STRING)), '') AS pin_ofst,
        cast(NULL AS STRING) AS curn_cdb,
        cast(NULL AS DECIMAL(24,6)) AS cdbamt,
        'ATM' AS terminal, -- HIPOTESIS: hay term_typ 00/22/30, validar clasificacion.
        date_format(cast(ingest_date AS DATE), 'yyyyMMdd') AS fecha_carga, -- HIPOTESIS.
        cast(cast(tbill_amt AS DECIMAL(24,6)) / 100 AS DECIMAL(24,6)) AS tbill_amt,
        nullif(trim(cast(tbill_crncy AS STRING)), '') AS tbill_crncy,
        cast(cast(tsetl_amt AS DECIMAL(24,6)) / 100 AS DECIMAL(24,6)) AS tsetl_amt,
        nullif(trim(cast(tsetl_crncy AS STRING)), '') AS tsetl_crncy,
        cast(cast(ttran_amt AS DECIMAL(24,6)) / 100 AS DECIMAL(24,6)) AS txnamt,
        trim(cast(tcrncy_cde AS STRING)) AS cur_tran,
        trim(cast(crd_accpt AS STRING)) AS acceptorname,
        nullif(trim(cast(payee AS STRING)), '') AS PAYEE,
        nullif(trim(cast(trace AS STRING)), '') AS TRACE,
        cast(NULL AS STRING) AS PRTL_AUTH_IND,
        trim(cast(tlfcomi AS STRING)) AS tlfcomi, -- Sin escala inferida.
        nullif(trim(cast(dateread AS STRING)), '') AS dateread
    FROM swt_hnd.tm_c2_tlfplus
)
SELECT * FROM pos
UNION ALL
SELECT * FROM terminales;

-- Consultar sin mostrar PAN ni cuentas:
-- SELECT terminal, capdate, status, respcode, cur_tran,
--        count(*) AS cantidad, sum(txnamt) AS monto
-- FROM ysera_switch_switch_candidata
-- GROUP BY terminal, capdate, status, respcode, cur_tran;
-- Publicacion persistente pendiente de conciliar reglas y definir esquema destino.
