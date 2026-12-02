"""Prueba LOCAL de fechas_disponibles_fabric.spark.sql: la vista de seguros es la muestra REAL (Data\\vw_movs_banco_inxxu.parquet);
teller y funds_transfer son SINTETICAS con los dos formatos de date_time. Windows: fijar PYSPARK_PYTHON."""
import os, re, sys, tempfile

from pyspark.sql import SparkSession

DIR = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(DIR), "Data")
os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
spark = (SparkSession.builder.master("local[2]").appName("tf").config("spark.sql.warehouse.dir", tempfile.mkdtemp())
         .config("spark.ui.enabled", "false").config("spark.sql.shuffle.partitions", "2")
         .config("spark.sql.session.timeZone", "UTC").getOrCreate())
spark.read.parquet(os.path.join(DATA, "vw_movs_banco_inxxu.parquet")).createOrReplaceGlobalTempView("vw_movs_banco_inxxu")
spark.createDataFrame([("2026-09-24 00:03:00.0000000",), ("2026-09-28 10:00:00.0000000",), ("2026-09-30 23:59:00.0000000",)],
                      "date_time string").createOrReplaceGlobalTempView("teller")
spark.createDataFrame([("2608192156",), ("2609281100",), ("2026-09-29 01:29:00.0000000",), ("2026-09-30 05:00:00.0000000",)],
                      "date_time string").createOrReplaceGlobalTempView("funds_transfer")

sql = open(os.path.join(DIR, "fechas_disponibles_fabric.spark.sql"), encoding="utf-8").read()
sql = sql.replace("lh_canales_offload_silver_dev.inx_hnd.vw_movs_banco_inxxu", "global_temp.vw_movs_banco_inxxu").replace("t24_hnd.", "global_temp.")
n = 0
for b in re.split(r";\s*\n", sql):
    limpio = "\n".join(l for l in b.splitlines() if not l.strip().startswith("--")).strip()
    if not limpio:
        continue
    n += 1
    print(f"\n----- sentencia {n}")
    spark.sql(limpio).show(14, truncate=False)
print("FIN OK:", n, "sentencias")
