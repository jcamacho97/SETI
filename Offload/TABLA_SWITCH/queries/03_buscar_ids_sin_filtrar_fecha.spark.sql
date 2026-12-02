-- Fabric, celda %%sql. No requiere ejecutar la query candidata.
-- Estos cuatro refnun proceden del CSV YSERA_SWITCH_SWITCH.csv.
-- Se busca refnun -> seqnum / seq_num SIN filtrar por ninguna fecha.
-- Una referencia repetida no demuestra que sea la misma transaccion.
WITH ids AS (
    SELECT * FROM VALUES
        ('221161371407'),
        ('221101031727'),
        ('221101027913'),
        ('221101580419')
    AS v(refnun)
), fuentes AS (
    SELECT
        'PTLFX' AS fuente,
        trim(cast(seqnum AS STRING)) AS refnun,
        cast(dat_tim AS STRING) AS id_origen,
        concat(lpad(cast(trandatyy AS STRING), 2, '0'),
               lpad(cast(trandatmm AS STRING), 2, '0'),
               lpad(cast(trandatdd AS STRING), 2, '0')) AS fecha_transaccion,
        cast(ingest_date AS STRING) AS fecha_carga,
        trim(cast(termid AS STRING)) AS terminal_id,
        cast(ttran_amt AS DECIMAL(24,6)) AS monto_crudo,
        trim(cast(tcrncy_cde AS STRING)) AS moneda
    FROM swt_hnd.tm_c2_ptlfx
    WHERE trim(cast(seqnum AS STRING)) IN (SELECT refnun FROM ids)

    UNION ALL

    SELECT
        'TLFPLUS' AS fuente,
        trim(cast(seq_num AS STRING)) AS refnun,
        cast(dat_tim AS STRING) AS id_origen,
        concat(lpad(cast(tranyy AS STRING), 2, '0'),
               lpad(cast(tranmm AS STRING), 2, '0'),
               lpad(cast(trandd AS STRING), 2, '0')) AS fecha_transaccion,
        cast(ingest_date AS STRING) AS fecha_carga,
        trim(cast(term_id AS STRING)) AS terminal_id,
        cast(ttran_amt AS DECIMAL(24,6)) AS monto_crudo,
        trim(cast(tcrncy_cde AS STRING)) AS moneda
    FROM swt_hnd.tm_c2_tlfplus
    WHERE trim(cast(seq_num AS STRING)) IN (SELECT refnun FROM ids)
)
SELECT
    i.refnun,
    coalesce(f.fuente, 'SIN COINCIDENCIA') AS fuente,
    count(f.refnun) OVER (PARTITION BY i.refnun) AS coincidencias_id,
    f.id_origen,
    f.fecha_transaccion,
    f.fecha_carga,
    f.terminal_id,
    f.monto_crudo,
    f.moneda
FROM ids i
LEFT JOIN fuentes f ON i.refnun = f.refnun
ORDER BY i.refnun, f.fuente, f.fecha_transaccion;
