"""Prueba local (PySpark) del notebook nb_txns_caja_01_05.ipynb con datos SINTETICOS.
Windows: fijar PYSPARK_PYTHON al python que se usa y no ejecutar con `python -I`.
"""
import json, os, sys, tempfile
from decimal import Decimal
from pyspark.sql import SparkSession

DIR = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
wh = tempfile.mkdtemp()
spark = (SparkSession.builder.master("local[2]").appName("t0105")
         .config("spark.sql.warehouse.dir", wh).config("spark.ui.enabled", "false")
         .config("spark.sql.shuffle.partitions", "2").getOrCreate())


def mk(nombre, cols, rows, schema=None):
    spark.createDataFrame(rows, schema or ", ".join(f"{c} string" for c in cols)).createOrReplaceGlobalTempView(nombre)


# ---------- script 02 (igual que la prueba del notebook 02) ----------
FT_COLS = ["funds_transfer_id", "cal_funds_transfer_id", "tfs_reference", "date_time", "processing_date", "transaction_type",
           "cal_inputter", "debit_currency", "credit_currency", "credit_acct_no", "debit_acct_no", "debit_customer",
           "credit_customer", "loc_amt_debited", "loc_amt_credited", "charged_customer"]


def ft(i, tfs, dt, pd, tipo, inp, cr, db, amt, chg):
    return (i, "CAL" + i, tfs, dt, pd, tipo, inp, "HNL", "HNL", cr, db, "D", "C", amt, amt, chg)


mk("funds_transfer", FT_COLS, [
    ft("FT1;1", "TFS1", "2608192156", "20260820", "AC", "USER1", "200", "300", "70.00", ""),
    ft("FT2;1", None, "2026-09-29 01:29:00.0000000", "2026-09-29 00:00:00.0000000", "ACRV", "ATM", "200", "300", "5.00", None),
    ft("FT3;1", None, "2026-09-29 01:29:00.0000000", "2026-09-29 00:00:00.0000000", "ACAA", None, "300", "200", "9.50", ""),
    ft("FT4;1", None, "2501011200", "20250101", "AC", "USER1", "200", "300", "1.00", None),
    ft("FT5;1", None, "2608192156", "20260820", "AC", "hn.itkios", "200", "300", "1.00", None),
    ft("FT6;1", None, "2608200507", "20260820", "XXXX", "USER2", "GL1", "GL2", "abc", None),
    ft("FT7;1", None, "2608200600", "20260820", "ACRV", "USER1", "555", "555", "2.00", None),   # cuenta cerrada; tipo solo con correlativo 1
    ft("FT8;1", None, "2608200601", "20260820", "AC", "USER1", "556", "556", "3.00", None),     # cuenta con fecha vacia = abierta
])
mk("account", ["account_id", "other_officer", "customer", "category", "closure_date"], [
    ("200", "112300000000", "C200", "6001", ""), ("300", "", "C300", "1000", ""), ("999", "100", "C999", "1900", ""),
    ("555", "112300000000", "C555", "6001", ""), ("556", "112300000000", "C556", "6001", "")])
mk("account_closed", ["account", "fecha_cancelacion_real", "fecha_cancelacion"], [
    ("555", "20260815", "20260816"), ("556", "", ""), ("999", "20260301", "20260302")])
mk("teller_financial_services_local_ref",
   ["teller_financial_services_id", "lr_agency_code", "client_id", "credit_card_num"],
   [("TFS1", Decimal("143500000000"), "CL1", "CC1"), ("TFS5", Decimal("143500000000"), "CL5", None)],
   "teller_financial_services_id string, lr_agency_code decimal(20,0), client_id string, credit_card_num string")
mk("funds_transfer_local_ref", ["funds_transfer_id", "lr_other_offcer", "lr_ag_client_id", "cut_off_date", "ingest_date", "ingest_type"], [
    ("FT1;1", None, None, "2026-08-20", None, None),
    ("FT1;1", "115200000000", "ag1", "2026-10-12", "2026-10-28", "BACKFILL"),
    ("FT3;1", None, None, "2026-10-12", "2026-10-28", "BACKFILL")])
mk("latam_ag_contract_description_mv", [], [("AG1", 1, "Cobranza X"), ("AG1", 2, "Otra")],
   "latam_ag_contract_id string, correlativo int, description string")
mk("ft_txn_type_condition_description_mv", [], [
    ("AC", 1, "Account Transfer"), ("AC", 2, "Transferencia"),
    ("ACAA", 1, "Comision Finiquito de prÃ©stamo"), ("ACAA", 2, "Comision Finiquito de prÃ©stamo"),
    ("ACRV", 1, "Reversal")], "ft_txn_type_condition_id string, correlativo int, description string")

# ---------- script 01 (ventanilla) ----------
TL_COLS = ["teller_id", "cal_teller_id", "tfs_reference", "date_time", "transaction_code", "cal_inputter", "dr_cr_marker",
           "currency_1", "currency_2", "account_1", "account_2", "amount_local_1", "amount_local_2", "customer_1", "customer_2"]


def tl(i, tfs, dt, cod, inp, c1, c2, amt="10.50"):
    return (i, "CAL" + i, tfs, dt, cod, inp, "D", "HNL", "HNL", "A1", "A2", amt, amt, c1, c2)


mk("teller", TL_COLS, [
    tl("T1", "TFS1", "2608192156", "35", "USER1", "C1", None),               # remesas, agencia por local_ref
    tl("T2", None, "2026-09-29 01:29:00.0000000", "2", "USER1", None, "C2"),  # OMITIR por codigo; sin local_ref
    tl("T3", None, "2501011200", "35", "USER1", "C1", None),                  # fuera de la ventana
    tl("T4", None, "2608200507", "17", "USER2", "C1", None),                  # general, pero agencia a omitir
    tl("T5", "TFS5", "2608200508", "ZZZ", None, None, None),                  # sin regla; cliente por TFS; CAL_INPUTTER nulo
    tl("T6", None, "2608200509", "ACCU", "USER3", "C9", None),                # agencia a omitir pero ACCU exceptuado
    tl("T7", None, "2608200510", "996", "USER3", "C1", None),                 # 996: GIROSB en 03, sin regla en 04
])
mk("teller_local_ref", ["teller_id", "lr_agency_code", "lr_pay_code", "lr_ag_client_id", "cut_off_date", "ingest_date"], [
    ("T1", "100100000000", "PAY1", "ag1", "2026-08-20", None),
    ("T1", "115200000000", "PAY2", "ag1", "2026-10-12", "2026-10-28"),      # duplicado: gana la mas reciente
    ("T4", "116700000000", None, None, "2026-08-20", None),
    ("T6", "116700000000", None, None, "2026-08-20", None)])
mk("teller_transaction_desc_mv", [], [
    ("35", 1, "Remittance"), ("35", 2, "Remesa"),
    ("2", 1, "Solo ingles prÃ©stamo"), ("17", 2, "General"), ("ACCU", 1, "Transfer")],
   "teller_transaction_id string, correlativo int, `desc` string")
mk("tbl_agencias_2018m9", ["codigoagencia", "nombre_agencia", "zona_agencia", "clasificacion", "latitud", "longitud"], [
    ("100100000000", "Agencia Uno", "Z1", "TIPO A", "14.1", "-87.2"),
    ("115200000000", "Agencia Dos", "Z2", "TIPO B", "14.2", "-87.3"),
    ("115200000000", "Repetida", "Z9", "TIPO B", "0", "0")])  # clave repetida: no debe multiplicar filas
mk("bd_cliente_ss", ["customer_id", "clasificacion_cliente"], [("C1", "ORO"), ("C2", "PLATA")])


def correr(n):
    nb = json.load(open(os.path.join(DIR, f"nb_txns_caja_0{n}.ipynb"), encoding="utf-8"))
    g = {"spark": spark, "display": lambda df: df.show(truncate=False)}
    for i, c in enumerate(nb["cells"]):
        if c["cell_type"] == "code":
            try:
                exec("".join(c["source"]), g)
            except Exception:
                print(f"ERROR en nb 0{n}, celda {i}")
                raise
            # parametros de la prueba: todo vive en global_temp y no se escribe
            g["ESQUEMA"] = "global_temp"
            g["DESTINO_ESQUEMA"] = "global_temp"
            g["ESCRIBIR"] = False
            g["TABLAS_REF"] = {"agencias": ["global_temp.tbl_agencias_2018m9"], "clientes": ["global_temp.bd_cliente_ss"]}
    return g


def publicar(nombre, df):
    """Pasa el resultado al siguiente notebook como vista temporal (el plan ya esta resuelto, no hay ciclo)."""
    df.createOrReplaceGlobalTempView(nombre)


g1 = correr(1)
publicar("MOVIMIENTOS_AGN01", g1["agn01"])
g2 = correr(2)
publicar("MOVIMIENTOS_AGN07", g2["agn07"])
g3 = correr(3)
publicar("MOVIMIENTOS_AGN01", g3["agn01"])
g4 = correr(4)
publicar("MOVIMIENTOS_AGN08", g4["agn08"])
g5 = correr(5)

g = {"agn01_base": g1["agn01"], "agn01": g3["agn01"], "agn08": g4["agn08"], "agn07": g2["agn07"]}
r1 = {r["CODIGO_BASE_ID"]: r.asDict() for r in g["agn01"].collect()}
r8 = {r["CODIGO_BASE_ID"]: r.asDict() for r in g["agn08"].collect()}
r7 = {r["CODIGO_BASE_ID"]: r.asDict() for r in g["agn07"].collect()}


def chk(cond, msg):
    print(("OK   " if cond else "FALLA"), msg)
    if not cond:
        chk.fail = True


chk.fail = False
print("\n===== AGN01 =====", sorted(r1))
chk(set(r1) == {"T1", "T2", "T4", "T5", "T6", "T7"}, "AGN01: T3 (fuera de fechas) excluida; T1 no se multiplica por local_ref duplicado")
t1, t2, t4, t5, t6, t7 = (r1[x] for x in ("T1", "T2", "T4", "T5", "T6", "T7"))
chk((t1["ANIO"], t1["MES"], t1["DIA"], t1["HORA"], t1["DIA_SEMANA"]) == (2026, 8, 19, 21, "Wednesday"), "fecha yyMMddHHmm")
chk((t2["MES"], t2["DIA"], t2["HORA"]) == (9, 29, 1), "fecha formato BACKFILL")
chk(t1["CODIGO_AGENCIA"] == "115200000000", f"CODIGO_AGENCIA: local_ref mas reciente ({t1['CODIGO_AGENCIA']})")
chk(t1["LR_PAY_CODE"] == "PAY2", "LR_PAY_CODE de la fila mas reciente")
chk(t5["CODIGO_AGENCIA"] == "143500000000", f"CODIGO_AGENCIA por TFS cuando no hay local_ref ({t5['CODIGO_AGENCIA']})")
chk(t2["CODIGO_AGENCIA"] is None, "sin local_ref ni TFS: CODIGO_AGENCIA NULL")
chk(t1["CODE_DESCRIPCION"] == "Remesa", f"descripcion en espanol: {t1['CODE_DESCRIPCION']}")
chk(t2["CODE_DESCRIPCION"] == "Solo ingles préstamo", f"respaldo en ingles y acentos reparados: {t2['CODE_DESCRIPCION']}")
chk(t5["CODE_DESCRIPCION"] is None, "codigo sin descripcion: NULL")
chk(t1["DESC_COBRANZA"] == "Cobranza X", "cobranza (ag1 = AG1 sin distinguir mayusculas)")
chk(t1["CLIENT_ID"] == "C1" and t2["CLIENT_ID"] == "C2" and t5["CLIENT_ID"] == "CL5", f"CLIENT_ID: {t1['CLIENT_ID']}, {t2['CLIENT_ID']}, {t5['CLIENT_ID']}")
chk(str(t1["AMOUNT_LOCAL_1"]) == "10.50", "monto decimal")
chk(t1["CREDIT_CARD_NUM"] == "CC1", "tarjeta desde TFS")
chk(len(g["agn01_base"].columns) == 24, f"AGN01 base: {len(g['agn01_base'].columns)} columnas")
chk(len(g["agn01"].columns) == 31, f"AGN01 final: {len(g['agn01'].columns)} columnas")
# script 03
chk(t1["FLAG_TXNS"] == "TXNS_REL_REMESAS", f"FLAG remesas: {t1['FLAG_TXNS']}")
chk(t2["FLAG_TXNS"] == "OMITIR", "FLAG OMITIR por codigo '2'")
chk(t4["FLAG_TXNS"] == "OMITIR", f"FLAG OMITIR por agencia 116700000000 (codigo 17 seria GENERAL): {t4['FLAG_TXNS']}")
chk(t6["FLAG_TXNS"] == "TXNS_REL_TRANSF", f"ACCU exceptuado de OMITIR por agencia: {t6['FLAG_TXNS']}")
chk(t5["FLAG_TXNS"] is None, "sin regla: FLAG NULL")
chk(t7["FLAG_TXNS"] == "TXNS_REL_GIROSB", f"996 en el 03 = GIROSB: {t7['FLAG_TXNS']}")
chk(t1["NOMBRE_AGENCIA"] in ("Agencia Dos", "Repetida") and t1["ZONA_AGENCIA"] in ("Z2", "Z9"), f"agencia por CODIGOAGENCIA ({t1['NOMBRE_AGENCIA']})")
chk(t2["NOMBRE_AGENCIA"] is None, "sin agencia: NULL")
chk(t1["CLASIFICACION_CLIENTE"] == "ORO" and t2["CLASIFICACION_CLIENTE"] == "PLATA", "CLASIFICACION_CLIENTE por CLIENT_ID")
chk(t5["CLASIFICACION_CLIENTE"] == "NO DEF", "cliente sin clasificacion: NO DEF")

print("\n===== AGN08 =====", sorted(r8))
chk(set(r8) == {"FT1;1", "FT6;1", "FT7;1", "FT8;1"}, "AGN08: FT3 (CAL_INPUTTER nulo) borrada; quedan FT1, FT6, FT7 y FT8")
f1, f6 = r8["FT1;1"], r8["FT6;1"]
chk(len(g["agn08"].columns) == 31 and g["agn08"].columns == g["agn01"].columns, "AGN08 con las mismas 31 columnas que AGN01")
chk(f1["LR_PAY_CODE"] is None and f1["CODE_DESCRIPCION"] == "Transferencia", "LR_PAY_CODE NULL y descripcion de AGN07")
chk(f1["CLIENT_ID"] == "CL1" and f1["CLASIFICACION_CLIENTE"] == "NO DEF", f"AGN08 cliente CL1 sin clasificacion: {f1['CLASIFICACION_CLIENTE']}")
chk(f1["NOMBRE_AGENCIA"] == "Agencia Dos" or f1["NOMBRE_AGENCIA"] == "Repetida", f"AGN08 agencia 115200000000: {f1['NOMBRE_AGENCIA']}")
chk(f6["CODIGO_AGENCIA"] == "110000000000" and f6["NOMBRE_AGENCIA"] is None, "AGN08 agencia por defecto sin referencia")
chk(f1["FLAG_TXNS"] == "OMITIR" and f6["FLAG_TXNS"] is None, f"AGN08 'AC' esta en la lista OMITIR (gana sobre GENERAL); 'XXXX' sin regla: {f1['FLAG_TXNS']}, {f6['FLAG_TXNS']}")
print("\n===== Resoluciones del DWH (CAL_DESCRIPTION y ACCT_CLOSE_DATE) =====")
chk(r7["FT7;1"]["CODE_DESCRIPCION"] is None, f"CAL_DESCRIPTION = description del correlativo 2: tipo con solo correlativo 1 queda NULL ({r7['FT7;1']['CODE_DESCRIPCION']})")
chk(r7["FT1;1"]["CODE_DESCRIPCION"] == "Transferencia", "CAL_DESCRIPTION: correlativo 2 (Transferencia), no el 1 (Account Transfer)")
chk(r7["FT7;1"]["TIPO_CTA"] == "NDEF" and r7["FT7;1"]["FLAG_TAR_DEBITO"] == "NO TDEB", f"cuenta con fecha_cancelacion_real: excluida de TEMPO_CTAS_PRE ({r7['FT7;1']['TIPO_CTA']})")
chk(r7["FT8;1"]["TIPO_CTA"] == "AHORROS", f"fecha_cancelacion_real vacia = cuenta abierta ({r7['FT8;1']['TIPO_CTA']})")
print("\nRESULTADO:", "HAY FALLAS" if chk.fail else "TODO OK")
sys.exit(1 if chk.fail else 0)

