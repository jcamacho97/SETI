# Notebook de Fabric (solo lectura). Pega cada bloque "# %%" en una celda.
# Objetivo: encontrar DONDE estan las tablas de los esquemas abk e inx (y las demas del mapeo de SC_VENTAS) y extraer sus columnas.
# Recorre varios lakehouses y todos sus esquemas, busca por nombre de tabla (no solo por esquema) y lista columnas y tipos.

# %% Celda 1: parametros
# Lakehouses a recorrer (el predeterminado del notebook se agrega solo). Ajusta/agrega los que tengas en el workspace.
LAKEHOUSES = ["lh_canales_offload_silver_dev"]      # abk_hnd e inx_hnd estan en SILVER (confirmado con el explorador, 1-dic). Agrega el bronze si quieres buscar tambien ahi.

# Tablas a encontrar (fragmento del nombre, sin distinguir mayusculas). Se buscan en TODOS los esquemas de cada lakehouse.
BUSCAR = [
    "vw_movs_banco_inxxu",      # seguros (mapeo: inx.vw_movs_banco_inxxu)
    "mg_agencias_generales",    # mapeo: abk.mg_agencias_generales
    "pr_prestamos",             # mapeo: abk.pr_prestamos
    "acct_activity",            # mapeo: t24.acct_activity
    "dept_acct_officer",        # mapeo: t24.dept_acct_officer y _his
    "maestro_consolidado",      # silver, ARCHIVOS_KNIME
    "customer",                 # t24: customer, customer_legal_id_mv, customer_other_officer_mv
    "target_description",       # t24: target_description_mv
]
# Esquemas de los que se vuelcan TODAS las tablas y columnas (aunque no coincidan con BUSCAR). Fragmentos de nombre.
ESQUEMAS_COMPLETOS = ["abk_hnd", "inx_hnd"]       # se vuelcan todas sus tablas/vistas con sus columnas

# %% Celda 2: esquemas y tablas visibles en cada lakehouse
import pandas as pd
pd.set_option("display.max_rows", 3000)
pd.set_option("display.max_colwidth", 120)

def esquemas(lh):
    """Esquemas de un lakehouse. Prueba 'SHOW SCHEMAS IN lh' y, si falla, el lakehouse predeterminado."""
    for sql in (f"SHOW SCHEMAS IN {lh}", f"SHOW DATABASES IN {lh}"):
        try:
            filas = spark.sql(sql).collect()
            return [r[0] for r in filas]
        except Exception as e:
            ultimo = str(e)[:160]
    print(f"  No se pudo listar esquemas de {lh}: {ultimo}")
    return []

def tablas(lh, esq):
    """Tablas y vistas de lh.esq (SHOW TABLES devuelve ambas)."""
    for ref in (f"{lh}.{esq}", esq):
        try:
            return ref, [r["tableName"] for r in spark.sql(f"SHOW TABLES IN {ref}").collect()]
        except Exception:
            pass
    return None, []

try:
    import notebookutils
    predet = notebookutils.runtime.context.get("defaultLakehouseName")
    print("Lakehouse predeterminado del notebook:", predet)
    if predet and predet not in LAKEHOUSES:
        LAKEHOUSES = [predet] + LAKEHOUSES
except Exception:
    pass

inventario = []     # (lakehouse, esquema, tabla)
for lh in LAKEHOUSES:
    esqs = esquemas(lh)
    print(f"\n[{lh}] esquemas ({len(esqs)}): {esqs}")
    for esq in esqs:
        ref, tbs = tablas(lh, esq)
        for t in tbs:
            inventario.append((lh, esq, t))
inv = pd.DataFrame(inventario, columns=["lakehouse", "esquema", "tabla"])
print(f"\nInventario: {len(inv)} tablas/vistas en {inv.lakehouse.nunique()} lakehouses y {inv[['lakehouse','esquema']].drop_duplicates().shape[0]} esquemas")
display(inv.groupby(["lakehouse", "esquema"]).size().reset_index(name="tablas"))

# %% Celda 3: coincidencias por nombre de tabla (en cualquier esquema)
patron = lambda s: s.lower()
filas = []
for b in BUSCAR:
    m = inv[inv.tabla.str.lower().str.contains(patron(b), regex=False)]
    if m.empty:
        filas.append((b, "NO ENCONTRADA", "", "", ""))
    for _, r in m.iterrows():
        filas.append((b, r.lakehouse, r.esquema, r.tabla, f"{r.lakehouse}.{r.esquema}.{r.tabla}"))
coinc = pd.DataFrame(filas, columns=["buscado", "lakehouse", "esquema", "tabla", "nombre_completo"])
display(coinc)

# %% Celda 4: columnas de las coincidencias + todas las tablas de los esquemas abk / inx
def columnas(lh, esq, t):
    for nombre in (f"{lh}.{esq}.{t}", f"{esq}.{t}"):
        try:
            return nombre, spark.table(nombre).dtypes
        except Exception as e:
            err = str(e)[:120]
    return None, [("ERROR", err)]

objetivo = coinc[coinc.lakehouse != "NO ENCONTRADA"][["lakehouse", "esquema", "tabla"]]
completos = inv[inv.esquema.str.lower().apply(lambda e: any(x in e for x in ESQUEMAS_COMPLETOS))]
objetivo = pd.concat([objetivo, completos]).drop_duplicates().reset_index(drop=True)
print(f"Tablas a describir: {len(objetivo)}")

cols = []
for _, r in objetivo.iterrows():
    nombre, dts = columnas(r.lakehouse, r.esquema, r.tabla)
    for c, t in dts:
        cols.append((r.lakehouse, r.esquema, r.tabla, nombre or "", c, t))
columnas_df = pd.DataFrame(cols, columns=["lakehouse", "esquema", "tabla", "nombre_usado", "columna", "tipo"])
print(f"{columnas_df.groupby(['lakehouse','esquema','tabla']).ngroups} tablas, {len(columnas_df)} columnas")

# Una tabla por bloque, para leerlo rapido
for (lh, esq, t), g in columnas_df.groupby(["lakehouse", "esquema", "tabla"], sort=False):
    print(f"\n=== {lh}.{esq}.{t} ({len(g)} columnas) ===")
    print(g[["columna", "tipo"]].to_string(index=False))

# La ULTIMA tabla de la celda: lista completa (descargable desde la vista de tabla)
display(columnas_df)

# %% Celda 5: guarda los CSV en Files del lakehouse predeterminado (descargalos desde el panel Lakehouses > Files)
inv.to_csv("/lakehouse/default/Files/Inventario_tablas_fabric.csv", index=False)
coinc.to_csv("/lakehouse/default/Files/Tablas_abk_inx_coincidencias.csv", index=False)
columnas_df.to_csv("/lakehouse/default/Files/Tablas_abk_inx_columnas.csv", index=False)
print("Guardados en Files/: Inventario_tablas_fabric.csv, Tablas_abk_inx_coincidencias.csv y Tablas_abk_inx_columnas.csv")
# Si una tabla NO aparece en ningun lakehouse: puede estar en un Warehouse / SQL analytics endpoint (Spark no lo ve por este camino)
# o en otro workspace. Pregunta a Jean Pierre / Sariel en que item (lakehouse o warehouse) y esquema esta publicada.
