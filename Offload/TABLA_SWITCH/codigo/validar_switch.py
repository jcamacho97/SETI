"""Perfila los CSV y, con --spark, ejecuta la query candidata sin publicar tablas.

Uso: python TABLA_SWITCH/codigo/validar_switch.py --spark
Requiere PySpark/Java solo para --spark. No imprime PAN, cuentas ni pistas.
"""

import argparse
import csv
import json
import os
from collections import Counter
from decimal import Decimal
from pathlib import Path
import re
import sys


BASE = Path(__file__).resolve().parent.parent   # carpeta TABLA_SWITCH
CSV_DIR = BASE / "csv"


def read_csv(name, delimiter=","):
    with (CSV_DIR / name).open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=delimiter)
        rows = list(reader)
        columns = reader.fieldnames
    if any(None in row or any(value is None for value in row.values()) for row in rows):
        raise ValueError(f"CSV desalineado: {name}")
    return columns, rows


def frequencies(rows, column):
    return dict(sorted(Counter(row[column] for row in rows).items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spark", action="store_true", help="Ejecutar SQL con Spark local")
    args = parser.parse_args()
    columns, target = read_csv("YSERA_SWITCH_SWITCH.csv", ";")
    pos_columns, pos = read_csv("swt_hnd.tm_c2_ptlfx.csv")
    atm_columns, atm = read_csv("swt_hnd.tm_c2_tlfplus.csv")
    report = {
        "fecha_sesion": "2026-10-27",
        "archivos": {
            "YSERA_SWITCH_SWITCH.csv": {"filas": len(target), "columnas": len(columns)},
            "swt_hnd.tm_c2_ptlfx.csv": {"filas": len(pos), "columnas": len(pos_columns)},
            "swt_hnd.tm_c2_tlfplus.csv": {"filas": len(atm), "columnas": len(atm_columns)},
        },
        "referencia": {
            "terminal": frequencies(target, "terminal"),
            "capdate": frequencies(target, "capdate"),
            "transdate": frequencies(target, "transdate"),
            "fecha_carga": frequencies(target, "fecha_carga"),
            "prcode_composicion_pos_coincidente": sum(
                row["prcode"] == row["t_cde"] + row["tran_t"] + row["t_from"] + row["tran_c"]
                for row in target
            ),
            "cdbamt_igual_tbill_amt": sum(
                Decimal(row["cdbamt"]) == Decimal(row["tbill_amt"]) for row in target
            ),
            "curn_cdb_distinta_tbill_crncy": sum(
                row["curn_cdb"] != row["tbill_crncy"] for row in target
            ),
        },
        "fuentes": {
            "pos_transdate": dict(Counter(
                row["trandatyy"] + row["trandatmm"] + row["trandatdd"] for row in pos
            )),
            "terminales_transdate": dict(sorted(Counter(
                row["tranyy"] + row["tranmm"] + row["trandd"] for row in atm
            ).items())),
            "pos_ingest_date": frequencies(pos, "ingest_date"),
            "terminales_ingest_date": frequencies(atm, "ingest_date"),
            "duplicados_seq_num_terminales": len(atm) - len({row["seq_num"] for row in atm}),
            "duplicados_dat_tim_pos": len(pos) - len({row["dat_tim"] for row in pos}),
            "duplicados_dat_tim_terminales": len(atm) - len({row["dat_tim"] for row in atm}),
        },
        "validacion_spark": {"ejecutada": False},
    }
    target_dates = {row["transdate"] for row in target}
    source_dates = set(report["fuentes"]["pos_transdate"]) | set(
        report["fuentes"]["terminales_transdate"]
    )
    report["fechas_transaccion_comunes"] = sorted(target_dates & source_dates)

    if args.spark:
        from pyspark.sql import SparkSession

        os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")
        os.environ["PYSPARK_PYTHON"] = sys.executable
        spark = (
            SparkSession.builder.master("local[1]")
            .appName("validar-switch-candidata")
            .config("spark.ui.enabled", "false")
            .config("spark.driver.bindAddress", "127.0.0.1")
            .config("spark.sql.shuffle.partitions", "1")
            .config("spark.sql.ansi.enabled", "true")
            .getOrCreate()
        )
        spark.sparkContext.setLogLevel("ERROR")
        try:
            for filename, view in [
                ("swt_hnd.tm_c2_ptlfx.csv", "muestra_ptlfx"),
                ("swt_hnd.tm_c2_tlfplus.csv", "muestra_tlfplus"),
            ]:
                (
                    spark.read.option("header", "true")
                    .option("inferSchema", "false")
                    .option("mode", "FAILFAST")
                    .option("nullValue", "NULL")
                    .csv((CSV_DIR / filename).as_uri())
                    .createOrReplaceTempView(view)
                )
            sql = (BASE / "queries" / "01_reconstruir_switch_candidata.spark.sql").read_text(encoding="utf-8")
            sql = sql.replace("swt_hnd.tm_c2_ptlfx", "muestra_ptlfx")
            sql = sql.replace("swt_hnd.tm_c2_tlfplus", "muestra_tlfplus")
            spark.sql(sql)
            result = spark.table("ysera_switch_switch_candidata")
            assert result.columns == columns, "Difieren nombre u orden de las 67 columnas"
            counts = {
                row["terminal"]: row["count"]
                for row in result.groupBy("terminal").count().collect()
            }
            assert counts == {"POS": len(pos), "ATM": len(atm)}, counts
            assert result.count() == len(pos) + len(atm)
            # Evalua todas las expresiones, incluso las no usadas en la agregacion.
            # Solo se almacena un hash numerico; no se imprime el contenido de las filas.
            spark.sql("""
                SELECT sum(cast(hash(*) AS BIGINT)) AS checksum
                FROM ysera_switch_switch_candidata
            """).collect()
            pos_values = [
                (row["prcode"], row["respcode"], str(row["txnamt"]))
                for row in result.where("terminal = 'POS'").select(
                    "prcode", "respcode", "txnamt"
                ).collect()
            ]
            assert Counter(pos_values) == Counter([
                ("102010", "001", "13.000000"),
                ("102010", "060", "13.000000"),
                ("102110", "060", "12.000000"),
            ]), pos_values
            sums = {}
            for label, rows in [("POS", pos), ("ATM", atm)]:
                actual = {
                    row["cur_tran"]: row["sum(txnamt)"]
                    for row in result.where(f"terminal = '{label}'").groupBy(
                        "cur_tran"
                    ).sum("txnamt").collect()
                }
                expected = Counter()
                for row in rows:
                    expected[row["tcrncy_cde"]] += Decimal(row["ttran_amt"]) / 100
                assert actual == dict(expected), (label, actual, expected)
                sums[label] = {currency: str(value) for currency, value in sorted(actual.items())}
            unresolved = result.where(
                "datein IS NOT NULL OR timein IS NOT NULL "
                "OR curn_cdb IS NOT NULL OR cdbamt IS NOT NULL"
            ).count()
            assert unresolved == 0
            invalid_codes = result.where(
                "prcode IS NULL OR prcode NOT RLIKE '^[0-9]{6}$' "
                "OR respcode IS NULL OR respcode NOT RLIKE '^[0-9]{3}$' "
                "OR status IS NULL OR status NOT RLIKE '^[0-9]{4}$'"
            ).count()
            assert invalid_codes == 0
            diagnostics = (BASE / "queries" / "02_validar_switch_candidata.spark.sql").read_text(encoding="utf-8")
            diagnostics = re.sub(r"--[^\n]*", "", diagnostics)
            diagnostics = diagnostics.replace("swt_hnd.tm_c2_ptlfx", "muestra_ptlfx")
            diagnostics = diagnostics.replace("swt_hnd.tm_c2_tlfplus", "muestra_tlfplus")
            diagnostic_count = 0
            for statement in diagnostics.split(";"):
                if statement.strip():
                    spark.sql(statement).collect()
                    diagnostic_count += 1
            report["validacion_spark"] = {
                "ejecutada": True,
                "version": spark.version,
                "ansi_enabled": True,
                "filas_resultado": sum(counts.values()),
                "filas_por_rama": counts,
                "columnas_y_orden_coinciden": True,
                "todas_las_expresiones_evaluadas": True,
                "codigos_formato_correcto": True,
                "sum_txnamt_por_moneda_bajo_hipotesis_divisor_100": sums,
                "campos_sin_regla_quedan_null": True,
                "consultas_diagnostico_ejecutadas": diagnostic_count,
                "equivalencia_historica_demostrada": False,
            }
        finally:
            spark.stop()
    output = BASE / "docs" / "VALIDACION_SWITCH.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
