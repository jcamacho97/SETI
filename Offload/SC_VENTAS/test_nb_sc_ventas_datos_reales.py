"""Corre nb_sc_ventas.ipynb con las MUESTRAS REALES de Data\\ (vw_movs_banco_inxxu.parquet y maestro_consolidado.parquet).
Las demas tablas (customer, etc.) van vacias: sirve para validar la vista de seguros y el maestro, no los cruces de T24.
Windows: fijar PYSPARK_PYTHON y no usar `python -I`. No escribe nada."""
import json, os, sys, tempfile

from pyspark.sql import SparkSession

DIR = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(DIR), "Data")
os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
wh = tempfile.mkdtemp()
spark = (SparkSession.builder.master("local[2]").appName("treal").config("spark.sql.warehouse.dir", wh)
         .config("spark.ui.enabled", "false").config("spark.sql.shuffle.partitions", "2")
         .config("spark.sql.session.timeZone", "UTC")          # Fabric trabaja en UTC; fechaprimerpago viene como timestamp UTC
         .getOrCreate())

vista = spark.read.parquet(os.path.join(DATA, "vw_movs_banco_inxxu.parquet"))
vista.createOrReplaceGlobalTempView("vw_movs_banco_inxxu")

mae = spark.read.parquet(os.path.join(DATA, "maestro_consolidado.parquet"))
# El parquet guarda las columnas como col-<guid> (mapeo de columnas de Delta). Solo se renombra la que los datos identifican
# (la primera: codigos numericos de empleado, validada contra la vista); las demas quedan numeradas.
nombres = ["CODIGOEMPLEADO"] + [f"COL{i:02d}" for i in range(2, len(mae.columns) + 1)]
mae.toDF(*nombres).createOrReplaceGlobalTempView("maestro_consolidado")

vacias = {
    "customer_legal_id_mv": "legal_id string, customer_id string",
    "customer": "customer_id string, account_officer string, target string",
    "customer_other_officer_mv": "customer_id string, other_officer string, multivalue int",
    "dept_acct_officer": "dept_acct_officer_id string, name string, status string",
    "SC_BANCA_PASIVOS": "target_id string, correlativo int, description string, BANCA string",
}
for nombre, esquema in vacias.items():
    spark.createDataFrame([], esquema).createOrReplaceGlobalTempView(nombre)

nb = json.load(open(os.path.join(DIR, "nb_sc_ventas.ipynb"), encoding="utf-8"))
g = {"spark": spark, "display": lambda df: df.show(10, truncate=False)}
FECHA = sys.argv[1] if len(sys.argv) > 1 else "2025-12-31"
for i, c in enumerate(nb["cells"]):
    if c["cell_type"] == "code":
        try:
            exec("".join(c["source"]), g)
        except Exception:
            print(f"ERROR en la celda {i}")
            raise
        g.update({"ESQUEMA_T24": "global_temp", "DESTINO_ESQUEMA": "global_temp", "ESCRIBIR": False, "FECHA_PARAM": FECHA,
                  "VISTA_SEGUROS": ["global_temp.vw_movs_banco_inxxu"], "MAESTRO": ["global_temp.maestro_consolidado"]})
print("\nFIN OK (FECHA_PARAM =", FECHA, ")")
