# =============================================================================
# nb_validar_datos_02b.py - 2.ª revisión de datos de las fuentes de TxnsCaja 02 en Fabric
# Para pegar en un notebook de Fabric (PySpark) con lh_canales_offload_bronze_dev adjunto.
# SOLO LEE. Pégame la salida completa.
# Responde lo que dejó abierto nb_validar_datos_02.py:
#   A. funds_transfer tiene dos poblaciones (BACKFILL y normal) con fechas en formato distinto.
#   B. funds_transfer_local_ref tiene millones de ids repetidos.
#   C. account: ¿faltan las cuentas cerradas?
#   D. cadenas vacías vs NULL en las columnas del COALESCE de agencia/cliente.
#   E. acentos mal codificados en las descripciones.
# =============================================================================
from pyspark.sql import functions as F

def titulo(t):
    print("\n" + "=" * 8, t, "=" * 8)

ft = spark.table("t24_hnd.funds_transfer")
fl = spark.table("t24_hnd.funds_transfer_local_ref")
ac = spark.table("t24_hnd.account")

# ---- A. Dos formatos de fecha en funds_transfer --------------------------------
titulo("A. funds_transfer: poblaciones y fechas")
# fecha de proceso normalizada: 'yyyyMMdd' (normal) o 'yyyy-MM-dd hh:mm:ss...' (BACKFILL)
ftp = ft.withColumn(
    "fecha_proceso",
    F.when(F.length("processing_date") == 8, F.to_date("processing_date", "yyyyMMdd"))
     .otherwise(F.to_date(F.substring("processing_date", 1, 10), "yyyy-MM-dd")))
ftp.groupBy(F.coalesce("ingest_type", F.lit("(normal, NULL)")).alias("poblacion")).agg(
    F.count("*").alias("filas"), F.min("fecha_proceso").alias("desde"), F.max("fecha_proceso").alias("hasta")).show(truncate=False)
print("Filas por mes y población:")
ftp.groupBy(F.date_format("fecha_proceso", "yyyy-MM").alias("mes"),
            F.coalesce("ingest_type", F.lit("normal")).alias("poblacion")).count().orderBy("mes", "poblacion").show(60, truncate=False)
print("Muestra de las filas BACKFILL (processing_date y date_time):")
ft.filter("ingest_type = 'BACKFILL'").select("funds_transfer_id", "processing_date", "date_time", "cut_off_date", "ingest_date") \
  .limit(5).show(truncate=False)
print("Filas del filtro original (texto entre '20260301' y '20261231'):",
      ft.filter((F.col("processing_date") >= "20260301") & (F.col("processing_date") <= "20261231")).count(),
      "| filas con fecha normalizada entre 2026-03-01 y 2026-12-31:",
      ftp.filter("fecha_proceso between '2026-03-01' and '2026-12-31'").count())

# ---- B. funds_transfer_local_ref: ids repetidos ------------------------------------
titulo("B. funds_transfer_local_ref: duplicados")
print("filas:", fl.count(), "| ids distintos:", fl.select("funds_transfer_id").distinct().count())
fl.groupBy(F.coalesce("ingest_type", F.lit("(NULL)")).alias("ingest_type")).count().show()
dist = fl.groupBy("funds_transfer_id").count()
dist.groupBy("count").count().orderBy("count").show(10)
muestra = dist.filter("count > 1").limit(3).select("funds_transfer_id")
print("3 ids repetidos, con las columnas que usa 02 y las de control:")
fl.join(muestra, "funds_transfer_id").select(
    "funds_transfer_id", "lr_other_offcer", "lr_ag_client_id", "client_id", "cut_off_date", "ingest_date", "ingest_type"
).orderBy("funds_transfer_id", "cut_off_date").show(20, truncate=False)
print("ids con valores DISTINTOS en lr_other_offcer o lr_ag_client_id entre sus filas:",
      fl.groupBy("funds_transfer_id").agg(F.countDistinct("lr_other_offcer").alias("a"),
                                         F.countDistinct("lr_ag_client_id").alias("b"))
        .filter("a > 1 or b > 1").count())
print("ids de funds_transfer que tienen más de una fila en local_ref:",
      ft.select("funds_transfer_id").join(dist.filter("count > 1"), "funds_transfer_id").count())

# ---- C. ¿Faltan cuentas cerradas en t24_hnd.account? ---------------------------------
titulo("C. cuentas de funds_transfer que no están en account")
cred = ft.select(F.col("credit_acct_no").alias("cta")).where("cta is not null and cta <> ''")
deb = ft.select(F.col("debit_acct_no").alias("cta")).where("cta is not null and cta <> ''")
ctas = cred.union(deb).distinct()
tot = ctas.count()
sin = ctas.join(ac.select(F.col("account_id").alias("cta")), "cta", "left_anti")
print("cuentas distintas en transferencias:", tot, "| sin fila en account:", sin.count())
print("muestra de las que no están en account:")
sin.limit(10).show(truncate=False)
print("las que no están, ¿parecen números de cuenta (solo dígitos)?",
      sin.filter(F.col("cta").rlike("^[0-9]+$")).count(), "de", sin.count())

# ---- D. Cadenas vacías vs NULL (ISNULL/COALESCE sólo salta NULL) -----------------------
titulo("D. vacío vs NULL")
def vac(df, c):
    r = df.agg(F.sum(F.when(F.col(c).isNull(), 1).otherwise(0)).alias("nulos"),
               F.sum(F.when(F.trim(F.col(c).cast("string")) == "", 1).otherwise(0)).alias("vacios")).collect()[0]
    print(f"{c}: NULL={r['nulos']}  vacío={r['vacios']}")
vac(fl, "lr_other_offcer"); vac(fl, "lr_ag_client_id")
tf = spark.table("t24_hnd.teller_financial_services_local_ref")
vac(tf, "lr_agency_code"); vac(tf, "client_id")
vac(ft, "charged_customer"); vac(ft, "tfs_reference")
vac(ac, "other_officer"); vac(ac, "customer")

# ---- E. Acentos mal codificados -------------------------------------------------------------
titulo("E. descripciones con caracteres raros")
tt = spark.table("t24_hnd.ft_txn_type_condition_description_mv")
print("filas con 'Ã' o '?' en description:", tt.filter(F.col("description").rlike("Ã|Â|\\?")).count(), "de", tt.count())
tt.filter(F.col("description").rlike("Ã|Â")).select("ft_txn_type_condition_id", "correlativo", "description").limit(8).show(truncate=False)
print("tipos con descripción distinta entre correlativo 1 y 2:",
      tt.filter("correlativo = 1").alias("a").join(tt.filter("correlativo = 2").alias("b"), "ft_txn_type_condition_id")
        .filter(F.col("a.description") != F.col("b.description")).count(), "de",
      tt.filter("correlativo = 1").count())
