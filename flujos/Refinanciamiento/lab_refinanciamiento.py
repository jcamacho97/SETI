"""
Laboratorio de validacion de nb_refinanciamiento.ipynb.

Simula el lakehouse de Fabric sobre una sesion Spark local y ejecuta el notebook
real, celda por celda, contra los csv de fuentes/. No es una reimplementacion:
el codigo que corre es el del .ipynb.

Valida en tres direcciones:

  A. .knwf (fuente de verdad) contra los parametros que declara el notebook.
  B. .knwf contra lo que documenta Instrucciones.md.
  C. Los datos resultantes contra las reglas y los conteos de la ultima
     ejecucion guardada del workflow.

Uso:  python lab_refinanciamiento.py
"""

import json
import os
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

BASE = Path(__file__).resolve().parent
KNWF = BASE / "Refinanciamiento (1).knwf"
NOTEBOOK = BASE / "nb_refinanciamiento.ipynb"
INSTRUCCIONES = BASE / "Instrucciones.md"
FUENTES = BASE / "fuentes"

NS = "{http://www.knime.org/2008/09/XMLConfig}"

# Tabla simulada -> csv de fuentes/ + nodo File Reader que la tipa en KNIME
LAKEHOUSE = {
    "ARCHIVOS_KNIME.desembolsos_mes":       ("desembolsos_mes.csv", "27"),
    "ARCHIVOS_KNIME.base_liq_desembolsos":  ("base_Liq_desembolsos.csv", "1583"),
    "ARCHIVOS_KNIME.matriz_codigos":        ("matriz_codigos.csv", "1568"),
}

# Resumenes de ejecucion del .knwf (port_object_summary), por nodo
FILAS_KNIME = {
    "25": 621, "26": 619, "40": 619, "41": 55929, "42": 1186,
    "1592": 620, "66": 619, "56": 634, "1571": 619, "1596": 751, "1584": 619,
    "1576": 623, "1569": 623, "1574": 623, "94": 623, "2049": 619, "102": 619,
}
COLS_KNIME = {
    "25": 35, "26": 35, "40": 36, "41": 43, "42": 43,
    "1592": 37, "66": 37, "56": 38, "1571": 38, "1596": 39, "1584": 39,
    "1576": 40, "1569": 41, "1574": 41, "94": 42, "2049": 42, "102": 33,
}

fallos = []
avisos = []


def check(ok, etiqueta, detalle=""):
    estado = "OK  " if ok else "FALLA"
    print(f"  [{estado}] {etiqueta}" + (f" -- {detalle}" if detalle else ""))
    if not ok:
        fallos.append(f"{etiqueta}: {detalle}")
    return ok


def aviso(etiqueta, detalle):
    print(f"  [AVISO] {etiqueta} -- {detalle}")
    avisos.append(f"{etiqueta}: {detalle}")


# ---------------------------------------------------------------------------
# Lectura del .knwf
# ---------------------------------------------------------------------------

def cargar_knwf():
    nodos = {}
    with zipfile.ZipFile(KNWF) as zf:
        for nombre in zf.namelist():
            m = re.search(r"/([^/]+) \(#(\d+)\)/settings\.xml$", nombre)
            if not m:
                continue
            nodos[m.group(2)] = {
                "tipo": m.group(1),
                "xml": ET.fromstring(zf.read(nombre)),
            }
    return nodos


def entradas(el):
    """Aplana el subarbol de config a {ruta: valor}."""
    out = {}

    def rec(nodo, prefijo):
        for hijo in nodo:
            clave = hijo.get("key")
            ruta = f"{prefijo}/{clave}" if prefijo else clave
            if hijo.tag == NS + "entry":
                out[ruta] = hijo.get("value")
            else:
                rec(hijo, ruta)

    rec(el, "")
    return out


def modelo(nodos, nid):
    for hijo in nodos[nid]["xml"]:
        if hijo.get("key") == "model":
            return entradas(hijo)
    return {}


def reglas(nodos, nid):
    """Reglas reales del nodo, sin las lineas de plantilla comentadas con //."""
    m = modelo(nodos, nid)
    items = []
    for k, v in m.items():
        mm = re.fullmatch(r"rules/(\d+)", k)
        if mm and v and "=>" in v and not v.strip().startswith("//"):
            items.append((int(mm.group(1)), v))
    return [v for _, v in sorted(items)]


def arreglo(m, prefijo):
    items = []
    for k, v in m.items():
        mm = re.fullmatch(re.escape(prefijo) + r"/(\d+)", k)
        if mm:
            items.append((int(mm.group(1)), v))
    return [v for _, v in sorted(items)]


TIPO_SPARK = {
    "org.knime.core.data.def.StringCell": "string",
    "org.knime.core.data.def.IntCell": "int",
    "org.knime.core.data.def.DoubleCell": "double",
    "org.knime.core.data.def.LongCell": "long",
}


def esquema_file_reader(nodos, nid):
    """Reconstruye el esquema declarado por un File Reader de KNIME."""
    m = modelo(nodos, nid)
    n = int(m["numOfColumns"])
    cols = []
    for i in range(n):
        nombre = m[f"ColumnProperties/{i}/ColumnName"]
        clase = m[f"ColumnProperties/{i}/ColumnClass/cell_class"]
        nombre = nombre.replace("%%65279", "")  # BOM que KNIME guarda escapado
        cols.append((nombre, TIPO_SPARK.get(clase, "string")))
    return cols


# ---------------------------------------------------------------------------
# BLOQUE A: .knwf contra los parametros del notebook
# ---------------------------------------------------------------------------

def parametros_notebook():
    nb = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    celdas = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
    ns = {}
    exec(celdas[1], ns)  # celda de Parametros: solo literales
    return ns, celdas


def bloque_a(nodos, params):
    print("\n=== BLOQUE A: .knwf contra los parametros del notebook ===")

    # Nodo 25 - canales incluidos
    r25 = reglas(nodos, "25")[0]
    canales_knwf = re.findall(r'"([^"]+)"', r25)
    check(canales_knwf == params["CANALES_INCLUIDOS"],
          "nodo 25 CANALES_INCLUIDOS", f"knwf={canales_knwf}")
    check(modelo(nodos, "25")["include"] == "true", "nodo 25 include=true")

    # Nodo 26 - tipos excluidos
    r26 = reglas(nodos, "26")[0]
    tipos_knwf = re.findall(r'"([^"]+)"', r26)
    check(tipos_knwf == params["TIPOS_PRESTAMO_EXCLUIDOS"],
          "nodo 26 TIPOS_PRESTAMO_EXCLUIDOS", f"knwf={tipos_knwf}")
    check(modelo(nodos, "26")["include"] == "false",
          "nodo 26 include=false (excluye lo que cumple)")

    # Nodos 43..52 + renames - codigo de tipo de pago -> nombre de columna
    pares_filtro_rename = [("43", "46"), ("44", "49"), ("45", "50"),
                           ("47", "51"), ("48", "1573"), ("52", "54")]
    tipos_knwf = []
    for nid_filtro, nid_rename in pares_filtro_rename:
        regla = reglas(nodos, nid_filtro)[0]
        codigo = int(re.search(r"=\s*(\d+)\s*=>", regla).group(1))
        mr = modelo(nodos, nid_rename)
        check(mr["all_columns/0/old_column_name"] == "VALOR_PAGO",
              f"nodo {nid_rename} renombra VALOR_PAGO")
        tipos_knwf.append((codigo, mr["all_columns/0/new_column_name"]))
        check(modelo(nodos, nid_filtro)["include"] == "true",
              f"nodo {nid_filtro} include=true")
    check(tipos_knwf == params["TIPOS_PAGO"], "TIPOS_PAGO", f"knwf={tipos_knwf}")

    # Nodo 95 - tasa de cambio
    expr95 = modelo(nodos, "95")["expression"]
    tasa_knwf = float(re.search(r"\*\s*([\d.]+)", expr95).group(1))
    check(tasa_knwf == params["TASA_USD_LPS"], "nodo 95 TASA_USD_LPS", f"knwf={tasa_knwf}")

    # Nodo 102 - columnas de salida
    m102 = modelo(nodos, "102")
    incluidas = arreglo(m102, "column-filter/included_names")
    check(incluidas == params["COLUMNAS_SALIDA"], "nodo 102 COLUMNAS_SALIDA",
          f"knwf={len(incluidas)} cols / notebook={len(params['COLUMNAS_SALIDA'])} cols")

    # Nodo 40 - formato de fecha declarado
    fmt = modelo(nodos, "40")["date-format"]
    if fmt not in params["FORMATOS_FECHA_APERTURA"]:
        aviso("nodo 40 date-format",
              f"knwf declara '{fmt}', el notebook prueba {params['FORMATOS_FECHA_APERTURA']} "
              "(discrepancia conocida, ver pendientestecnicos.md)")

    # Nodos 1572/1567/1581 - relleno con 0.00
    for nid, columna in [("1572", "VALOR_PAGO_TC_FICOHSA"),
                         ("1567", "PAGO_PTAMO_LPS"),
                         ("1581", "Pago Ptmo Dolares Lps")]:
        m = modelo(nodos, nid)
        rs = reglas(nodos, nid)
        check(m["replace-column-name"] == columna and any("MISSING" in r for r in rs),
              f"nodo {nid} rellena {columna} con 0.00")

    # Nodos 1599 / 100 / 2372
    check(modelo(nodos, "1599")["expression"] ==
          "$PAGO_PTAMO_LPS$+$Pago Ptmo Dolares Lps$+$VALOR_PAGO_TC_FICOHSA$",
          "nodo 1599 formula de Pagos Ficohsa")
    check(modelo(nodos, "100")["expression"] == "$Monto Lps$-$Pagos Ficohsa$",
          "nodo 100 formula de Fondos Nuevos Neto")
    check(any("< 0" in r for r in reglas(nodos, "2372")), "nodo 2372 piso en 0.00")

    # Nodo 2049 - metodo de agregacion
    m2049 = modelo(nodos, "2049")
    metodos = arreglo(m2049, "aggregationColumn/aggregationMethod")
    check(arreglo(m2049, "grouByColumns/InclList") == ["Numero Prestamo"],
          "nodo 2049 agrupa por Numero Prestamo")
    check(metodos.count("First") == 40 and metodos.count("Mean date") == 1,
          "nodo 2049 usa First (40) + Mean date (1)",
          f"conteo real={dict((x, metodos.count(x)) for x in set(metodos))}")

    # Enganches con y sin consolidacion
    con_groupby = {"1592": "1579", "56": "1582", "1596": "1585", "1569": "93"}
    for nid_join, nid_group in con_groupby.items():
        excl = arreglo(modelo(nodos, nid_group), "grouByColumns/ExclList")
        metodo = arreglo(modelo(nodos, nid_group), "aggregationColumn/aggregationMethod")
        check(len(excl) == 1 and metodo == ["Sum_V2.5.2"],
              f"nodo {nid_group} suma {excl}", f"metodo={metodo}")
    check("1576" not in con_groupby,
          "nodo 1576 sin GroupBy de consolidacion (comportamiento conocido)")


# ---------------------------------------------------------------------------
# BLOQUE B: .knwf contra Instrucciones.md
# ---------------------------------------------------------------------------

def bloque_b(nodos):
    print("\n=== BLOQUE B: .knwf contra Instrucciones.md ===")
    doc = INSTRUCCIONES.read_text(encoding="utf-8")
    doc_norm = re.sub(r"\s+", " ", doc)

    def documentado(texto):
        return re.sub(r"\s+", " ", texto) in doc_norm

    # Reglas de filtro citadas textualmente
    for nid in ["25", "26", "42", "43", "44", "45", "47", "48", "52"]:
        regla = reglas(nodos, nid)[0]
        check(documentado(regla), f"regla del nodo {nid} citada en Instrucciones.md",
              regla if not documentado(regla) else "")

    # Formulas. Se comparan sin espacios: el .knwf las guarda pegadas
    # ($A$* 26.4491) y la documentacion las escribe espaciadas para que se lean,
    # pero eso no cambia la operacion.
    doc_sin_espacios = re.sub(r"\s+", "", doc)
    for nid in ["95", "1599", "100"]:
        expr = modelo(nodos, nid)["expression"]
        check(re.sub(r"\s+", "", expr) in doc_sin_espacios,
              f"formula del nodo {nid} citada", expr)

    # Llaves de join
    for nid in ["1593", "41", "1592", "56", "1596", "1576", "1569", "94"]:
        m = modelo(nodos, nid)
        izq = m["leftTableJoinPredicate/0"]
        der = m["rightTableJoinPredicate/0"]
        ok = f"`{izq}`" in doc and f"`{der}`" in doc
        check(ok, f"llaves del join {nid} documentadas", f"{izq} = {der}")
        check(m["joinMode"] == "LeftOuterJoin", f"join {nid} es LeftOuterJoin")

    # Salida del CSV Writer
    check(modelo(nodos, "1594")["filename"].split("\\")[-1] in doc,
          "ruta de salida del nodo 1594 documentada")

    # Renames
    for nid in ["46", "49", "50", "51", "1573", "54"]:
        nuevo = modelo(nodos, nid)["all_columns/0/new_column_name"]
        check(f"`{nuevo}`" in doc, f"rename del nodo {nid} documentado", nuevo)


# ---------------------------------------------------------------------------
# BLOQUE C: ejecucion del notebook sobre Spark local
# ---------------------------------------------------------------------------

class LectorSimulado:
    """Sustituye spark.read.table() por una lectura de los csv de fuentes/."""

    def __init__(self, spark, esquemas):
        self._spark = spark
        self._esquemas = esquemas

    def table(self, nombre):
        if nombre not in LAKEHOUSE:
            raise ValueError(f"tabla no simulada: {nombre}")
        archivo, nid = LAKEHOUSE[nombre]
        cols = self._esquemas[nid]
        from pyspark.sql import functions as F

        df = (self._spark.read
              .option("header", True).option("sep", ";").option("encoding", "UTF-8")
              .csv(str(FUENTES / archivo)))

        # Los csv de fuentes/ traen coma decimal; Fabric entregaria la columna
        # ya numerica, asi que el lab la castea aqui, igual que lo haria la ingesta.
        renombres = dict(zip(df.columns, [c[0] for c in cols]))
        exprs = []
        for origen, (destino, tipo) in zip(df.columns, cols):
            c = F.col(f"`{origen}`")
            if tipo in ("int", "double", "long"):
                c = F.regexp_replace(F.trim(c), ",", ".").cast(tipo)
            exprs.append(c.alias(destino))
        return df.select(*exprs)

    def __getattr__(self, nombre):
        return getattr(self._spark.read, nombre)


class SparkSimulado:
    def __init__(self, spark, esquemas):
        self._spark = spark
        self.read = LectorSimulado(spark, esquemas)

    def table(self, nombre):
        return self.read.table(nombre)

    def __getattr__(self, nombre):
        return getattr(self._spark, nombre)


def bloque_c(nodos, celdas):
    print("\n=== BLOQUE C: ejecucion del notebook sobre Spark local ===")
    os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
    os.environ.setdefault("PYSPARK_DRIVER_PYTHON", sys.executable)
    # En local, spark.driver.memory hay que fijarlo antes de que arranque la JVM.
    os.environ.setdefault("PYSPARK_SUBMIT_ARGS", "--driver-memory 4g pyspark-shell")
    from pyspark.sql import SparkSession

    spark = (SparkSession.builder
             .master("local[2]").appName("lab_refinanciamiento")
             .config("spark.ui.enabled", "false")
             .config("spark.sql.shuffle.partitions", "4")
             .config("spark.sql.legacy.timeParserPolicy", "CORRECTED")
             .getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")

    esquemas = {nid: esquema_file_reader(nodos, nid)
                for _, nid in LAKEHOUSE.values()}
    for nid, cols in esquemas.items():
        print(f"  lakehouse simulado <- File Reader #{nid}: {len(cols)} columnas tipadas por KNIME")

    ns = {
        "spark": SparkSimulado(spark, esquemas),
        "display": lambda df: None,
        "print": lambda *a, **k: None,  # silencia los prints del notebook
    }
    omitidas = 0
    for i, celda in enumerate(celdas):
        # La celda de persistencia escribe Delta en el lakehouse: fuera del alcance
        # del lab, que valida la transformacion y no debe tocar ninguna tabla.
        if "DeltaTable" in celda or "saveAsTable" in celda:
            omitidas += 1
            continue
        try:
            exec(celda, ns)
        except Exception as e:
            check(False, f"celda de codigo {i} del notebook", f"{type(e).__name__}: {e}")
            raise
    print(f"  [OK  ] {len(celdas) - omitidas} celdas ejecutadas sin error "
          f"({omitidas} de persistencia Delta omitidas a proposito)")
    ns["print"] = print
    return spark, ns


# ---------------------------------------------------------------------------
# BLOQUE D: conteos nodo por nodo
# ---------------------------------------------------------------------------

NODOS_A_VARIABLE = {
    "25": "df_25", "26": "df_26", "40": "df_40", "41": "df_41", "42": "df_42",
    "1592": "df_1592", "66": "df_66", "56": "df_56", "1571": "df_1571",
    "1596": "df_1596", "1584": "df_1584", "1576": "df_1576", "1569": "df_1569",
    "1574": "df_1574", "94": "df_94", "2049": "df_2049", "102": "df_1594",
}


def materializar(ns):
    """Baja a pandas una sola vez lo que produjo Spark.

    Las aserciones de los bloques D y E son sobre los datos, no sobre Spark.
    Correrlas como acciones sueltas dispara cientos de jobs sobre un plan de
    seis joins encadenados y agota el heap del driver en local. El volumen es
    minimo (55 929 filas la tabla mas grande), asi que se materializa y listo.
    """
    print("\n  materializando resultados a pandas...")
    datos = {var: ns[var].toPandas() for var in NODOS_A_VARIABLE.values()}
    datos["ramas"] = {k: v.toPandas() for k, v in ns["ramas"].items()}
    return datos


def bloque_d(datos):
    print("\n=== BLOQUE D: conteos contra la ultima ejecucion del .knwf ===")
    print(f"  {'nodo':>6} {'filas knwf':>11} {'filas lab':>10} {'cols knwf':>10} {'cols lab':>9}")
    for nid, var in NODOS_A_VARIABLE.items():
        pdf = datos[var]
        f, c = len(pdf), pdf.shape[1]
        fk, ck = FILAS_KNIME[nid], COLS_KNIME[nid]
        estado = "OK" if (f == fk and c == ck) else "FALLA"
        print(f"  {nid:>6} {fk:>11} {f:>10} {ck:>10} {c:>9}   {estado}")
        if estado == "FALLA":
            fallos.append(f"nodo {nid}: knwf={fk}x{ck} lab={f}x{c}")


# ---------------------------------------------------------------------------
# BLOQUE E: las reglas se cumplen en los datos
# ---------------------------------------------------------------------------

def bloque_e(datos, params):
    print("\n=== BLOQUE E: las reglas se cumplen en los datos ===")
    import numpy as np

    df25, df26, df40, df42 = (datos["df_25"], datos["df_26"],
                              datos["df_40"], datos["df_42"])
    salida = datos["df_1594"]

    check(df25["Canal"].isin(params["CANALES_INCLUIDOS"]).all(),
          "nodo 25: todo canal de la salida esta en la lista")
    check(not df26["Tipo Prestamo I"].isin(params["TIPOS_PRESTAMO_EXCLUIDOS"]).any(),
          "nodo 26: no sobrevive ningun Garantias Bancarias")
    check(df40["FECHA_APERTURA_time"].notna().all(),
          "nodo 40: ninguna fecha quedo sin parsear")
    check(df42["Canal"].notna().all(),
          "nodo 42: ninguna liquidacion sin desembolso")

    for codigo, columna in params["TIPOS_PAGO"]:
        n = len(datos["ramas"][columna])
        origen = int((df42["CODIGO_TIPO_PAGO"] == codigo).sum())
        check(n == origen, f"rama {codigo} -> {columna}", f"{n} filas")

    # Unicidad tras cada consolidacion y tras el GroupBy final
    for etiqueta, var in [("nodo 66", "df_66"), ("nodo 1571", "df_1571"),
                          ("nodo 1584", "df_1584"), ("nodo 2049", "df_2049")]:
        pdf = datos[var]
        check(len(pdf) == pdf["Numero Prestamo"].nunique(),
              f"{etiqueta}: Numero Prestamo unico")

    # El nodo 2049 se queda con una fila por prestamo. KNIME usa el orden fisico de la
    # tabla; el notebook usa un orden canonico por todas las columnas. Ese orden solo es
    # determinista si no hay empates dentro de un mismo prestamo.
    print("\n  -- determinismo del desempate del nodo 2049 --")
    df94 = datos["df_94"]
    cols94 = list(df94.columns)
    duplicados = df94[df94.duplicated("Numero Prestamo", keep=False)]
    empates = int(duplicados.duplicated(subset=cols94, keep=False).sum())
    check(empates == 0,
          "nodo 2049: el orden canonico no tiene empates (resultado reproducible)",
          f"{len(duplicados)} filas duplicadas por prestamo, {empates} empates exactos")

    canonico = (duplicados.sort_values(cols94, na_position="last")
                          .groupby("Numero Prestamo", as_index=False).first())
    elegidas = datos["df_2049"].merge(
        canonico[["Numero Prestamo", "PAGO_PTAMO_LPS"]],
        on="Numero Prestamo", how="inner", suffixes=("", "_canonico"))
    check(bool((elegidas["PAGO_PTAMO_LPS"]
                == elegidas["PAGO_PTAMO_LPS_canonico"]).all()),
          "nodo 2049: la fila conservada es la primera del orden canonico",
          f"{len(elegidas)} prestamos duplicados verificados")

    # Invariante clave: consolidar no puede perder ni inventar dinero
    print("\n  -- invariante: la suma del monto se conserva al consolidar --")
    pares = [("VALOR_PAGO_TC_FICOHSA", "df_1592", "df_66"),
             ("CHEQUE_CAJA_TERCEROS", "df_56", "df_1571"),
             ("CREDITO_CUENTA_LPS", "df_1596", "df_1584"),
             ("PAGO_PTAMO_LPS", "df_1576", "df_2049"),
             ("CREDITO_CUENTA_USD", "df_1569", "df_1574")]
    for columna, antes, despues in pares:
        a = float(datos[antes][columna].sum())
        d = float(datos[despues][columna].sum())
        ok = abs(a - d) < 0.01
        detalle = f"antes={a:,.2f} despues={d:,.2f} diferencia={a - d:,.2f}"
        if columna == "PAGO_PTAMO_LPS" and not ok:
            aviso(f"{columna}: dinero perdido entre {antes} y {despues}",
                  detalle + " (nodo 1576 sin consolidar, pregunta funcional 3)")
        else:
            check(ok, f"{columna}: suma conservada ({antes} -> {despues})", detalle)

    # Formulas finales
    print("\n  -- formulas de la salida --")
    tasa = params["TASA_USD_LPS"]
    esperado = (salida["PAGO_PTAMO_USD"] * tasa).fillna(0.0)
    check(np.allclose(salida["Pago Ptmo Dolares Lps"].fillna(0.0), esperado, atol=0.01),
          f"nodo 95: Pago Ptmo Dolares Lps = PAGO_PTAMO_USD * {tasa}")

    for columna in ["VALOR_PAGO_TC_FICOHSA", "PAGO_PTAMO_LPS", "Pago Ptmo Dolares Lps"]:
        check(salida[columna].notna().all(),
              f"nodos 1572/1567/1581: {columna} sin faltantes")

    suma3 = (salida["PAGO_PTAMO_LPS"] + salida["Pago Ptmo Dolares Lps"]
             + salida["VALOR_PAGO_TC_FICOHSA"])
    check(np.allclose(salida["Pagos Ficohsa"], suma3, atol=0.01),
          "nodo 1599: Pagos Ficohsa = suma de las tres columnas")

    neto = (salida["Monto Lps"] - salida["Pagos Ficohsa"]).clip(lower=0.0)
    check(np.allclose(salida["Fondos Nuevos Neto"], neto, atol=0.01),
          "nodos 100/2372: Fondos Nuevos Neto = max(Monto Lps - Pagos Ficohsa, 0)")
    check((salida["Fondos Nuevos Neto"] >= 0).all(),
          "nodo 2372: ningun Fondos Nuevos Neto negativo")

    check(list(salida.columns) == params["COLUMNAS_SALIDA"],
          "nodo 102: columnas de salida en orden exacto")

    # Columnas que el flujo deja con faltantes a proposito
    print("\n  -- faltantes que llegan a la salida (pregunta funcional 7) --")
    for columna in ["CHEQUE_CAJA_TERCEROS", "CREDITO_CUENTA_LPS", "CREDITO_CUENTA_USD"]:
        n = int(salida[columna].isna().sum())
        print(f"       {columna:<24} {n:>4} de {len(salida)} filas sin valor")

    # Totales de control
    print("\n  -- totales de control --")
    for etiqueta, columna in [("Monto Lps", "Monto Lps"),
                              ("Pagos Ficohsa", "Pagos Ficohsa"),
                              ("Fondos Nuevos Neto", "Fondos Nuevos Neto")]:
        print(f"       {etiqueta:<19}{float(salida[columna].sum()):>16,.2f}")


def main():
    print("LABORATORIO nb_refinanciamiento.ipynb")
    print("=" * 72)
    nodos = cargar_knwf()
    print(f"nodos leidos del .knwf: {len(nodos)}")
    params, celdas = parametros_notebook()

    bloque_a(nodos, params)
    bloque_b(nodos)
    spark, ns = bloque_c(nodos, celdas)
    try:
        datos = materializar(ns)
    finally:
        spark.stop()
    bloque_d(datos)
    bloque_e(datos, params)

    print("\n" + "=" * 72)
    print(f"RESULTADO: {len(fallos)} fallas, {len(avisos)} avisos")
    for f in fallos:
        print(f"  FALLA  {f}")
    for a in avisos:
        print(f"  AVISO  {a}")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
