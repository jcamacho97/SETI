# =============================================================================
# nb_validar_datos_02.py - Revisa DATOS (no solo columnas) de las fuentes de TxnsCaja 02 en Fabric
# Para pegar en un notebook de Fabric (PySpark) con lh_canales_offload_bronze_dev adjunto.
# SOLO LEE. Pégame la salida completa.
# Responde: formato de fechas, duplicados en account, cómo se cierra una cuenta,
# si CAL_DESCRIPTION se puede reconstruir y si los códigos de agencia son comparables.
# =============================================================================
from pyspark.sql import functions as F

def titulo(t):
    print("\n" + "=" * 8, t, "=" * 8)

# ---- 1. Formato de fechas en FUNDS_TRANSFER (el script filtra PROCESSING_DATE entre '20260301' y '20261231')
titulo("1. funds_transfer: muestras de processing_date y date_time")
ft = spark.table("t24_hnd.funds_transfer")
ft.select("processing_date", "date_time", "cut_off_date", "ingest_date").limit(5).show(truncate=False)
print("longitudes de processing_date:",
      [(r[0], r[1]) for r in ft.groupBy(F.length("processing_date").alias("len")).count().collect()])
print("longitudes de date_time:",
      [(r[0], r[1]) for r in ft.groupBy(F.length("date_time").alias("len")).count().collect()])
print("rango processing_date:", ft.agg(F.min("processing_date"), F.max("processing_date")).collect()[0])
print("filas con processing_date entre 20260301 y 20261231:",
      ft.filter((F.col("processing_date") >= "20260301") & (F.col("processing_date") <= "20261231")).count())
print("ids duplicados en funds_transfer:",
      ft.groupBy("funds_transfer_id").count().filter("count > 1").count(),
      "| ingest_type:", [(r[0], r[1]) for r in ft.groupBy("ingest_type").count().collect()])

# ---- 2. Montos y monedas (vienen como texto)
titulo("2. funds_transfer: montos como texto")
ft.select("loc_amt_debited", "loc_amt_credited", "debit_currency", "credit_currency").limit(5).show(truncate=False)
print("loc_amt_debited que no se puede convertir a número:",
      ft.filter(F.col("loc_amt_debited").isNotNull() & F.expr("try_cast(loc_amt_debited as decimal(23,2))").isNull()).count())

# ---- 3. ACCOUNT: ¿una fila por cuenta? ¿cómo se sabe que está cerrada?
titulo("3. account (reemplaza a ACCOUNT_MASTER_HIS): duplicados y cierre")
ac = spark.table("t24_hnd.account")
print("filas:", ac.count(), "| cuentas distintas:", ac.select("account_id").distinct().count())
ac.select("closure_date", "closed_online", "record_status", "inactiv_marker", "category", "other_officer", "customer",
          "ingest_date", "ingest_type").limit(8).show(truncate=False)
print("closure_date con valor:", ac.filter(F.col("closure_date").isNotNull() & (F.trim("closure_date") != "")).count())
print("closed_online (valores):", [(r[0], r[1]) for r in ac.groupBy("closed_online").count().collect()])
print("record_status (valores):", [(r[0], r[1]) for r in ac.groupBy("record_status").count().collect()])
print("category con letras (no numérica):", ac.filter(F.col("category").rlike("[^0-9]")).count())

# ---- 4. FT_TXN_TYPE_CONDITION: ¿existe CAL_DESCRIPTION? ¿una fila por tipo con correlativo = 1?
titulo("4. ft_txn_type_condition_description_mv")
tt = spark.table("t24_hnd.ft_txn_type_condition_description_mv")
tt.orderBy("ft_txn_type_condition_id", "correlativo").limit(12).show(truncate=False)
print("tipos con más de una fila con correlativo = 1:",
      tt.filter("correlativo = 1").groupBy("ft_txn_type_condition_id").count().filter("count > 1").count())
print("tipos de funds_transfer sin descripción (correlativo = 1):",
      ft.select("transaction_type").distinct()
        .join(tt.filter("correlativo = 1").select(F.col("ft_txn_type_condition_id").alias("transaction_type")),
              "transaction_type", "left_anti").count())

# ---- 5. Descripciones de cobranza y local_ref (unicidad de las llaves de cruce)
titulo("5. unicidad de llaves de cruce")
ca = spark.table("t24_hnd.latam_ag_contract_description_mv").filter("correlativo = 1")
print("latam_ag_contract: ids con más de una fila (correlativo = 1):", ca.groupBy("latam_ag_contract_id").count().filter("count > 1").count())
fl = spark.table("t24_hnd.funds_transfer_local_ref")
print("funds_transfer_local_ref: ids duplicados:", fl.groupBy("funds_transfer_id").count().filter("count > 1").count())
tf = spark.table("t24_hnd.teller_financial_services_local_ref")
print("teller_financial_services_local_ref: ids duplicados:", tf.groupBy("teller_financial_services_id").count().filter("count > 1").count())

# ---- 6. Código de agencia: tipos distintos entre tablas
titulo("6. código de agencia")
tf.select("lr_agency_code").limit(5).show()
fl.select("lr_other_offcer").limit(5).show()
ac.select("other_officer").limit(5).show()
print("Nota: lr_agency_code es decimal(20,0); lr_other_offcer y other_officer son texto. Hay que convertir a texto antes del COALESCE.")
