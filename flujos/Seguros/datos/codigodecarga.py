# Welcome to your new notebook
# Type here in the cell editor to add code!
from pyspark.sql.functions import col
import re
import unicodedata

# Ruta del archivo CSV dentro del Lakehouse
ruta_csv = "Files/Archivos_Knime/colocacion_paf.csv"
#lh_canales_productividadAgencia_silver.ARCHIVOS_KNIME.FrecuenciaPagoPrima
# Función para limpiar nombres de columnas
def limpiar_columna(nombre):
    nombre = nombre.strip()

    # Quitar tildes
    nombre = unicodedata.normalize("NFKD", nombre)
    nombre = "".join(c for c in nombre if not unicodedata.combining(c))

    # Reemplazar espacios por _
    nombre = re.sub(r"\s+", "_", nombre)

    # Eliminar caracteres realmente inválidos (mantiene letras, números y _)
    nombre = re.sub(r"[^A-Za-z0-9_]", "", nombre)

    # Eliminar múltiples _
    nombre = re.sub(r"_+", "_", nombre)

    # Eliminar _ al inicio y al final
    nombre = nombre.strip("_")

    # Si inicia con número
    if re.match(r"^[0-9]", nombre):
        nombre = f"col_{nombre}"

    return nombre[:128]

# Leer CSV
df = (
    spark.read
        .option("header", "true")
        .option("inferSchema", "true")
        .option("sep", ",")
        .option("encoding", "UTF-8")
        .csv(ruta_csv)
)

# Limpiar nombres de columnas
columnas = [limpiar_columna(c) for c in df.columns]

df_limpio = df.toDF(*columnas)

display(df_limpio)

# Crear tabla Delta
df_limpio.write \
    .mode("overwrite") \
    .format("delta") \
    .saveAsTable("lh_canales_productividadAgencia_silver.ARCHIVOS_KNIME.colocacion_paf")