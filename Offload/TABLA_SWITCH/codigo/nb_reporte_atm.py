# Notebook de Fabric (PySpark): equivalente a la SEGUNDA consulta de "3- QUERY ATM.sql" (la que lee YSERA.SWITCH.SWITCH).
# Lee CAN_OFF_MOV_ATM.SWITCH_HND (lakehouse predeterminado = silver) y los catalogos de
# lh_canales_offload_bronze_dev.sharepoint.cat_* . Pegar cada bloque "# %%" en una celda.
# La PRIMERA consulta del archivo lee otra tabla (HNBNK_T24.ITXN_SWITCH) y no esta cubierta aqui.
# El resultado se escribe en la tabla CAN_OFF_MOV_ATM.MOV_ATM_HND (lakehouse silver, predeterminado del notebook).

# %% Celda 1: parametros
SWITCH         = "CAN_OFF_MOV_ATM.SWITCH_HND"
CAT_LAKEHOUSE  = "lh_canales_offload_bronze_dev"
CAT_ESQUEMA    = "sharepoint"
# (tabla, columna clave) de las listas de SharePoint; ver seccion 15 del BLUEPRINT
CAT_PROCESSING = ("cat_processing_code", "PROCESSING_CODE")              # antes CAT_PROCESSING_CODE.PRCODE
CAT_RESPUESTA  = ("cat_code_response",   "RESPONSE_CODE")                # antes CAT_CODIGO_RESPUESTA.RESPCODE
CAT_RED        = ("cat_red_emisor",      "ACQUIRING_INSTITUTION_CODE")   # antes CAT_RED_EMISOR.ACQINST

DESTINO_LAKEHOUSE = "lh_canales_offload_silver_dev"   # debe ser el lakehouse predeterminado del notebook
DESTINO_ESQUEMA   = "CAN_OFF_MOV_ATM"
DESTINO_TABLA     = "MOV_ATM_HND"
DESTINO           = f"{DESTINO_ESQUEMA}.{DESTINO_TABLA}"

ADQUIRENTE     = "8000"                 # filtro ACQINST = '8000' de la consulta
CAPDATE_DESDE, CAPDATE_HASTA = None, None  # la consulta original usa un mes (yymmdd, p. ej. "260201", "260228"); None = todo el rango
MONTO_COMO_NUMERIC = True                # True imita SUM(CAST(txnamt AS NUMERIC)) de T-SQL: redondea cada monto a entero

# %% Celda 2: cargar tablas y comprobar columnas
from functools import reduce
from pyspark.sql import functions as F

# Proteccion: la escritura (celda 6) va al lakehouse PREDETERMINADO del notebook; si no es el silver, se detiene antes.
try:
    import notebookutils
    predeterminado = notebookutils.runtime.context.get("defaultLakehouseName")
except ImportError:                                      # fuera de Fabric (pruebas locales)
    predeterminado = DESTINO_LAKEHOUSE
if predeterminado != DESTINO_LAKEHOUSE:
    raise RuntimeError(f"El lakehouse predeterminado es '{predeterminado}', debe ser '{DESTINO_LAKEHOUSE}'. "
                       "Fijalo como predeterminado en el panel Lakehouses del notebook y vuelve a ejecutar.")

sw = spark.table(SWITCH)
cats = {}
for tabla, clave in (CAT_PROCESSING, CAT_RESPUESTA, CAT_RED):
    df = spark.table(f"{CAT_LAKEHOUSE}.{CAT_ESQUEMA}.{tabla}")
    if clave.lower() not in [c.lower() for c in df.columns]:
        raise ValueError(f"{tabla} no tiene la columna '{clave}'. Columnas disponibles: {df.columns}")
    cats[tabla] = df
print("columnas del switch:", sw.columns)

# %% Celda 3: reglas de la consulta (el primer WHEN que coincide gana, igual que CASE en T-SQL; sin coincidencia = NULL)
EMISOR = [
    ((8000,), "FICOHSA HN"), ((8006,), "FICOHSA PA"), ((879,), "BANET"), ((3000,), "ATLANTIDA"),
    ((4000,), "VISA"), ((8005,), "BANPAIS"), ((5000,), "MASTERCARD"), ((6000,), "TENGO"),
    ((3001,), "ATLANTIDA"), ((8007,), "FICOHSA GT"), ((8008,), "FICOHSA NI"),
]
TRANSACCIONES = [
    ((100000,), "Retiro Rapido"), ((101100,), "Retiro BCA"), ((100100,), "Retiro BCC"), ((103100,), "Retiro de TC"),
    ((150100,), "Retiro Billetera Tengo"), ((151100,), "Retiro Cupón Tengo"), ((180000,), "Retiro Anticipo de Efectivo Rapido"),
    ((301100,), "Consulta Cta BCA"), ((300100,), "Consulta Cta BCC"), ((303100,), "Consulta saldo TC"),
    ((350000,), "Consulta anticipo Rapida"), ((391104,), "Ultimos Movimientos BCA"), ((390104,), "Ultimos Movimientos BCC"),
    ((401111,), "Transferencias desde BCA a BCA"), ((400111,), "Transferencias desde BCA a BCC"),
    ((400111,), "Transferencias desde BCC a BCA"),      # codigo repetido en el original: nunca se alcanza
    ((400101,), "Transferencias desde BCC a BCC"), ((880004,), "Consulta ENEE"), ((880002,), "Consulta Hondutel"),
    ((880003,), "Consulta TIGO"), ((891104,), "Pago ENEE desde BCA"), ((890104,), "Pago ENEE desde BCC"),
    ((891102,), "Pago Hondutel desde BCA"), ((890102,), "Pago Hondutel desde BCC"), ((891103,), "Pago a Tigo desde BCA"),
    ((890103,), "Pago a Tigo desde BCC"), ((891106,), "Recargas Tigo desde BCA"), ((890106,), "Recargas Tigo desde BCC"),
    ((891108,), "Recargas Claro de BCA"), ((890108,), "Recargas Claro de BCC"), ((451010,), "Donaciones"),
    ((890111, 891111), "Paquetes Tigo y Claro"), ((520000,), "Venta de Seguros"),
]

def caso(col, reglas):
    expr = None
    for codigos, etiqueta in reglas:
        cond = col.isin(list(codigos))
        expr = F.when(cond, etiqueta) if expr is None else expr.when(cond, etiqueta)
    return expr

# T-SQL compara numeros (ISSINST = 879, PRCODE = 100000); aqui se convierte a entero para que '0879' = 879
a_int = lambda c: F.expr(f"try_cast(trim({c}) AS BIGINT)")
prcode_int = F.expr("try_cast(replace(prcode, ' ', '') AS BIGINT)")

# %% Celda 4: consulta
filtrado = sw.where(
    (F.col("status") == "0210")
    & F.col("respcode").isin("001", "000")
    & (F.col("acqinst") == ADQUIRENTE))
if CAPDATE_DESDE and CAPDATE_HASTA:
    filtrado = filtrado.where(F.col("capdate").between(CAPDATE_DESDE, CAPDATE_HASTA))

def clave_cat(tabla, clave, alias):
    # la clave de SharePoint llega como numero; se une como entero con la columna del switch
    return cats[tabla].select(F.expr(f"try_cast({clave} AS BIGINT)").alias(alias)).where(F.col(alias).isNotNull())

# LEFT JOIN a los tres catalogos, como la consulta. No se usa ninguna de sus columnas: solo importa si repiten claves
# (si repiten, multiplican filas igual que en SQL Server).
joined = (filtrado
    .join(clave_cat(*CAT_PROCESSING, "k_prc"), prcode_int == F.col("k_prc"), "left")
    .join(clave_cat(*CAT_RESPUESTA,  "k_rsp"), a_int("respcode") == F.col("k_rsp"), "left")
    .join(clave_cat(*CAT_RED,        "k_acq"), a_int("acqinst") == F.col("k_acq"), "left")
    .join(clave_cat(*CAT_RED,        "k_iss"), a_int("issinst") == F.col("k_iss"), "left"))

monto = F.col("txnamt").cast("decimal(18,0)") if MONTO_COMO_NUMERIC else F.col("txnamt")

reporte = (joined
    .withColumn("FECHA", F.when(F.trim("capdate").rlike("^[0-9]{6}$"), F.to_date(F.trim("capdate"), "yyMMdd")))   # capdate llega como yymmdd (260422 = 2026-04-22); si no tiene 6 digitos queda NULL; NO existe en la consulta original
    .withColumn("EMISOR", caso(a_int("issinst"), EMISOR))
    .withColumn("CAJERO", F.substring("acc_termid", 6, 3))
    .withColumn("TRANSACCIONES", caso(prcode_int, TRANSACCIONES))
    .groupBy("FECHA", "EMISOR", F.col("acceptorname").alias("ACCEPTORNAME"), "CAJERO", F.col("acc_ident").alias("RED"), "TRANSACCIONES")
    .agg(F.count("*").alias("CANTIDAD"), F.sum(monto).alias("MONTO")))

display(reporte)    # display() es de Fabric; fuera de Fabric usar reporte.show()

# %% Celda 5: control (las uniones a los catalogos no deben cambiar el conteo)
antes  = filtrado.count()
despues = reporte.agg(F.sum("CANTIDAD")).first()[0]
print(f"filas filtradas: {antes} | suma de CANTIDAD: {despues} | {'OK' if antes == despues else 'LAS UNIONES DUPLICAN FILAS: revisar claves repetidas en los catalogos'}")
sin_fecha = reporte.where(F.col("FECHA").isNull()).agg(F.sum("CANTIDAD")).first()[0] or 0
print(f"filas del reporte sin FECHA (capdate no se pudo convertir): {sin_fecha}")

# %% Celda 6: escribir el resultado en MOV_ATM_HND (se reconstruye completa en cada corrida)
spark.sql(f"CREATE SCHEMA IF NOT EXISTS {DESTINO_ESQUEMA}")
(reporte.write
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .format("delta")
    .saveAsTable(DESTINO))
print(f"tabla escrita: {DESTINO} | filas: {spark.table(DESTINO).count()}")
