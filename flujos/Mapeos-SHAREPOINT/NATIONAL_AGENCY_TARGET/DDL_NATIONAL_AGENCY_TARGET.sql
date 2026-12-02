-- Origen: lista de SharePoint NATIONAL_AGENCY_TARGET (191 items).
-- Nombres = columnas de SharePoint normalizadas (sin tildes, espacios ni simbolos).
-- Ver Mapeo_NATIONAL_AGENCY_TARGET.xlsx y PIPELINE_COPY.md
--
-- UNA sola sentencia: se pega tal cual en "New Spark SQL query" o en una celda %%sql.
-- El schema ARCHIVOS_KNIME ya existe en el lakehouse.
-- Para correrlo desde PySpark usar crear_tabla_national_agency_target.py

CREATE TABLE IF NOT EXISTS ARCHIVOS_KNIME.national_agency_target (
    ID                                             INT            COMMENT 'ID',
    NOMBRE_DE_AGENCIA                              STRING         COMMENT 'Nombre de agencia',
    CODIGO_T24                                     STRING         COMMENT 'Código T24 (12 dígitos, mantener como texto)',
    CODIGO_ABANKS                                  STRING         COMMENT 'Código ABANKS',
    ZONA                                           STRING         COMMENT 'Zona',
    META_CREC_DEPOSITOS_B_PERSONAS                 DECIMAL(18,2)  COMMENT 'Meta crecimiento depósitos ahorros, cheques y cds | B. Personas (Moneda)',
    META_CREC_DEPOSITOS_B_EMPRESARIAL              DECIMAL(18,2)  COMMENT 'Meta crecimiento depósitos ahorros, cheques y cds | B. Empresarial (Moneda)',
    APERTURA_CLIENTE_NUEVO_PERSONAS                DECIMAL(18,2)  COMMENT 'Apertura cliente nuevo personas (Moneda)',
    APERTURA_CLIENTE_EXISTENTE_PERSONAS            DECIMAL(18,2)  COMMENT 'Apertura cliente existente personas (Moneda)',
    APERTURA_CLIENTE_NUEVO_EXISTENTE_OTRAS_BANCAS  DECIMAL(18,2)  COMMENT 'Apertura cliente nuevo y existente otras bancas (Moneda)',
    APERTURA_CLIENTE_NUEVO_EXISTENTE_TODAS_BANCAS  DECIMAL(18,2)  COMMENT 'Apertura cliente nuevo y existente todas las bancas (Moneda)',
    CANTIDAD_META_APERTURA_ASISTIDA                DECIMAL(10,2)  COMMENT 'Cantidad meta apertura asistida ahorros y cks todos los segmentos cliente nuevo y existente',
    FONDO_DE_PENSIONES                             DECIMAL(18,2)  COMMENT 'Fondo de pensiones (Moneda)',
    CASH_PERSONA                                   DECIMAL(18,2)  COMMENT 'Cash persona (Moneda)',
    CASH_EMPRESARIAL                               DECIMAL(18,2)  COMMENT 'Cash empresarial (Moneda)',
    CASH                                           DECIMAL(18,2)  COMMENT 'Cash (Moneda) = Cash persona + Cash empresarial',
    MONTO_PRIMA_DE_SEGUROS                         DECIMAL(18,2)  COMMENT 'Monto prima de seguros (Moneda)',
    DAU                                            DECIMAL(10,2)  COMMENT 'DAU (Número, admite medios puntos: 8,5)',
    SALDOS_NETO_APERTURA_CUENTAS_REFERIDAS         DECIMAL(18,2)  COMMENT 'Saldos neto de apertura cuentas referidas (Cliente nuevo y existente) (Moneda)',
    CONTEO_CUENTAS_REFERIDAS                       DECIMAL(10,2)  COMMENT 'Conteo cuentas referidas (Número)',
    CLIENTES_NUEVOS_SEGMENTO_B_MAS                 DECIMAL(10,2)  COMMENT 'Clientes nuevos segmento B+ (Número, admite medios puntos: 2,5)',
    TARJETA_DE_CREDITO                             DECIMAL(10,2)  COMMENT 'Tarjeta de crédito (Número, admite medios puntos: 32,5)',
    CRECIMIENTO_AHORRO_CKS_CDS_CARTERA_INDIVIDUAL  DECIMAL(18,2)  COMMENT 'Crecimiento de ahorro/cks Y cds cartera individual (Moneda)',
    META_VENTA_CRUZADA                             DECIMAL(10,2)  COMMENT 'Meta venta cruzada (Número)',
    META_POS                                       DECIMAL(10,2)  COMMENT 'Meta POS (Número)',
    META_REMESA_MONTO                              DECIMAL(18,2)  COMMENT 'Meta remesa monto (Moneda)',
    META_REMESAS_TRANSACCIONES                     DECIMAL(10,2)  COMMENT 'Meta remesas transacciones',
    TIPO_DE_AGENCIA                                STRING         COMMENT 'Tipo de agencia (A, B, C, OP, VS, NA)',
    MODIFICADO                                     TIMESTAMP      COMMENT 'Modificado (Modified, llega en UTC)',
    CREADO                                         TIMESTAMP      COMMENT 'Creado (Created, llega en UTC)',
    CREADO_POR                                     STRING         COMMENT 'Creado por (Author, campo lookup)',
    MODIFICADO_POR                                 STRING         COMMENT 'Modificado por (Editor, campo lookup)'
)
USING DELTA
COMMENT 'Metas por agencia. Origen lista SharePoint NATIONAL_AGENCY_TARGET. Clave: ID.'
TBLPROPERTIES (
    'delta.autoOptimize.optimizeWrite' = 'true',
    'delta.autoOptimize.autoCompact'   = 'true'
)
