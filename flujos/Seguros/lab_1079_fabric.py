"""
Laboratorio de diagnostico para los nodos 2522, 1078 y 1079.

Ejecutar como una celda despues de haber construido df_2515, df_2522,
df_n5, df_1553, df_n36, df_1078 y df_1079 en Microsoft Fabric.

El laboratorio es de solo lectura: no modifica los DataFrames del flujo.
"""

from pyspark.sql import functions as F


def _normalizar_codigo(nombre_columna):
    """Normaliza solo para diagnostico: 70, '70 ' y 70.0 se comparan como 70."""
    return F.regexp_replace(
        F.trim(F.col(nombre_columna).cast("string")),
        r"\.0+$",
        "",
    )


def _columna_existente(df, *candidatas):
    for candidata in candidatas:
        if candidata in df.columns:
            return candidata
    raise ValueError(
        "No se encontro ninguna de estas columnas: " + ", ".join(candidatas)
    )


print("=== LAB 1079: conteos del flujo ejecutado ===")
for nombre, dataframe in [
    ("df_2515", df_2515),
    ("df_2522", df_2522),
    ("df_n5", df_n5),
    ("df_n36", df_n36),
    ("df_1078", df_1078),
    ("df_1079", df_1079),
]:
    print(f"{nombre}: {dataframe.count()}")


# ---------------------------------------------------------------------------
# Prueba 1: GroupBy #2522
# KNWF: agrupa por Numero Certificado + Cliente.
# ---------------------------------------------------------------------------
_claves_2522 = ["Numero Certificado", "Cliente"]
_columnas_control_2522 = [
    c
    for c in [
        "Codigo Agencia",
        "Codigo_Agencia",
        "CODIGOAGENCIAT24",
        "Validacion Prima",
        "usuarioIngresoCert",
    ]
    if c in df_2515.columns
]

_agregaciones_2522 = [F.count(F.lit(1)).alias("filas_por_grupo")]
_agregaciones_2522 += [
    F.countDistinct(F.col(c)).alias(f"valores_distintos__{c.replace(' ', '_')}")
    for c in _columnas_control_2522
]

lab_2522_grupos = df_2515.groupBy(*_claves_2522).agg(*_agregaciones_2522)

print("\n=== PRUEBA 1: GroupBy KNIME #2522 ===")
print(f"filas antes: {df_2515.count()}")
print(f"grupos esperados por las claves KNWF: {lab_2522_grupos.count()}")
print(f"filas obtenidas en df_2522: {df_2522.count()}")

display(
    lab_2522_grupos.groupBy("filas_por_grupo")
    .count()
    .orderBy("filas_por_grupo")
)

_columnas_conflicto = [
    f"valores_distintos__{c.replace(' ', '_')}" for c in _columnas_control_2522
]
if _columnas_conflicto:
    _condicion_conflicto = F.greatest(
        *[F.col(c) for c in _columnas_conflicto]
    ) > 1
    lab_2522_conflictos = lab_2522_grupos.filter(_condicion_conflicto)
    print(
        "grupos con valores distintos en columnas criticas:",
        lab_2522_conflictos.count(),
    )
    display(lab_2522_conflictos.orderBy(F.desc("filas_por_grupo")))


# ---------------------------------------------------------------------------
# Prueba 2: cobertura de Codigo Agencia contra INXU.
# Joiner #8 del metanodo 1078:
# left."Codigo Agencia" = right."Codigo INXU".
# ---------------------------------------------------------------------------
_codigo_agencia = _columna_existente(
    df_n5,
    "Codigo Agencia",
    "Codigo_Agencia",
)

lab_inxu_claves = (
    df_1553.select(
        F.trim(F.col("Codigo INXU").cast("string")).alias("__inxu_literal"),
        _normalizar_codigo("Codigo INXU").alias("__inxu_normalizado"),
        F.col("codigo_de_agencia").cast("string").alias("__codigo_inxu"),
    )
    .groupBy("__inxu_literal", "__inxu_normalizado")
    .agg(
        F.first("__codigo_inxu", ignorenulls=True).alias("__codigo_inxu"),
        F.count(F.lit(1)).alias("__filas_inxu"),
    )
)

lab_1078_base = (
    df_n5.withColumn(
        "__codigo_agencia_literal",
        F.trim(F.col(_codigo_agencia).cast("string")),
    )
    .withColumn(
        "__codigo_agencia_normalizado",
        _normalizar_codigo(_codigo_agencia),
    )
)

lab_1078_literal = (
    lab_1078_base.alias("l")
    .join(
        lab_inxu_claves.alias("r"),
        F.col("l.__codigo_agencia_literal") == F.col("r.__inxu_literal"),
        "left",
    )
    .select("l.*", F.col("r.__codigo_inxu").alias("__codigo_inxu_literal"))
)

lab_inxu_normalizado = (
    lab_inxu_claves.groupBy("__inxu_normalizado")
    .agg(
        F.first("__codigo_inxu", ignorenulls=True).alias(
            "__codigo_inxu_normalizado"
        )
    )
)

lab_1078_diagnostico = (
    lab_1078_literal.alias("l")
    .join(
        lab_inxu_normalizado.alias("r"),
        F.col("l.__codigo_agencia_normalizado")
        == F.col("r.__inxu_normalizado"),
        "left",
    )
    .select(
        "l.*",
        F.col("r.__codigo_inxu_normalizado"),
    )
    .withColumn(
        "__codigo_resuelto_literal",
        F.coalesce(
            F.col("__codigo_inxu_literal"),
            F.col("CODIGOAGENCIAT24").cast("string"),
        ),
    )
    .withColumn(
        "__codigo_resuelto_normalizado",
        F.coalesce(
            F.col("__codigo_inxu_normalizado"),
            F.col("CODIGOAGENCIAT24").cast("string"),
        ),
    )
    .withColumn(
        "__resultado_literal",
        F.when(
            F.col("__codigo_inxu_literal").isNotNull(),
            F.lit("1_MATCH_INXU"),
        )
        .when(
            F.col("CODIGOAGENCIAT24").isNotNull(),
            F.lit("2_RESPALDO_T24"),
        )
        .otherwise(F.lit("3_SIN_CODIGO")),
    )
)

print("\n=== PRUEBA 2: Joiner #8 y filtro #41 ===")
display(
    lab_1078_diagnostico.groupBy("__resultado_literal")
    .count()
    .orderBy("__resultado_literal")
)

_solo_por_normalizacion = lab_1078_diagnostico.filter(
    F.col("__codigo_inxu_literal").isNull()
    & F.col("__codigo_inxu_normalizado").isNotNull()
)
print(
    "filas que no cruzan literalmente pero si cruzarian normalizando 70/70.0:",
    _solo_por_normalizacion.count(),
)
display(
    _solo_por_normalizacion.select(
        *_claves_2522,
        _codigo_agencia,
        "__codigo_agencia_literal",
        "__codigo_agencia_normalizado",
        "__codigo_inxu_normalizado",
        "CODIGOAGENCIAT24",
    )
)

lab_sin_codigo = lab_1078_diagnostico.filter(
    F.col("__codigo_resuelto_literal").isNull()
)

print("filas descartadas por el filtro KNIME #41:", lab_sin_codigo.count())
display(
    lab_sin_codigo.groupBy(
        "__codigo_agencia_literal",
        "usuarioIngresoCert",
        "Forma_Ingreso_Seguro",
    )
    .count()
    .orderBy(F.desc("count"))
)

display(
    lab_sin_codigo.select(
        *_claves_2522,
        "descripcion Producto",
        _codigo_agencia,
        "CODIGOAGENCIAT24",
        "usuarioIngresoCert",
        "nombreEmpleado",
        "Forma_Ingreso_Seguro",
    )
)


# ---------------------------------------------------------------------------
# Prueba 3: resultado esperado de #41 y #42 con los datos actuales.
# ---------------------------------------------------------------------------
lab_esperado_1078 = lab_1078_diagnostico.filter(
    F.col("__codigo_resuelto_literal").isNotNull()
    & F.col("Validacion Prima").isNotNull()
)

print("\n=== PRUEBA 3: resultado esperado segun KNWF ===")
print("esperado despues de #41 y #42:", lab_esperado_1078.count())
print("df_1078 real:", df_1078.count())
print("df_1079 real:", df_1079.count())

if lab_esperado_1078.count() == df_1078.count():
    print(
        "CONCLUSION: las reglas #41/#42 explican el conteo actual. "
        "Revise las filas de lab_sin_codigo para determinar por que no se "
        "resuelve su agencia."
    )
else:
    print(
        "CONCLUSION: df_1078 no coincide con la aplicacion literal de las "
        "reglas KNWF; existe una diferencia de implementacion o de ejecucion."
    )
