ESQUEMA = "ARCHIVOS_KNIME"
TABLA = f"{ESQUEMA}.national_agency_banking_target"

spark.sql(f"""
CREATE TABLE IF NOT EXISTS {TABLA} (
    ID                                             INT            COMMENT 'ID',
    CODIGO_DE_EMPLEADO                             STRING         COMMENT 'Código de empleado (4 filas con el literal NA por plaza vacante)',
    NOMBRE_DEL_COLABORADOR                         STRING         COMMENT 'Nombre del colaborador',
    NOMBRE_AGENCIA                                 STRING         COMMENT 'Nombre agencia',
    USUARIO_T24                                    STRING         COMMENT 'Usuario T24',
    USUARIO_ABANKS                                 STRING         COMMENT 'Usuario ABANKS',
    ZONA                                           STRING         COMMENT 'Zona',
    PUESTO                                         STRING         COMMENT 'Puesto',
    META_SALDOS_APERTURA_CLIENTE_NUEVO             DECIMAL(18,2)  COMMENT 'Meta saldos apertura cliente nuevo (Moneda)',
    META_SALDOS_APERTURA_NETA_CLIENTE_EXISTENTE    DECIMAL(18,2)  COMMENT 'Meta saldos apertura neta cliente existente (Moneda)',
    TOTAL_CASH                                     DECIMAL(18,2)  COMMENT 'Total cash (Moneda)',
    TC                                             DECIMAL(10,2)  COMMENT 'Tc',
    CLIENTES_NUEVOS_SEGMENTO_BANCA_MAS             DECIMAL(10,2)  COMMENT 'Clientes nuevos segmento banca+',
    META_PRIMA_DE_SEGUROS                          DECIMAL(18,2)  COMMENT 'Meta prima de seguros (Moneda)',
    META_APERTURA_PENSIONES                        DECIMAL(18,2)  COMMENT 'Meta apertura pensiones (Moneda)',
    CRECIMIENTO_AHORRO_CKS_CDS_CARTERA_INDIVIDUAL  DECIMAL(18,2)  COMMENT 'Crecimiento ahorro/ Cks y Cds cartera individual (Moneda)',
    MODIFICADO                                     TIMESTAMP      COMMENT 'Modificado (Modified, llega en UTC)',
    CREADO                                         TIMESTAMP      COMMENT 'Creado (Created, llega en UTC)',
    CREADO_POR                                     STRING         COMMENT 'Creado por (Author, campo lookup)',
    MODIFICADO_POR                                 STRING         COMMENT 'Modificado por (Editor, campo lookup)'
)
USING DELTA
COMMENT 'Metas por colaborador de Banca+. Origen lista SharePoint NATIONAL_AGENCY_BANKING_TARGET. Clave: ID (CODIGO_DE_EMPLEADO no es único).'
TBLPROPERTIES (
    'delta.autoOptimize.optimizeWrite' = 'true',
    'delta.autoOptimize.autoCompact'   = 'true'
)
""")

display(spark.sql(f"DESCRIBE TABLE {TABLA}"))
