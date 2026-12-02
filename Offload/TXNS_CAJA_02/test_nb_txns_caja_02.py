import json, os, sys, tempfile
from decimal import Decimal
from pyspark.sql import SparkSession

NB = r"C:\Users\CAA4746\Documents\SETI\Offload\TXNS_CAJA_02\nb_txns_caja_02.ipynb"
wh = tempfile.mkdtemp()
spark = (SparkSession.builder.master("local[2]").appName("t02")
         .config("spark.sql.warehouse.dir", wh).config("spark.ui.enabled", "false")
         .config("spark.sql.shuffle.partitions", "2").getOrCreate())

def mk(nombre, cols, rows, schema=None):
    df = spark.createDataFrame(rows, schema or ", ".join(f"{c} string" for c in cols))
    df.createOrReplaceGlobalTempView(nombre)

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
])
mk("account", ["account_id", "other_officer", "customer", "category", "closure_date"], [
    ("200", "112300000000", "C200", "6001", ""), ("300", "", "C300", "1000", ""), ("999", "100", "C999", "1900", "")])
mk("account_closed", ["account", "fecha_cancelacion_real"], [("999", "20260301")])
mk("teller_financial_services_local_ref",
   ["teller_financial_services_id", "lr_agency_code", "client_id", "credit_card_num"],
   [("TFS1", Decimal("143500000000"), "CL1", "CC1")],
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

nb = json.load(open(NB, encoding="utf-8"))
g = {"spark": spark, "display": lambda df: df.show(truncate=False)}
for c in nb["cells"]:
    if c["cell_type"] == "code":
        exec("".join(c["source"]), g)
        g["ESQUEMA"] = "global_temp"

rows = {r["CODIGO_BASE_ID"]: r.asDict() for r in g["agn07"].collect()}
print(sorted(rows))
def chk(cond, msg):
    print(("OK   " if cond else "FALLA"), msg)
    if not cond: chk.fail = True
chk.fail = False
chk(set(rows) == {"FT1;1", "FT3;1", "FT6;1"}, "filas: FT1, FT3, FT6 (FT2 ATM, FT4 fuera de fecha, FT5 inputter en minúsculas excluidos)")
a, b, c = rows["FT1;1"], rows["FT3;1"], rows["FT6;1"]
chk((a["ANIO"], a["MES"], a["DIA"], a["HORA"], a["DIA_SEMANA"]) == (2026, 8, 19, 21, "Wednesday"), f"fecha FT1 {a['ANIO'],a['MES'],a['DIA'],a['HORA'],a['DIA_SEMANA']}")
chk((b["MES"], b["DIA"], b["HORA"]) == (9, 29, 1), "fecha FT3 (BACKFILL)")
chk(a["CODE_DESCRIPCION"] == "Transferencia", f"descripcion ES FT1: {a['CODE_DESCRIPCION']}")
chk(b["CODE_DESCRIPCION"] == "Comision Finiquito de préstamo", f"acentos reparados FT3: {b['CODE_DESCRIPCION']}")
chk(c["CODE_DESCRIPCION"] is None, "tipo sin descripción: NULL")
chk(a["LR_OTHER_OFFCER"] == "115200000000" and a["LR_AG_CLIENT_ID"] == "ag1", "local_ref: se queda la fila BACKFILL (la más reciente)")
chk(a["DESC_COBRANZA"] == "Cobranza X", "cobranza (cruce sin distinguir mayúsculas ag1/AG1)")
chk(a["LR_AGENCY_CODE"] == "143500000000" and a["CLIENT_ID_C"] == "CL1" and a["CREDIT_CARD_NUM"] == "CC1", "TFS")
chk(a["CODIGO_AGENCIA"] == "115200000000", "CODIGO_AGENCIA FT1 = lr_other_offcer")
chk(a["OTHER_OFFICER"] == "112300000000" and a["CUSTOMER"] == "C200", "oficial/cliente por cuenta crédito")
chk(b["OTHER_OFFICER"] == "112300000000" and b["CUSTOMER"] == "C300", f"vacío cuenta crédito -> usa débito: {b['OTHER_OFFICER']}, {b['CUSTOMER']}")
chk(b["CODIGO_AGENCIA"] == "112300000000", "CODIGO_AGENCIA FT3 = other_officer")
chk(a["CLIENT_ID"] == "CL1" and b["CLIENT_ID"] == "C300", f"CLIENT_ID: {a['CLIENT_ID']}, {b['CLIENT_ID']}")
chk(c["CODIGO_AGENCIA"] == "110000000000" and c["TIPO_CTA"] == "NDEF" and c["FLAG_TAR_DEBITO"] == "NO TDEB", "cuenta inexistente: valores por defecto")
chk((a["TIPO_CTA"], a["TIPO_CTA_PLANILLA"], a["FLAG_TAR_DEBITO"]) == ("AHORROS", "PLUS", "TAR_DEBITO"), f"TEMPO FT1 {a['TIPO_CTA'], a['TIPO_CTA_PLANILLA'], a['FLAG_TAR_DEBITO']}")
chk((b["TIPO_CTA"], b["TIPO_CTA_PLANILLA"]) == ("CHEQUES", "CLASICA"), f"TEMPO FT3 {b['TIPO_CTA'], b['TIPO_CTA_PLANILLA']}")
chk(a["AMOUNT_LOCAL_1"] == Decimal("70.00") and c["AMOUNT_LOCAL_1"] is None, "montos: 70.00 y 'abc' -> NULL")
chk(len(g["agn07"].columns) == 35, f"35 columnas: {len(g['agn07'].columns)}")
print("RESULTADO:", "HAY FALLAS" if chk.fail else "TODO OK")
