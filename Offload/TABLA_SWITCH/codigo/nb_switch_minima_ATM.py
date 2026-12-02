# Notebook de Fabric (PySpark): construye la TABLA CAN_OFF_MOV_ATM.SWITCH_HND (SWITCH minima, 10 columnas
# de "3- QUERY ATM.sql") como UNION ALL de tm_c2_ptlfx (POS) y tm_c2_tlfplus (cajeros).
# Misma logica que queries/04_switch_minima_ATM.spark.sql. Pegar cada bloque "# %%" en una celda.
#
# Origen : lakehouse lh_canales_offload_bronze_dev, esquema swt_hnd (adjunto al notebook)
# Destino: lakehouse lh_canales_offload_silver_dev, esquema CAN_OFF_MOV_ATM, tabla SWITCH_HND
# Lakehouse predeterminado del notebook = el silver (alli se escribe). El bronze se lee por nombre completo.

# %% Celda 1: parametros
ORIGEN_LAKEHOUSE = "lh_canales_offload_bronze_dev"   # el que muestra el explorador del notebook con swt_hnd.tm_c2_ptlfx / tm_c2_tlfplus
ORIGEN_ESQUEMA   = "swt_hnd"
DESTINO_ESQUEMA  = "CAN_OFF_MOV_ATM"
DESTINO_TABLA    = "SWITCH_HND"
CAPDATE_DESDE, CAPDATE_HASTA = None, None   # solo para la revision de la celda 4 (yymmdd, p. ej. "260201", "260228"); None = todo el rango

ORIGEN  = f"{ORIGEN_LAKEHOUSE}.{ORIGEN_ESQUEMA}"
DESTINO = f"{DESTINO_ESQUEMA}.{DESTINO_TABLA}"
DESTINO_LAKEHOUSE = "lh_canales_offload_silver_dev"

# Proteccion: la escritura va al lakehouse PREDETERMINADO del notebook; si no es el silver, se detiene antes de escribir.
try:
    import notebookutils
    predeterminado = notebookutils.runtime.context.get("defaultLakehouseName")
except ImportError:                                      # fuera de Fabric (pruebas locales)
    predeterminado = DESTINO_LAKEHOUSE
print("lakehouse predeterminado:", predeterminado)
if predeterminado != DESTINO_LAKEHOUSE:
    raise RuntimeError(f"El lakehouse predeterminado es '{predeterminado}', debe ser '{DESTINO_LAKEHOUSE}'. "
                       "Fijalo como predeterminado en el panel Lakehouses del notebook y vuelve a ejecutar.")

# %% Celda 2: construir el DataFrame (UNION ALL de las dos fuentes)
from pyspark.sql import functions as F

ptlfx    = spark.table(f"{ORIGEN}.tm_c2_ptlfx")
tlfplus  = spark.table(f"{ORIGEN}.tm_c2_tlfplus")
t = lambda c: F.trim(F.col(c))
monto = lambda c: F.expr(f"try_cast(trim({c}) AS DECIMAL(24,6))") / 100   # HIPOTESIS: 2 decimales

pos = ptlfx.select(
    t("crdfiid").alias("issinst"),
    t("termfiid").alias("acqinst"),
    F.col("termid").alias("acc_termid"),
    F.lpad(t("typ"), 4, "0").alias("status"),
    t("autposdate").alias("capdate"),
    F.concat(t("t_cde"), t("tran_t"), t("t_from"), t("tran_c")).alias("prcode"),
    F.concat(t("respbyte1"), t("respbyte2")).alias("respcode"),
    monto("ttran_amt").alias("txnamt"),
    F.col("crdaccptid").alias("acceptorname"),
    F.substring("termnamelo", 1, 22).alias("acc_ident"),
)

atm = tlfplus.select(
    t("crd_fiid").alias("issinst"),
    t("term_fiid").alias("acqinst"),
    F.col("term_id").alias("acc_termid"),
    F.lpad(t("typ"), 4, "0").alias("status"),
    F.concat(t("postyy"), t("postmm"), t("postdd")).alias("capdate"),
    F.concat(t("t_cde"), t("t_from"), t("t_to")).alias("prcode"),
    F.concat(t("resp_byte1"), t("resp_byte2")).alias("respcode"),
    monto("ttran_amt").alias("txnamt"),
    F.col("crd_accpt").alias("acceptorname"),
    F.col("term_owner").alias("acc_ident"),
)

switch_min = pos.unionByName(atm)          # UNION ALL: conserva todas las filas de ambas ramas

# %% Celda 3: escribir la tabla Delta (se reconstruye completa en cada corrida)
spark.sql(f"CREATE SCHEMA IF NOT EXISTS {DESTINO_ESQUEMA}")
(switch_min.write
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .format("delta")
    .saveAsTable(DESTINO))
print("tabla escrita:", DESTINO)

# %% Celda 4: validar la tabla escrita (filas = suma de las dos fuentes) y revisar con los filtros de la consulta ATM
esperadas = ptlfx.count() + tlfplus.count()
escritas  = spark.table(DESTINO).count()
print(f"filas fuentes: {esperadas} | filas {DESTINO}: {escritas} | {'OK' if esperadas == escritas else 'NO COINCIDEN'}")

base = spark.table(DESTINO)
if CAPDATE_DESDE and CAPDATE_HASTA:
    base = base.where(F.col("capdate").between(CAPDATE_DESDE, CAPDATE_HASTA))
rev = (base
       .where((F.col("status") == "0210") & F.col("respcode").isin("000", "001") & (F.col("acqinst") == "8000"))
       .groupBy("acqinst", "status", "respcode")
       .agg(F.count("*").alias("filas"), F.sum("txnamt").alias("monto")))
display(rev)    # display() es de Fabric; fuera de Fabric usar rev.show()
