import csv
import collections
import os
import sys
import unicodedata
from datetime import datetime

import openpyxl

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import sp_conexion as sp

AQUI = os.path.dirname(os.path.abspath(__file__))
REFERENCIA = os.path.join(AQUI, "Banca_Mas_Consolidado.xlsx")
HOJA = "Consolidado"
PLAN = os.path.join(AQUI, "PROCESS_plan.csv")
POR_DEFECTO = "PRODUCTIVIDAD"


def nm(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode()
    return "".join(s.upper().split())


def t24(v):
    return str(v or "").strip().replace(".", "").replace(" ", "").upper()


def proceso_referencia():
    ws = openpyxl.load_workbook(REFERENCIA, read_only=True, data_only=True)[HOJA]
    rows = list(ws.iter_rows(values_only=True))
    h = list(rows[0])
    ku, kp = h.index("USUARIO_T24"), h.index("PROCESO")
    return {t24(r[ku]): nm(r[kp]) for r in rows[1:] if r[ku]}


def opciones_process(tk, site, lst):
    col = next(c for c in sp.columnas(tk, site, lst, completas=True) if c["name"] == "PROCESS")
    return {nm(o): o for o in col["choice"]["choices"]}


def calcular(tk, site, lst):
    ops = opciones_process(tk, site, lst)
    ref = proceso_referencia()
    invalidos = {v for v in ref.values() if v not in ops}
    if invalidos:
        sys.exit(f"Valores de PROCESO en {os.path.basename(REFERENCIA)} que no existen en SharePoint: {invalidos}")
    plan = []
    for x in sp.items(tk, site, lst):
        u = t24(x.get("T24_USER"))
        nuevo = ops[ref.get(u, POR_DEFECTO)]
        plan.append({
            "item_id": x["_item_id"], "EMPLOYEE_CODE": x.get("EMPLOYEE_CODE"),
            "T24_USER": x.get("T24_USER"), "FULL_NAME": x.get("FULL_NAME"),
            "POSITION_NAME": x.get("POSITION_NAME"), "AGENCY": x.get("AGENCY"),
            "INXU_CODE": x.get("INXU_CODE"), "EN_REFERENCIA": "SI" if u in ref else "NO",
            "PROCESS_ACTUAL": x.get("PROCESS"), "PROCESS_NUEVO": nuevo,
            "CAMBIA": "SI" if x.get("PROCESS") != nuevo else "NO"})
    return plan


def guardar(filas, destino):
    with open(destino, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]), delimiter=";")
        w.writeheader()
        w.writerows(filas)


def resumen(plan):
    por_valor = collections.defaultdict(set)
    for p in plan:
        por_valor[p["PROCESS_NUEVO"]].add(p["EMPLOYEE_CODE"])
    print(f"Items: {len(plan)} | empleados: {len({p['EMPLOYEE_CODE'] for p in plan})}")
    for v, emps in por_valor.items():
        print(f"   {v:<26} {len(emps):>5} empleados | {sum(p['PROCESS_NUEVO'] == v for p in plan):>5} items")
    cambian = [p for p in plan if p["CAMBIA"] == "SI"]
    print(f"Items que CAMBIAN: {len(cambian)} ({len({p['EMPLOYEE_CODE'] for p in cambian})} empleados)")


def cmd_plan():
    tk = sp.token()
    site, lst = sp.sitio_y_lista(tk)
    plan = calcular(tk, site, lst)
    guardar(plan, PLAN)
    resumen(plan)
    print("Detalle ->", PLAN)


def verificar(tk, site, lst, esperado):
    actual = {x["_item_id"]: x.get("PROCESS") for x in sp.items(tk, site, lst)}
    mal = [k for k, v in esperado.items() if actual.get(k) != v]
    print(f"Verificacion: {len(esperado) - len(mal)}/{len(esperado)} items con el valor esperado")
    return mal


def cmd_aplicar():
    tk = sp.token(escritura=True)
    site, lst = sp.sitio_y_lista(tk)
    plan = calcular(tk, site, lst)
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    respaldo = os.path.join(AQUI, f"PROCESS_respaldo_{marca}.csv")
    guardar([{"item_id": p["item_id"], "PROCESS": p["PROCESS_ACTUAL"]} for p in plan], respaldo)
    print("Respaldo del valor actual ->", respaldo)
    resumen(plan)
    cambios = [(p["item_id"], {"PROCESS": p["PROCESS_NUEVO"]}) for p in plan if p["CAMBIA"] == "SI"]
    hechos, fallidos = sp.actualizar_campos(tk, site, lst, cambios)
    print(f"Actualizados: {hechos} | fallidos: {len(fallidos)}")
    for f in fallidos[:10]:
        print("   ", f)
    mal = verificar(tk, site, lst, {p["item_id"]: p["PROCESS_NUEVO"] for p in plan})
    if mal:
        sys.exit(f"{len(mal)} items no quedaron con el valor esperado: {mal[:10]}")


def cmd_revertir(archivo):
    tk = sp.token(escritura=True)
    site, lst = sp.sitio_y_lista(tk)
    with open(archivo, encoding="utf-8-sig", newline="") as f:
        previo = {r["item_id"]: r["PROCESS"] for r in csv.DictReader(f, delimiter=";")}
    actual = {x["_item_id"]: x.get("PROCESS") for x in sp.items(tk, site, lst)}
    cambios = [(k, {"PROCESS": v}) for k, v in previo.items() if actual.get(k) != v]
    print(f"Items a revertir: {len(cambios)}")
    hechos, fallidos = sp.actualizar_campos(tk, site, lst, cambios)
    print(f"Revertidos: {hechos} | fallidos: {len(fallidos)}")
    verificar(tk, site, lst, previo)


if __name__ == "__main__":
    accion = sys.argv[1] if len(sys.argv) > 1 else "plan"
    if accion == "plan":
        cmd_plan()
    elif accion == "aplicar":
        cmd_aplicar()
    elif accion == "revertir" and len(sys.argv) > 2:
        cmd_revertir(sys.argv[2])
    else:
        sys.exit("Uso: python asignar_process.py [plan | aplicar | revertir <PROCESS_respaldo_*.csv>]")
