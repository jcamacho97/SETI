"""Prueba local (PySpark) de nb_sc_banca_pasivos.ipynb y nb_sc_ventas.ipynb con datos SINTETICOS.
Windows: fijar PYSPARK_PYTHON al python que se usa y no ejecutar con `python -I`. No escribe nada (ESCRIBIR = False)."""
import json, os, sys, tempfile
from decimal import Decimal

from pyspark.sql import SparkSession

DIR = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
wh = tempfile.mkdtemp()
spark = (SparkSession.builder.master("local[2]").appName("tsc").config("spark.sql.warehouse.dir", wh)
         .config("spark.ui.enabled", "false").config("spark.sql.shuffle.partitions", "2").getOrCreate())


def mk(nombre, rows, schema):
    spark.createDataFrame(rows, schema).createOrReplaceGlobalTempView(nombre)


mk("target_description_mv", [("1", 1, "A en"), ("1", 2, "Corp"), ("4", 2, "Emp"), ("7", 1, "Mas en"), ("7", 2, "Mas"),
                             ("22", 2, "Priv"), ("99", 2, "Otro")],
   "target_id string, correlativo int, description string")

SEG = ("fechaprimerpago timestamp, numerocuenta string, entidad2 string, empleado string, descripcionproducto string, "
       "numerocertificado string, descripcionplan string, monedapoliza string, descriestadocert string, "
       "sucursal string, numeroidentificacion string, estadocertificado string")   # nombres reales de inx_hnd.vw_movs_banco_inxxu


def seg(f, cta, emp, mon, est, suc, ident):
    from datetime import datetime
    return (datetime.strptime(f.replace("/", "-"), "%Y-%m-%d"), cta, "143500000000", emp, "Vida", "C" + cta, "Plan A", mon,
            est, suc, ident, "A")


mk("vw_movs_banco_inxxu", [
    seg("2026-09-10", "P1", "E123-JUAN PEREZ", "DOLAR", "Activo", "0001-AGENCIA CENTRO", "ID1"),
    seg("2026-09-30", "P2", "-MARIA LOPEZ", "LEMPIRA", "Cancelado", "0500-X", "ID2"),
    seg("2026-08-31", "P3", "E123-JUAN PEREZ", "DOLAR", "Activo", "0001-A", "ID1"),      # antes del mes
    seg("2026-10-01", "P4", "E123-JUAN PEREZ", "DOLAR", "Activo", "0001-A", "ID1"),      # despues de la fecha
    seg("2026-09-01", "P5", "E123-JUAN PEREZ", "EURO", "Activo", "6000-BANCA MAS", "ID1"),  # primer dia del mes: entra
    seg("2026-09-15", "P6", "E555-ZZ", "DOLAR", "Activo", "0500-Y", "ID1"),
], SEG)
mk("customer_legal_id_mv", [("ID1", "C100"), ("ID1", "C100")], "legal_id string, customer_id string")   # repetido: no debe multiplicar
mk("customer", [("C100", "143900000001", "7")], "customer_id string, account_officer string, target string")
mk("customer_other_officer_mv", [("C100", "112300000000", 1), ("C100", "999", 2)],
   "customer_id string, other_officer string, multivalue int")   # nombre real en t24_hnd
mk("dept_acct_officer", [("143900000000", "VTN LC PALENQUE", "A"), ("143900000000", "VIEJO", "I")],
   "dept_acct_officer_id string, name string, status string")
mk("maestro_consolidado", [("E123", "Z1"), ("E999", "Z2"), ("", "Z3")], "CODIGOEMPLEADO string, USUARIORED string")   # nombres reales


def correr(archivo, **over):
    nb = json.load(open(os.path.join(DIR, archivo), encoding="utf-8"))
    g = {"spark": spark, "display": lambda df: df.show(truncate=False)}
    for i, c in enumerate(nb["cells"]):
        if c["cell_type"] == "code":
            try:
                exec("".join(c["source"]), g)
            except Exception:
                print(f"ERROR en {archivo}, celda {i}")
                raise
            g.update({"ESQUEMA": "global_temp", "ESQUEMA_T24": "global_temp", "DESTINO_ESQUEMA": "global_temp",
                      "ESCRIBIR": False, "VISTA_SEGUROS": ["global_temp.vw_movs_banco_inxxu"],
                      "MAESTRO": ["global_temp.maestro_consolidado"], "FECHA_PARAM": "2026-09-30"})
            g.update(over)
    return g


def chk(cond, msg):
    print(("OK   " if cond else "FALLA"), msg)
    if not cond:
        chk.fail = True


chk.fail = False

# ---------------- SC_BANCA_PASIVOS ----------------
g1 = correr("nb_sc_banca_pasivos.ipynb")
b = {r["target_id"]: r["BANCA"] for r in g1["sc_banca_pasivos"].collect()}
print(b)
chk(set(b) == {"1", "4", "7", "22", "99"}, "solo filas con CORRELATIVO 2")
chk(b["1"] == "BANCA CORPORTIVA" and b["4"] == "BANCA EMPRESEARIAL", "textos del original (con sus errores) conservados")
chk(b["7"] == "BANCA MAS" and b["22"] == "BANCA PRIVADA" and b["99"] == "CONSUMO", "BANCA MAS / PRIVADA / CONSUMO por defecto")
chk(len(g1["sc_banca_pasivos"].columns) == 4, "columnas del origen + BANCA")
g1["sc_banca_pasivos"].createOrReplaceGlobalTempView("SC_BANCA_PASIVOS")


def filas(g):
    return {r["COD_PRODUCTO"]: r.asDict() for r in g["sc_ventas"].collect()}


# ---------------- SC_VENTAS: comportamiento del original (BAN.CORRELATIVO = 1) ----------------
print("\n===== SC_VENTAS, BANCA_CORRELATIVO = 1 (original) =====")
g2 = correr("nb_sc_ventas.ipynb")
r = filas(g2)
chk(set(r) == {"P1", "P2", "P5", "P6"}, f"polizas del periodo (P3 y P4 fuera; P5 = primer dia del mes entra): {sorted(r)}")
p1, p2, p5, p6 = r["P1"], r["P2"], r["P5"], r["P6"]
chk(len(g2["sc_ventas"].columns) == 29, f"29 columnas: {len(g2['sc_ventas'].columns)}")
chk(p1["ANCLA"] == "20260930" and str(p1["FECHA_APERTURA"]) == "2026-09-10" and (p1["ANIO"], p1["MES"], p1["DIA"]) == (2026, 9, 10), "ANCLA y fecha")
chk(str(r["P2"]["FECHA_APERTURA"]) == "2026-09-30", "fecha de la columna timestamp fechaprimerpago (limite superior incluido)")
chk(p1["PERFIL"] == "C100", "PERFIL por IDENTIFICACION; legal_id repetido no multiplica filas")
chk(p1["CODIGO_AGENCIA_CLIENTE"] == "112300000000", f"agencia del cliente (correlativo 1): {p1['CODIGO_AGENCIA_CLIENTE']}")
chk(p1["OFICIAL_CLIENTE"] == "143900000001", "OFICIAL_CLIENTE = account_officer")
chk(p1["BANCA_OFICIAL"] == "VTN LC PALENQUE", f"BANCA_OFICIAL (solo STATUS = 'A'): {p1['BANCA_OFICIAL']}")
chk(p1["BANCA_CLIENTE"] is None and p1["TARGET_ID"] is None, "SC_BANCA_PASIVOS solo trae CORRELATIVO 2 y se une con 1: BANCA_CLIENTE queda NULL (la inconsistencia del original)")
chk(p1["OFICIAL_PRODUCTO"] == "JUAN PEREZ" and p1["CODIGO_EMPLEADO"] == "E123", "GetStringSplit del EMPLEADO (parte 2 y parte 1)")
chk(p1["MONEDA"] == "USD" and p2["MONEDA"] == "HNL" and p5["MONEDA"] is None, "MONEDA: DOLAR->USD, LEMPIRA->HNL, otra -> NULL")
chk(p1["STATUS"] == "VIGENTE" and p2["STATUS"] == "CANCELADO", "STATUS")
chk(p1["PRODUCTO"] == "SEGUROS" and p1["SUBPRODUCTO"] == "Vida" and p1["COD_SUBPRODUCTO_2"] == "CP1" and p1["SUBPRODUCTO_2"] == "Plan A", "producto y subproductos")
chk(p1["MONTO_LPS"] == Decimal("0.00") and p1["SALDO_PROMEDIO_LPS"] == Decimal("0.00") and p1["FACTOR_CAMBIO"] == Decimal("0.00"), "montos en 0")
chk(p1["CANAL_ASESOR"] == "AGENCIA CENTRO" and p5["CANAL_ASESOR"] == "BANCA MAS", f"CANAL por SUCURSAL 0001 y 6000: {p1['CANAL_ASESOR']}, {p5['CANAL_ASESOR']}")
chk(p2["CANAL_ASESOR"] == "SIN ASIGNAR", f"maestro_consolidado con PERFIL vacio = SIN ASIGNAR: {p2['CANAL_ASESOR']}")
chk(p6["CANAL_ASESOR"] == "AGENCIA", f"sin coincidencia en maestro: el original cae en ELSE 'AGENCIA' ({p6['CANAL_ASESOR']})")
chk(p2["PERFIL"] is None, "IDENTIFICACION sin cliente: PERFIL NULL")

# ---------------- con las dos opciones ----------------
print("\n===== SC_VENTAS, BANCA_CORRELATIVO = 2 y CORREGIR_PERFIL_NULL = True =====")
g3 = correr("nb_sc_ventas.ipynb", BANCA_CORRELATIVO=2, CORREGIR_PERFIL_NULL=True)
r3 = filas(g3)
chk(r3["P1"]["BANCA_CLIENTE"] == "BANCA MAS" and r3["P1"]["TARGET_ID"] == "7", f"con CORRELATIVO 2 la banca cruza: {r3['P1']['BANCA_CLIENTE']}")
chk(r3["P6"]["CANAL_ASESOR"] == "SIN ASIGNAR", "CORREGIR_PERFIL_NULL: sin coincidencia = SIN ASIGNAR")
chk(set(r3) == set(r), "mismas polizas")

print("\nRESULTADO:", "HAY FALLAS" if chk.fail else "TODO OK")
sys.exit(1 if chk.fail else 0)
