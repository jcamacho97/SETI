# Welcome to your new notebook
# Type here in the cell editor to add code!
import re
import unicodedata

ruta_csv = "Files/Referidos_Canales_Alternos/Listado de agencias - ATM.csv"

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
# real de KNIME (nodo 2441) tiene MissValuePattern="?" en sus columnas -- se agrega
# nullValue="?" (mismo hallazgo que en carga_base_canales_alternos.py).
df = (
    spark.read
        .option("header", "true")
        .option("inferSchema", "true")
        .option("sep", ",")
        .option("encoding", "windows-1252")
        .option("nullValue", "?")
        .csv(ruta_csv)
)

columnas = [limpiar_columna(c) for c in df.columns]
df_limpio = df.toDF(*columnas)

display(df_limpio)

df_limpio.write \
    .mode("overwrite") \
    .format("delta") \
    .saveAsTable("ARCHIVOS_KNIME.listado_agencias_atm")
