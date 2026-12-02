# =============================================================================
# nb_validar_datos_02c.py - 3.ª revisión (solo lectura) de las fuentes de TxnsCaja 02 en Fabric
# Para pegar en un notebook de Fabric (PySpark) con lh_canales_offload_bronze_dev adjunto.
# Pégame la salida completa. Responde lo que dejó abierto nb_validar_datos_02b.py:
#   A. ¿Por qué no hay filas de funds_transfer en octubre y antes del 20-ago? (conteo por día)
#   B. ¿Qué cobertura de fechas tiene funds_transfer_local_ref frente a funds_transfer?
#   C. ¿Cuál de las 2 filas repetidas de local_ref hay que conservar?
#   D. 87 % de las cuentas de las transferencias no está en account.account_id:
#      ¿se cruzan por account_number o alt_acct_id?
# =============================================================================
from pyspark.sql import functions as F, Window

def titulo(t):
    print("\n" + "=" * 8, t, "=" * 8)

ft = spark.table("t24_hnd.funds_transfer")
fl = spark.table("t24_hnd.funds_transfer_local_ref")
ac = spark.table("t24_hnd.account")
ftp = ft.withColumn(
    "fecha_proceso",
    F.when(F.length("processing_date") == 8, F.to_date("processing_date", "yyyyMMdd"))
     .otherwise(F.to_date(F.substring("processing_date", 1, 10), "yyyy-MM-dd")))

# ---- A. Conteo por día en funds_transfer --------------------------------------------
titulo("A. funds_transfer por día (ago-nov 2026)")
por_dia = ftp.groupBy("fecha_proceso", F.coalesce("ingest_type", F.lit("normal")).alias("poblacion")).count()
por_dia.orderBy("fecha_proceso", "poblacion").show(120, truncate=False)
print("Días con datos:", ftp.select("fecha_proceso").distinct().count(),
      "| rango:", ftp.agg(F.min("fecha_proceso"), F.max("fecha_proceso")).collect()[0])
print("cut_off_date distintos (normal):",
      [r[0] for r in ft.filter("ingest_type is null").select("cut_off_date").distinct().orderBy("cut_off_date").collect()][:40])
print("cut_off_date distintos (BACKFILL):",
      [r[0] for r in ft.filter("ingest_type = 'BACKFILL'").select("cut_off_date").distinct().orderBy("cut_off_date").collect()][:40])

# ---- B. Cobertura de funds_transfer_local_ref ---------------------------------------------------
titulo("B. funds_transfer_local_ref frente a funds_transfer")
print("local_ref por cut_off_date (primeras/últimas fechas):")
fl.groupBy("cut_off_date", F.coalesce("ingest_type", F.lit("normal")).alias("poblacion")).count() \
  .orderBy("cut_off_date").show(60, truncate=False)
# prefijo del id: FT + aa + día juliano (p. ej. FT26272... = año 26, día 272), da la fecha de creación
fl_f = fl.withColumn("anio2", F.substring("funds_transfer_id", 3, 2)).withColumn("dia_jul", F.substring("funds_transfer_id", 5, 3).cast("int"))
print("local_ref por año (id) y mes aproximado:")
fl_f.withColumn("mes", F.floor((F.col("dia_jul") - 1) / 30.5) + 1).groupBy("anio2", "mes").count() \
    .orderBy("anio2", "mes").show(40, truncate=False)
print("ids de funds_transfer que no están en local_ref:",
      ft.select("funds_transfer_id").distinct().join(fl.select("funds_transfer_id").distinct(), "funds_transfer_id", "left_anti").count())

# ---- C. Qué fila conservar cuando local_ref repite el id ---------------------------------------
titulo("C. repetidos de local_ref")
w = Window.partitionBy("funds_transfer_id")
rep = fl.withColumn("n", F.count("*").over(w)).filter("n > 1")
print("filas implicadas:", rep.count())
dif = (rep.groupBy("funds_transfer_id")
          .agg(F.countDistinct("lr_other_offcer").alias("a"), F.countDistinct("lr_ag_client_id").alias("b"),
               F.countDistinct("client_id").alias("c"))
          .filter("a > 1 or b > 1 or c > 1").select("funds_transfer_id").limit(10))
print("hasta 10 ids repetidos cuyos valores SÍ cambian entre las dos filas:")
rep.join(dif, "funds_transfer_id").select("funds_transfer_id", "lr_other_offcer", "lr_ag_client_id", "client_id",
                                           "cut_off_date", "ingest_date", "ingest_type") \
   .orderBy("funds_transfer_id", "cut_off_date").show(30, truncate=False)
print("en los repetidos: la fila BACKFILL, ¿tiene más valores no nulos que la normal?")
rep.groupBy(F.coalesce("ingest_type", F.lit("normal")).alias("poblacion")).agg(
    F.sum(F.when(F.col("lr_other_offcer").isNotNull(), 1).otherwise(0)).alias("lr_other_offcer_no_nulo"),
    F.sum(F.when(F.col("lr_ag_client_id").isNotNull(), 1).otherwise(0)).alias("lr_ag_client_id_no_nulo"),
    F.count("*").alias("filas")).show(truncate=False)

# ---- D. ¿Por qué 87 % de las cuentas de las transferencias no está en account.account_id? --------------
titulo("D. cruce de cuentas por account_id / account_number / alt_acct_id")
cred = ft.select(F.col("credit_acct_no").alias("cta")).where("cta is not null and cta <> ''")
deb = ft.select(F.col("debit_acct_no").alias("cta")).where("cta is not null and cta <> ''")
ctas = cred.union(deb).distinct()
tot = ctas.count()
for col in ("account_id", "account_number", "alt_acct_id", "mnemonic"):
    claves = ac.select(F.col(col).alias("cta")).where("cta is not null and cta <> ''").distinct()
    ok = ctas.join(claves, "cta", "inner").count()
    print(f"cuentas de transferencias que cruzan por account.{col}: {ok} de {tot}")
print("muestra de account (identificadores):")
ac.select("account_id", "account_number", "alt_acct_id", "alt_acct_type", "mnemonic", "currency", "category").limit(8).show(truncate=False)
print("forma de las cuentas de transferencias que no cruzan por account_id (longitud: cuántas):")
sin = ctas.join(ac.select(F.col("account_id").alias("cta")), "cta", "left_anti")
sin.groupBy(F.length("cta").alias("longitud")).count().orderBy("longitud").show(20)
sin.filter(F.length("cta") == 12).select(F.substring("cta", 1, 4).alias("prefijo")).groupBy("prefijo").count().orderBy(F.desc("count")).show(10)
print("longitud de account_id en account:")
ac.groupBy(F.length("account_id").alias("longitud")).count().orderBy("longitud").show(20)
