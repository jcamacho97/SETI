# Welcome to your new notebook
# Type here in the cell editor to add code!
import re
import unicodedata

ruta_csv = "Files/Referidos_Canales_Alternos/Base_Canales_Alternos.csv"

def limpiar_columna(nombre):
    nombre = nombre.strip().lstrip("﻿")
    nombre = unicodedata.normalize("NFKD", nombre)
    nombre = "".join(c for c in nombre if not unicodedata.combining(c))
    nombre = re.sub(r"\s+", "_", nombre)
    nombre = re.sub(r"[^A-Za-z0-9_]", "", nombre)
    nombre = re.sub(r"_+", "_", nombre)
    nombre = nombre.strip("_")
    if re.match(r"^[0-9]", nombre):
        nombre = f"col_{nombre}"
    return nombre[:128]

# CORREGIDO (2026-09-18, validado contra Referidos_Canales_Alternos.knwf): el File Reader
# real de KNIME (nodo 2417) tiene MissValuePattern="?" en TODAS sus columnas -- "?" es el
# valor faltante real, no "NULL". Confirmado con datos reales (pruebas de validacion/Base
# Canales Alternos.csv + Node 2420.csv): filas con COD_AGENCIA="?" en el origen SI llegan
# rellenas con CODIGOAGENCIAT24 en la salida real de KNIME (Rule Engine nodo 2433), lo que
# solo pasa si "?" se interpreta como faltante en la lectura. "NULL" tambien se deja como
# nulo por compatibilidad con una muestra anterior que traia ese texto literal.
df = (
    spark.read
        .option("header", "true")
        .option("inferSchema", "true")
        .option("sep", ",")
        .option("encoding", "UTF-8")
        .option("nullValue", "?")
        .csv(ruta_csv)
)

columnas = [limpiar_columna(c) for c in df.columns]
df_limpio = df.toDF(*columnas)
df_limpio = df_limpio.withColumn("Fecha", df_limpio["Fecha"].cast("string"))

from pyspark.sql.functions import when, col as _col
for _c in df_limpio.columns:
    df_limpio = df_limpio.withColumn(_c, when(_col(_c) == "NULL", None).otherwise(_col(_c)))

display(df_limpio)

df_limpio.write \
    .mode("overwrite") \
    .format("delta") \
    .saveAsTable("ARCHIVOS_KNIME.base_canales_alternos")
