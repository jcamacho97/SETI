# Notebook de Fabric (PySpark): equivalente a "4- Corresponsal_TENGO-KC 1.sql" (corresponsal Tengo / Ficohsa).
# Lee tengo.ft_billpay y tengo.ft_retiros_ficohsa del lakehouse bronze, clasifica (APP / KIOSKOS, incluir / no incluir)
# y une pagos de servicios con retiros (UNION ALL). El resultado es el SELECT final del .sql (con MONTO_USD).
# Pegar cada bloque "# %%" en una celda.

# %% Celda 1: parametros
ORIGEN_LAKEHOUSE = "lh_canales_offload_bronze_dev"   # ajustar si las tablas de tengo estan en otro lakehouse bronze
ORIGEN_ESQUEMA   = "tengo"
ANIOMES          = None      # el .sql usa @FECHA = 202604 (yyyymm, numerico); None = todos los meses
DESTINO_ESQUEMA  = None      # el .sql solo hace SELECT (el INSERT a BI.DBO.BASE_CORRESPONSAL_FICOHSA_TENGO esta comentado)
DESTINO_TABLA    = None      # p. ej. "BASE_CORRESPONSAL_FICOHSA_TENGO"; con valor se escribe una tabla Delta en el lakehouse predeterminado

ORIGEN = f"{ORIGEN_LAKEHOUSE}.{ORIGEN_ESQUEMA}"

# %% Celda 2: cargar tablas y comprobar columnas
from pyspark.sql import functions as F

billpay  = spark.table(f"{ORIGEN}.ft_billpay")
retiros  = spark.table(f"{ORIGEN}.ft_retiros_ficohsa")

# columnas que usa el .sql de cada tabla (T-SQL no distingue mayusculas en nombres; Spark tampoco).
# El filtro usa "aniomes", que es la misma columna "AnioMes" de la lista.
COMUNES = ["trans_id", "tr_id", "tr_type", "tr_state", "tr_last_modified", "fecha", "semana_filtro", "Anio", "anio_semana",
           "AnioMes", "Datecode", "Nombre_Mes", "Semana", "agent_reference", "Agente", "Biller_ref", "Biller_name",
           "reference1", "reference2", "telefono", "Biller", "nombre", "tp_type", "tp_amount", "taza_cambio",
           "taza_cambio_diaria", "Rango_transaccion_usuario", "Costo_transaccion_usuario", "rango_comision_agente",
           "factor_comision_agente", "comision_agente", "factor_comision_biller", "comision_biller", "ag_name",
           "Costo_adicional", "Dia"]
SOLO_BILLPAY = ["rango_comision_biller", "numusu", "service_tr_id"]
SOLO_RETIROS = ["id_beneficiario", "ref_ficohsa"]

def comprobar(df, nombre, columnas):
    tiene = {c.lower() for c in df.columns}
    faltan = [c for c in columnas if c.lower() not in tiene]
    if faltan:
        raise ValueError(f"{nombre} no tiene las columnas {faltan}. Columnas disponibles: {df.columns}")

comprobar(billpay, "ft_billpay", COMUNES + SOLO_BILLPAY)
comprobar(retiros, "ft_retiros_ficohsa", COMUNES + SOLO_RETIROS)

# %% Celda 3: clasificacion (#TEMP1, #TEMP3, #TEMP2 del .sql)
# SQL Server compara texto sin distinguir mayusculas y sin contar espacios finales; se imita con lower(rtrim(...)).
def en(col, valores):
    return F.lower(F.rtrim(F.col(col))).isin([v.lower() for v in valores])

APP = ["Usuarios GO", "Tarjeta Recargable", "Tengo Honduras"]     # "Tengo Honduras" no incluir (comentario del .sql)
identificador_app = F.when(en("ag_name", APP), "APP TENGO").otherwise("KIOSKOS TENGO")

BILLER_REF = ["elga", "elga-deposito", "elga-prestamo", "dnvt", "ficohsa-deprefer", "rap", "tarjetaficohsa",
              "tarjetaficohsausd", "hondutel", "matricula-unah", "admision-unah", "ficohsa-depositos", "ficohsa-deporef",
              "ficohsa-prestamos", "tigo-movil", "tigo-casa", "ficohsaretiros", "bieinm-amsps", "serpub-amsps",
              "indcom-amsps", "reco", "argos", "volumenven-amdc", "dnvt", "multa-transito", "loto",
              "aguas-de-san-pedro", "sanaa-tgu"]
BILLER_NAME = ["Ficohsa Depositos", "Ficohsa Prestamos", "Ficohsa Retiros", "Tarjeta Ficohsa", "Tarjeta Ficohsa USD",
               "Remesas", "Ficohsa-Deprefer"]
servicios_ficohsa = F.when(
    (en("Biller_ref", ["ENEE"]) & en("ag_name", ["Kioskos"]))
    | en("Biller_ref", BILLER_REF)
    | en("Biller_name", BILLER_NAME),
    "INCLUIR FICOHSA").otherwise("NO INCLUIR FICOHSA")

def por_mes(df):
    return df.where(F.col("aniomes").cast("bigint") == int(ANIOMES)) if ANIOMES else df

temp1 = (por_mes(billpay)
         .withColumn("IDENTIFICADOR_APP", identificador_app)
         .withColumn("SERVICIOS_FICOHSA", servicios_ficohsa))
temp3 = temp1.where(F.col("SERVICIOS_FICOHSA") == "INCLUIR FICOHSA")
temp2 = por_mes(retiros).withColumn("IDENTIFICADOR_APP", identificador_app)

# %% Celda 4: BASEFINAL (UNION ALL) y consulta final con MONTO_USD
# Orden y nombres de columnas del .sql. Las columnas que una tabla no tiene van en NULL con el tipo de la otra.
ORDEN = ["trans_id", "tr_id", "tr_type", "tr_state", "tr_last_modified", "fecha", "semana_filtro", "Anio", "anio_semana",
         "AnioMes", "Datecode", "Nombre_Mes", "Semana", "agent_reference", "Agente", "Biller_ref", "Biller_name",
         "reference1", "reference2", "telefono", "Biller", "nombre", "id_beneficiario", "ref_ficohsa", "tp_type",
         "tp_amount", "taza_cambio", "taza_cambio_diaria", "Rango_transaccion_usuario", "Costo_transaccion_usuario",
         "rango_comision_agente", "factor_comision_agente", "comision_agente", "rango_comision_biller",
         "factor_comision_biller", "comision_biller", "ag_name", "Costo_adicional", "Dia", "numusu", "service_tr_id",
         "IDENTIFICADOR_APP", "SERVICIOS_FICOHSA"]

nulo = lambda df, c: F.lit(None).cast(df.schema[c].dataType)

rama_billpay = temp3.select(
    *[(nulo(retiros, c).alias(c) if c in ("id_beneficiario", "ref_ficohsa") else F.col(c).alias(c)) for c in ORDEN])

rama_retiros = (temp2.withColumn("SERVICIOS_FICOHSA", F.lit("INCLUIR FICOHSA")).select(
    *[(nulo(billpay, c).alias(c) if c in ("rango_comision_biller", "numusu", "service_tr_id") else F.col(c).alias(c))
      for c in ORDEN]))

basefinal = rama_billpay.unionByName(rama_retiros)          # UNION ALL

# try_divide devuelve NULL si taza_cambio es 0 (T-SQL daria error de division por cero)
resultado = basefinal.withColumn("MONTO_USD", F.expr("try_divide(tp_amount, taza_cambio)"))
display(resultado)    # display() es de Fabric; fuera de Fabric usar resultado.show()

# %% Celda 5: control (filas de cada rama y total)
n_bill, n_ret = rama_billpay.count(), rama_retiros.count()
n_tot = resultado.count()
print(f"billpay incluido: {n_bill} | retiros: {n_ret} | total: {n_tot} | {'OK' if n_bill + n_ret == n_tot else 'NO COINCIDEN'}")
print("billpay del periodo:", por_mes(billpay).count(), "| incluidas:", n_bill)
resultado.groupBy("IDENTIFICADOR_APP", "SERVICIOS_FICOHSA").count().show()

# %% Celda 6 (opcional): escribir tabla Delta si se definio destino en la celda 1
if DESTINO_ESQUEMA and DESTINO_TABLA:
    destino = f"{DESTINO_ESQUEMA}.{DESTINO_TABLA}"
    spark.sql(f"CREATE SCHEMA IF NOT EXISTS {DESTINO_ESQUEMA}")
    (resultado.write.mode("overwrite").option("overwriteSchema", "true").format("delta").saveAsTable(destino))
    print(f"tabla escrita: {destino} | filas: {spark.table(destino).count()}")
else:
    print("Sin destino definido: el resultado solo se muestra (el .sql original tampoco lo guarda).")
