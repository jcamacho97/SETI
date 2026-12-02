# =============================================================================
# nb_esquema_tablas_02.py  -  Esquema en Fabric de las tablas que lee el script TxnsCaja 02
# Para pegar en un notebook de Fabric (PySpark). SOLO LEE: no escribe nada.
#
# En Fabric NO existen YSERA, MIS_BI ni DWHOUSE. Según el diagrama y el Excel
# TablasAMigrarAndromeda.xlsx, las fuentes llegan como "Shortcut t24" (esquema t24_hnd del
# lakehouse) y su origen es HN_T24_HO_DWH_F / HN_T24_CR_DWH_F. Como no sé el nombre exacto
# con el que quedó cada una, el notebook:
#   1) BUSCA en todos los esquemas del lakehouse adjunto las tablas cuyo nombre se parezca
#      a cada fuente (modo descubrimiento), y
#   2) además prueba los nombres que dicen el diagrama y el mapeo.
# Luego lista columnas y tipos y marca las columnas que el script 02 necesita y no están.
#
# Antes de correrlo: adjunta al notebook lh_canales_offload_bronze_dev (esquemas dbo, omc_hnd, sharepoint,
# swt_hnd, t24_hnd, tengo, vis_hnd). El esquema de T24 es t24_hnd. Si hay otros lakehouses: LAKEHOUSES_EXTRA.
# =============================================================================

# ---- 1. Qué columnas necesita el script 02 de cada fuente -------------------
NECESITA = {
    "FT_TXN_TYPE_CONDITION_DESCRIPTION_MV_V01": {
        "obligatorias": ["FT_TXN_TYPE_CONDITION_ID", "CORRELATIVO", "CAL_DESCRIPTION"],
        "opcionales":   ["DESCRIPTION"]},
    "LATAM_AG_CONTRACT_DESCRIPTION_MV": {
        "obligatorias": ["LATAM_AG_CONTRACT_ID", "DESCRIPTION", "CORRELATIVO"],
        "opcionales":   []},
    "FUNDS_TRANSFER": {
        "obligatorias": ["FUNDS_TRANSFER_ID", "CAL_FUNDS_TRANSFER_ID", "TFS_REFERENCE", "DATE_TIME",
                         "PROCESSING_DATE", "TRANSACTION_TYPE", "CAL_INPUTTER", "DEBIT_CURRENCY",
                         "CREDIT_CURRENCY", "CREDIT_ACCT_NO", "DEBIT_ACCT_NO", "DEBIT_CUSTOMER",
                         "CREDIT_CUSTOMER", "LOC_AMT_DEBITED", "LOC_AMT_CREDITED", "CHARGED_CUSTOMER"],
        "opcionales":   []},
    "TELLER_FINANCIAL_SERVICES_LOCAL_REF": {
        "obligatorias": ["TELLER_FINANCIAL_SERVICES_ID", "LR_AGENCY_CODE", "CLIENT_ID"],
        "opcionales":   ["CREDIT_CARD_NUM"]},
    "FUNDS_TRANSFER_LOCAL_REF": {
        "obligatorias": ["FUNDS_TRANSFER_ID", "LR_OTHER_OFFCER", "LR_AG_CLIENT_ID"],
        "opcionales":   []},
    "ACCOUNT_MASTER_HIS": {
        "obligatorias": ["ACCOUNT_ID", "OTHER_OFFICER", "CUSTOMER", "CATEGORY", "ACCT_CLOSE_DATE"],
        "opcionales":   []},
    # Sin salida en el resultado de 02 (BLUEPRINT sección 18). El mapeo dice "No existe".
    "PCM03ABM_A": {"obligatorias": [], "opcionales": ["NUMUSU", "FALTA", "NUMDOC", "NUMTAR_16", "CATEGORIA_TARJETA"]},
    "PCM10ABM_A": {"obligatorias": [], "opcionales": ["NUMUSU", "NRO_CLIENTE_UNICO"]},
}

# ---- 2. Dónde buscarlas -------------------------------------------------------
# Palabras que deben aparecer en el nombre de la tabla (sin importar mayúsculas ni guiones bajos).
PATRONES = {
    "FT_TXN_TYPE_CONDITION_DESCRIPTION_MV_V01": ["ft_txn_type_condition"],
    "LATAM_AG_CONTRACT_DESCRIPTION_MV":         ["latam_ag_contract_description"],
    "FUNDS_TRANSFER":                           ["funds_transfer"],          # trae también LOCAL_REF y variantes
    "TELLER_FINANCIAL_SERVICES_LOCAL_REF":      ["teller_financial"],
    "FUNDS_TRANSFER_LOCAL_REF":                 ["funds_transfer_local_ref"],
    "ACCOUNT_MASTER_HIS":                       ["account_master", "account"],
    "PCM03ABM_A":                               ["pcm03"],
    "PCM10ABM_A":                               ["pcm10"],
}
# Nombres exactos que dicen el diagrama / el mapeo (se prueban además del descubrimiento).
NOMBRES_CONOCIDOS = {
    "FUNDS_TRANSFER":                           ["t24_hnd.funds_transfer", "HN_T24_HO_DWH_F.FUNDS_TRANSFER"],
    "FUNDS_TRANSFER_LOCAL_REF":                 ["t24_hnd.funds_transfer_local_ref", "HN_T24_HO_DWH_F.FUNDS_TRANSFER_LOCAL_REF",
                                                 "HN_T24_HO_DWH_F.FUNDS_TRANSFER_LOCAL_REF_LR_TENGO_AGEN_MV"],   # el diagrama muestra esta
    "ACCOUNT_MASTER_HIS":                       ["HN_T24_CR_DWH_F.ACCOUNT_MASTER_HIS", "t24_hnd.account"],          # diagrama: t24.account; en el lakehouse sería t24_hnd.account
    "FT_TXN_TYPE_CONDITION_DESCRIPTION_MV_V01": ["HN_T24_CR_DWH_F.FT_TXN_TYPE_CONDITION_DESCRIPTION_MV_v01",
                                                 "t24_hnd.ft_txn_type_condition_description_mv"],
    "LATAM_AG_CONTRACT_DESCRIPTION_MV":         ["t24_hnd.latam_ag_contract_description_mv",
                                                 "HN_T24_CR_DWH_F.LATAM_AG_CONTRACT_DESCRIPTION_MV"],
    "TELLER_FINANCIAL_SERVICES_LOCAL_REF":      ["HN_T24_HO_DWH_F.TELLER_FINANCIAL_SERVICES_LOCAL_REF",
                                                 "t24_hnd.teller_financial_services_local_ref",
                                                 "t24_hnd.teller_financial_local_ref_mv"],                          # el mapeo dice "validar"
    "PCM03ABM_A": [], "PCM10ABM_A": [],
}
LAKEHOUSES_EXTRA = []   # p. ej. ["lh_canales_offload_bronze_dev"]; las tablas se leen como lakehouse.esquema.tabla

# ---- 3. Descubrimiento ---------------------------------------------------------
def listar_tablas(prefijo=""):
    """[(nombre_completo, esquema, tabla)] de todos los esquemas visibles."""
    out = []
    try:
        esquemas = [r[0] for r in spark.sql(f"SHOW SCHEMAS IN {prefijo}".strip()).collect()] if prefijo \
                   else [r[0] for r in spark.sql("SHOW SCHEMAS").collect()]
    except Exception as e:
        print("No pude listar esquemas de", prefijo or "(lakehouse actual)", "->", str(e)[:120])
        return out
    print("Esquemas vistos:", esquemas)
    for esq in esquemas:
        try:
            q = f"SHOW TABLES IN {prefijo + '.' if prefijo else ''}{esq}"
            for r in spark.sql(q).collect():
                d = r.asDict()
                if not d.get("isTemporary", False):
                    nom = f"{prefijo + '.' if prefijo else ''}{esq}.{d['tableName']}"
                    out.append((nom, esq, d["tableName"]))
        except Exception as e:
            print("No pude listar tablas de", esq, "->", str(e)[:120])
    return out

todas = listar_tablas()
for lh in LAKEHOUSES_EXTRA:
    todas += listar_tablas(lh)
print(f"Tablas visibles: {len(todas)}")

def norm(s):
    return s.lower().replace("_", "")

def descubiertas(fuente):
    pats = [norm(p) for p in PATRONES[fuente]]
    return [n for n, e, t in todas if any(p in norm(t) for p in pats)]

# ---- 4. Lectura de esquemas ------------------------------------------------------
from pyspark.sql import Row

def describir(nombre):
    try:
        return [(f.name, f.dataType.simpleString()) for f in spark.table(nombre).schema.fields]
    except Exception:
        return None

filas, resumen = [], []
for fuente, req in NECESITA.items():
    cands, vistos = [], set()
    for n in NOMBRES_CONOCIDOS.get(fuente, []) + descubiertas(fuente):
        if n.lower() not in vistos:
            vistos.add(n.lower()); cands.append(n)
    hallados = []
    for n in cands:
        cols = describir(n)
        if cols is None:
            continue
        mapa = {c.upper() for c, _ in cols}
        faltan = [x for x in req["obligatorias"] if x.upper() not in mapa]
        faltan_op = [x for x in req["opcionales"] if x.upper() not in mapa]
        hallados.append((n, len(cols), faltan, faltan_op))
        oblig = [x.upper() for x in req["obligatorias"]]
        opc = [x.upper() for x in req["opcionales"]]
        for c, t in cols:
            filas.append(Row(fuente=fuente, tabla_fabric=n, columna=c, tipo=t,
                             rol="obligatoria" if c.upper() in oblig else ("opcional" if c.upper() in opc else "")))
    if not hallados:
        resumen.append((fuente, "NO ENCONTRADA", "probados/descubiertos: " + (", ".join(cands) or "(ninguno)")))
    for n, nc, faltan, faltan_op in hallados:
        resumen.append((fuente, "OK" if not faltan else "FALTAN COLUMNAS",
                        f"{n} | {nc} columnas | faltan obligatorias: {faltan or '-'} | faltan opcionales: {faltan_op or '-'}"))

if filas:
    display(spark.createDataFrame(filas).orderBy("fuente", "tabla_fabric", "rol", "columna"))

# ---- 5. Texto para pegarme ---------------------------------------------------------
print("\nRESUMEN (una línea por tabla candidata encontrada)")
for f, estado, det in resumen:
    print(f"- {f}: {estado} -> {det}")
print("\nCOLUMNAS Y TIPOS DE LO QUE NECESITA EL SCRIPT 02 (solo las obligatorias/opcionales)")
for fuente in NECESITA:
    for tabla in sorted({r.tabla_fabric for r in filas if r.fuente == fuente}):
        sub = [r for r in filas if r.fuente == fuente and r.tabla_fabric == tabla and r.rol]
        if sub:
            print(f"{fuente} -> {tabla}")
            for r in sub:
                print(f"   {r.columna}: {r.tipo}  [{r.rol}]")
