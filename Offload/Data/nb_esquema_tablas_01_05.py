# Notebook de Fabric (solo lectura). Pega cada bloque "# %%" en una celda.
# Busca en Fabric TODAS las tablas que usan los scripts de TxnsCaja\TxnsCaja (01 a 08, P4 y la version anterior del 04)
# y genera el equivalente actualizado de Data\Tablas_fabric.csv:
#     fuente, tabla_fabric, columna, tipo, rol, scripts      (rol: obligatoria / opcional / vacio)
# Lakehouse predeterminado del notebook: lh_canales_offload_bronze_dev

# %% Celda 1: parametros
LAKEHOUSE = "lh_canales_offload_bronze_dev"
ESQUEMA = "t24_hnd"          # esquema con los shortcuts de T24

# fuente (nombre en Andromeda) -> (candidatos en Fabric, columnas obligatorias, columnas opcionales, scripts que la usan)
# Candidatos: "tabla" = se busca en ESQUEMA; "esquema.tabla" = se busca tal cual. Se usa el primero que exista.
# "obligatorias" = el notebook no corre sin ellas; "opcionales" = se usan si existen.
FUENTES = {
    # ---------- T24 (shortcuts) ----------
    "TELLER": (["teller"],
        ["teller_id", "cal_teller_id", "tfs_reference", "date_time", "transaction_code", "cal_inputter", "dr_cr_marker",
         "currency_1", "currency_2", "account_1", "account_2", "amount_local_1", "amount_local_2", "customer_1", "customer_2"],
        [], "01"),
    "TELLER_LOCAL_REF": (["teller_local_ref"],
        ["teller_id", "lr_agency_code", "lr_pay_code", "lr_ag_client_id"], ["cut_off_date", "ingest_date", "ingest_type"], "01"),
    "TELLER_TRANSACTION_DESC_MV_V01": (["teller_transaction_desc_mv", "teller_transaction_desc_mv_v01"],
        ["teller_transaction_id", "correlativo"], ["desc"], "01"),   # en Fabric la descripcion se llama "desc" (confirmado 1-dic)
    "TELLER_FINANCIAL_SERVICES_LOCAL_REF": (["teller_financial_services_local_ref"],
        ["teller_financial_services_id", "lr_agency_code", "client_id", "credit_card_num"], [], "01, 02"),
    "LATAM_AG_CONTRACT_DESCRIPTION_MV": (["latam_ag_contract_description_mv"],
        ["latam_ag_contract_id", "correlativo", "description"], [], "01, 02"),
    "PCM03ABM_A": (["pcm03abm_a"], [], ["numusu", "falta", "numdoc", "numtar_16", "categoria_tarjeta", "nro_cliente_unico"], "01 (02 sin uso)"),
    "PCM10ABM_A": (["pcm10abm_a"], [], ["numusu", "nro_cliente_unico"], "01 (02 sin uso)"),
    "FUNDS_TRANSFER": (["funds_transfer"],
        ["funds_transfer_id", "cal_funds_transfer_id", "tfs_reference", "date_time", "processing_date", "transaction_type",
         "cal_inputter", "debit_currency", "credit_currency", "credit_acct_no", "debit_acct_no", "debit_customer",
         "credit_customer", "loc_amt_debited", "loc_amt_credited", "charged_customer"], [], "02"),
    "FUNDS_TRANSFER_LOCAL_REF": (["funds_transfer_local_ref"],
        ["funds_transfer_id", "lr_other_offcer", "lr_ag_client_id"], ["cut_off_date", "ingest_date", "ingest_type"], "02"),
    "FT_TXN_TYPE_CONDITION_DESCRIPTION_MV_V01": (["ft_txn_type_condition_description_mv"],
        ["ft_txn_type_condition_id", "correlativo", "description"], ["cal_description"], "01, 02"),
    "ACCOUNT_MASTER_HIS": (["account"],
        ["account_id", "other_officer", "customer", "category"], ["closure_date", "account_number", "alt_acct_id"], "02"),
    # Resolucion del DWH para ACCT_CLOSE_DATE: unir account.account_id con account_closed (clave "account" segun el DWH) y usar fecha_cancelacion_real
    "ACCOUNT_CLOSED": (["account_closed"], ["fecha_cancelacion_real"],
        ["account", "account_id", "fecha_cancelacion"], "02 (ACCT_CLOSE_DATE de TEMPO_CTAS_PRE; P3)"),
    "DEPT_ACCT_OFFICER": (["dept_acct_officer"], [],
        ["dept_acct_officer_id", "dept_parent", "name", "area", "delivery_point"], "08 (solo en codigo comentado)"),

    # ---------- SC_VENTAS (rama SEGUROS; archivo SC_VENTAS.SQL). Los nombres de Fabric son SUPUESTOS: ajusta los candidatos ----------
    # Nombres segun el mapeo de Jean Pierre y Sariel (1-dic): "inx.", "t24.", "abk." son los esquemas del mapeo; en el lakehouse llevan
    # el sufijo _hnd (t24_hnd confirmado; abk_hnd se ve en lh_canales_offload_silver_dev). Se prueban ambas formas.
    "HN_SC_SEGUROS": (["inx_hnd.vw_movs_banco_inxxu", "inx.vw_movs_banco_inxxu", "vw_movs_banco_inxxu"],
        [], ["fecha_primer_pago", "numero_cuenta", "entidad2", "empleado", "descripcion_producto", "numero_certificado",
             "descripcion_plan", "moneda_poliza", "desc_estado_cert", "sucursal", "identificacion"], "SC_VENTAS (vista; sus columnas pueden tener otros nombres)"),
    "CUSTOMER_LEGAL_ID_MV": (["customer_legal_id_mv"], ["legal_id", "customer_id"], [], "SC_VENTAS, 2.1.1"),
    "CUSTOMER": (["customer"], ["customer_id", "account_officer", "target"], [], "SC_VENTAS, 2.1.1"),
    "CUSTOMER_OTHER_OFFICER_MV": (["customer_other_officer_mv"], ["customer_id", "other_officer"], ["correlativo", "multivalue"], "SC_VENTAS (en Fabric el indice se llama multivalue)"),
    "V_DEPT_ACCT_OFFICER_DIMENSION": (["dept_acct_officer"], ["dept_acct_officer_id", "name"], ["status"], "SC_VENTAS (mapeo: t24.dept_acct_officer y _his)"),
    "DEPT_ACCT_OFFICER_HIS": (["dept_acct_officer_his"], [], [], "SC_VENTAS (mapeo)"),
    "TARGET_DESCRIPTION_MV": (["target_description_mv"], ["target_id", "correlativo"], ["description"], "SC_BANCA_PASIVOS (se arma con esta tabla, CORRELATIVO = 2)"),
    "MAESTRO_CONSOLIDADO": (["lh_canales_offload_silver_dev.ARCHIVOS_KNIME.maestro_consolidado", "ARCHIVOS_KNIME.maestro_consolidado"],
        ["perfil"], [], "SC_VENTAS (lakehouse SILVER, esquema ARCHIVOS_KNIME)"),
    "MG_AGENCIAS_GENERALES": (["abk_hnd.mg_agencias_generales", "lh_canales_offload_silver_dev.abk_hnd.mg_agencias_generales"], [], [], "SC_VENTAS (mapeo: abk.mg_agencias_generales)"),
    "PR_PRESTAMOS": (["abk_hnd.pr_prestamos", "lh_canales_offload_silver_dev.abk_hnd.pr_prestamos"], [], [], "SC_VENTAS (mapeo: abk.pr_prestamos)"),
    "ACCT_ACTIVITY_DAILY": (["acct_activity"], [], [], "SC_VENTAS (mapeo: t24.acct_activity)"),
    "SC_VENTAS (tabla)": (["HN_NAP_HO_MISBI_F.sc_ventas", "sc_ventas", "TXNS_CAJA_HND.sc_ventas"], [], [], "SC_VENTAS (la que ya trae la ingesta del SQL pool, secc. 13)"),

    # ---------- tablas de apoyo (hoy NO estan en Fabric: las entrega Kurt) ----------
    "TBL_AGENCIAS_2018M9": (["TXNS_CAJA_HND.tbl_agencias_2018m9", "sharepoint.tbl_agencias_2018m9"],
        ["codigoagencia", "nombre_agencia", "zona_agencia", "clasificacion", "latitud", "longitud"], [], "03, 04"),
    "BD_CLIENTE_SS": (["TXNS_CAJA_HND.bd_cliente_ss", "sharepoint.bd_cliente_ss"],
        ["customer_id", "clasificacion_cliente"], [], "03, 04"),
    "TBL_ZONA_AGENCIAS": (["TXNS_CAJA_HND.tbl_zona_agencias", "sharepoint.tbl_zona_agencias"],
        ["cod_agencia", "zona"], [], "08"),
    "BASE_IDENTIFICICAR_AGENCIAS_AD": (["TXNS_CAJA_HND.base_identificicar_agencias_ad", "sharepoint.base_identificicar_agencias_ad"],
        ["codigo_dao", "nombre_agencia", "tipo"], [], "08"),
    "TXNS_AGENCIAR2": (["TXNS_CAJA_HND.txns_agenciar2", "sharepoint.txns_agenciar2"],
        [], [], "P4 (solo un SELECT TOP 10 de revision)"),

    # ---------- tablas que dejan los notebooks 01 a 05 (para comprobar la cadena) ----------
    "TEMPO_CTAS_PRE": (["TXNS_CAJA_HND.tempo_ctas_pre"], ["account_id", "tipo_cta", "tipo_cuenta_class"], [], "02"),
    "MOVIMIENTOS_AGN00": (["TXNS_CAJA_HND.movimientos_agn00"], [], [], "01 (salida)"),
    "MOVIMIENTOS_AGN01": (["TXNS_CAJA_HND.movimientos_agn01"], [], [], "01, 03 (salida)"),
    "MOVIMIENTOS_AGN07": (["TXNS_CAJA_HND.movimientos_agn07"], [], [], "02 (salida)"),
    "MOVIMIENTOS_AGN08": (["TXNS_CAJA_HND.movimientos_agn08"], [], [], "04 (salida)"),
    "BI_BANCO.MOVIMIENTOS_AGN01 (copia)": (["TXNS_CAJA_BI.movimientos_agn01"], [], [], "05 (salida), 06"),
    "BI_BANCO.MOVIMIENTOS_AGN08 (copia)": (["TXNS_CAJA_BI.movimientos_agn08"], [], [], "05 (salida), 07"),
    "MOVIMIENTOS_TXNS_CAJA_2018": (["TXNS_CAJA_BI.movimientos_txns_caja_2018", "TXNS_CAJA_HND.movimientos_txns_caja_2018"],
        [], [], "06, 07, 08, P4 (destino final)"),
}

# %% Celda 2: que hay realmente en el esquema (incluye las tablas de los shortcuts)
def listar(esquema):
    for ref in (esquema, f"{LAKEHOUSE}.{esquema}"):
        try:
            return ref, sorted(r["tableName"] for r in spark.sql(f"SHOW TABLES IN {ref}").collect())
        except Exception as e:
            ultimo = e
    print("No se pudo listar", esquema, "->", str(ultimo)[:200])
    return None, []

ref_esq, reales = listar(ESQUEMA)
print(f"{ref_esq}: {len(reales)} tablas")
print("\n".join(reales))
# Si sale 0: el shortcut puede estar en otro esquema o no haberse creado; prueba con las rutas del panel Lakehouses.
# Tambien mira los otros esquemas que tengas (dbo, sharepoint, tengo, ...):
for otro in ("dbo", "sharepoint", "tengo", "TXNS_CAJA_HND", "TXNS_CAJA_BI"):
    r, t = listar(otro)
    print(f"\n[{otro}] {len(t)} tablas:", ", ".join(t[:60]))

# %% Celda 3: busca cada fuente, valida columnas y arma el CSV
import pandas as pd

def abrir(candidatas):
    for c in candidatas:
        nombre = c if "." in c else f"{ESQUEMA}.{c}"
        try:
            return nombre, spark.table(nombre)
        except Exception:
            pass
    return None, None

filas_csv, resumen = [], []
for fuente, (candidatas, oblig, opc, scripts) in FUENTES.items():
    nombre, df = abrir(candidatas)
    if df is None:
        # sugerencias: tablas del esquema T24 cuyo nombre se parece al primer candidato
        base = candidatas[0].split(".")[-1].lower()
        parecidas = [t for t in reales if base[:8] in t.lower() or t.lower() in base]
        resumen.append((fuente, scripts, "NO ENCONTRADA", f"probado: {candidatas}" + (f" | parecidas en {ESQUEMA}: {parecidas[:5]}" if parecidas else "")))
        continue
    cols = {c.lower(): (c, t) for c, t in df.dtypes}
    faltan_o = [c for c in oblig if c not in cols]
    faltan_p = [c for c in opc if c not in cols]
    estado = ("FALTAN OBLIGATORIAS: " + ", ".join(faltan_o)) if faltan_o else "OK"
    if faltan_p:
        estado += " | opcionales que no estan: " + ", ".join(faltan_p)
    resumen.append((fuente, scripts, nombre, f"{len(cols)} columnas. {estado}"))
    # 1) todas las columnas que tiene la tabla en Fabric, con su tipo
    for c, (real, tipo) in cols.items():
        rol = "obligatoria" if c in oblig else ("opcional" if c in opc else "")
        filas_csv.append((fuente, nombre, real, tipo, rol, scripts))
    # 2) las columnas que el script necesita y la tabla NO tiene, con una sugerencia parecida
    for c in faltan_o + faltan_p:
        raiz = c.replace("cal_", "").replace("_id", "").split("_")[0]
        sug = [real for k, (real, t) in cols.items() if raiz and raiz in k][:4]
        filas_csv.append((fuente, nombre, c, "NO EXISTE" + (f" (parecidas: {', '.join(sug)})" if sug else ""),
                          "obligatoria" if c in oblig else "opcional", scripts))

res = pd.DataFrame(resumen, columns=["fuente", "scripts", "tabla_fabric", "estado"])
pd.set_option("display.max_colwidth", 200)
pd.set_option("display.max_rows", 2000)
display(res)
tablas = pd.DataFrame(filas_csv, columns=["fuente", "tabla_fabric", "columna", "tipo", "rol", "scripts"])
print(f"{tablas.fuente.nunique()} fuentes encontradas de {len(FUENTES)}; {len(tablas)} filas de columnas")

# Columnas por fuente (todas las del esquema Fabric). Las que el script necesita y no existen salen como "NO EXISTE".
for fuente, g in tablas.groupby("fuente", sort=False):
    print(f"\n=== {fuente} -> {g.tabla_fabric.iloc[0]} ({len(g)} columnas) ===")
    print(g[["columna", "tipo", "rol"]].to_string(index=False))
problemas = tablas[tablas.tipo.str.startswith("NO EXISTE")]
print(f"\nPROBLEMAS: {len(problemas)} columnas que el script necesita y no estan en Fabric (de {tablas.fuente.nunique()} tablas encontradas):")
print(problemas[["fuente", "tabla_fabric", "columna", "tipo", "rol"]].to_string(index=False))

# La ULTIMA tabla que muestra la celda es la lista COMPLETA: una fila por tabla y columna (todas las tablas encontradas).
display(tablas)

# Opcional: volcar las columnas de TODAS las tablas del esquema (para buscar a mano nombres distintos a los supuestos).
VOLCAR_TODO_EL_ESQUEMA = False
if VOLCAR_TODO_EL_ESQUEMA:
    todo = []
    for t in reales:
        try:
            for c, tipo in spark.table(f"{ESQUEMA}.{t}").dtypes:
                todo.append((f"{ESQUEMA}.{t}", c, tipo))
        except Exception as e:
            todo.append((f"{ESQUEMA}.{t}", "ERROR", str(e)[:80]))
    todo_df = pd.DataFrame(todo, columns=["tabla_fabric", "columna", "tipo"])
    print(f"{todo_df.tabla_fabric.nunique()} tablas, {len(todo_df)} columnas en {ESQUEMA}")
    todo_df.to_csv("/lakehouse/default/Files/Tablas_t24_hnd_completo.csv", index=False)

# %% Celda 4: guarda el CSV en Files del lakehouse (descargalo desde el panel Lakehouses > Files)
tablas.to_csv("/lakehouse/default/Files/Tablas_fabric.csv", index=False)
res.to_csv("/lakehouse/default/Files/Tablas_fabric_resumen.csv", index=False)
print("Guardado: Files/Tablas_fabric.csv y Files/Tablas_fabric_resumen.csv del lakehouse predeterminado")
# Alternativa: display(tablas) y copia el resultado.
