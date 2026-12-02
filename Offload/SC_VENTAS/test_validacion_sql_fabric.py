"""Prueba LOCAL de validacion_sc_ventas_seguros_fabric.spark.sql con las muestras reales de Data\\ (vista de seguros y maestro).
Los nombres de Fabric se sustituyen por vistas globales; customer, etc. llevan unas pocas filas SINTETICAS (ids reales de la vista).
Windows: fijar PYSPARK_PYTHON. No escribe nada."""
import os, re, sys, tempfile

from pyspark.sql import SparkSession

DIR = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(DIR), "Data")
os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
spark = (SparkSession.builder.master("local[2]").appName("tsql").config("spark.sql.warehouse.dir", tempfile.mkdtemp())
         .config("spark.ui.enabled", "false").config("spark.sql.shuffle.partitions", "2")
         .config("spark.sql.session.timeZone", "UTC").getOrCreate())

vista = spark.read.parquet(os.path.join(DATA, "vw_movs_banco_inxxu.parquet"))
vista.createOrReplaceGlobalTempView("vw_movs_banco_inxxu")
mae = spark.read.parquet(os.path.join(DATA, "maestro_consolidado.parquet"))
mae.toDF(*(["CODIGOEMPLEADO"] + [f"COL{i:02d}" for i in range(2, len(mae.columns) + 1)])).createOrReplaceGlobalTempView("maestro_consolidado")

# ids reales de diciembre 2025 para que los cruces tengan algo que cruzar
ids = [r[0] for r in vista.where("fechaprimerpago >= '2025-12-01' and fechaprimerpago < '2025-12-04' and numeroidentificacion is not null")
       .select("numeroidentificacion").distinct().limit(3).collect()]
print("ids de prueba:", ids)
rows_leg = [(i, f"C{n}") for n, i in enumerate(ids)] + [(ids[0], f"C0")]          # el primero repetido: se vera si multiplica
spark.createDataFrame(rows_leg, "legal_id string, customer_id string").createOrReplaceGlobalTempView("customer_legal_id_mv")
spark.createDataFrame([(f"C{n}", "143900000001", "7") for n in range(len(ids))], "customer_id string, account_officer string, target string").createOrReplaceGlobalTempView("customer")
spark.createDataFrame([(f"C{n}", "112300000000", 1) for n in range(len(ids))] + [("C0", "999", 2)],
                      "customer_id string, other_officer string, multivalue int").createOrReplaceGlobalTempView("customer_other_officer_mv")
spark.createDataFrame([("143900000000", "VTN LC PALENQUE", "A")], "dept_acct_officer_id string, name string, status string").createOrReplaceGlobalTempView("dept_acct_officer")
spark.createDataFrame([("7", 1, "BANCA MAS"), ("7", 2, "BANCA MAS")], "target_id string, correlativo int, banca string").createOrReplaceGlobalTempView("sc_banca_pasivos")

sql = open(os.path.join(DIR, "validacion_sc_ventas_seguros_fabric.spark.sql"), encoding="utf-8").read()
sql = (sql.replace("lh_canales_offload_silver_dev.inx_hnd.vw_movs_banco_inxxu", "global_temp.vw_movs_banco_inxxu")
          .replace("lh_canales_offload_silver_dev.ARCHIVOS_KNIME.maestro_consolidado", "global_temp.maestro_consolidado")
          .replace("TXNS_CAJA_HND.sc_banca_pasivos", "global_temp.sc_banca_pasivos")
          .replace("t24_hnd.", "global_temp."))
bloques = [b for b in re.split(r";\s*\n", sql)]
n = 0
for b in bloques:
    limpio = "\n".join(l for l in b.splitlines() if not l.strip().startswith("--")).strip()
    if not limpio:
        continue
    n += 1
    print(f"\n----- sentencia {n}: {limpio.splitlines()[0][:80]}")
    df = spark.sql(limpio)
    if limpio.upper().startswith(("SELECT", "DESCRIBE")):
        df.show(8, truncate=False)
print("\nFIN OK:", n, "sentencias")
