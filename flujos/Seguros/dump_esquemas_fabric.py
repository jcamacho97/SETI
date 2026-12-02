# Solo lee esquemas -- no escribe nada, no toca ninguna tabla. Correr en Fabric y pegar
# la salida completa para ajustar datos_prueba_fabric.py (y de paso cerrar los pendientes
# de "verificar tipos de columna" que estaban anotados en pendientestecnicos.md).

TABLAS = [
    "ARCHIVOS_KNIME.cobranzas",
    "ARCHIVOS_KNIME.cobranzasii",
    "ARCHIVOS_KNIME.aperturas1",
    "ARCHIVOS_KNIME.frecuenciapagoprima",
    "ARCHIVOS_KNIME.maestro_consolidado",
    "ARCHIVOS_KNIME.id",
    "ARCHIVOS_KNIME.historico_seguros",
    "ARCHIVOS_KNIME.inxu",
    "ARCHIVOS_KNIME.rezago_seguro_auto",
    "ARCHIVOS_KNIME.id_t24",
    "ARCHIVOS_KNIME.colocacion_auto",
    "lh_canales_productividadAgencia_silver.ARCHIVOS_KNIME.colocacion_paf",
    "lh_canales_productividadAgencia_silver.ARCHIVOS_KNIME.cobranza_paf",
]

for tabla in TABLAS:
    print(f"\n===== {tabla} =====")
    try:
        df = spark.table(tabla)
        for f in df.schema.fields:
            print(f"  {f.name}: {f.dataType.simpleString()}  (nullable={f.nullable})")
    except Exception as e:
        print(f"  ERROR leyendo esta tabla: {e}")

print("\n\nCopiar toda la salida de arriba y pegarla en el chat.")
