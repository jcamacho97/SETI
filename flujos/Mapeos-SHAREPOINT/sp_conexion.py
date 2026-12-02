import csv
import json
import os
import sys
import time

import msal
import requests
from msal_extensions import PersistedTokenCache, build_encrypted_persistence

CLIENT_ID = "14d82eec-204b-4c2f-b7e8-296a70dab67e"
AUTHORITY = "https://login.microsoftonline.com/organizations"
SCOPES_LECTURA = ["https://graph.microsoft.com/Sites.Read.All", "https://graph.microsoft.com/User.Read"]
SCOPES_ESCRITURA = ["https://graph.microsoft.com/Sites.ReadWrite.All", "https://graph.microsoft.com/User.Read"]
GRAPH = "https://graph.microsoft.com/v1.0"

HOST = "ficohsa0.sharepoint.com"
SITIO = "/sites/PCAD-DEVQA/CAD-DEV"
LISTA = "CONSOLIDATED_AGENCY"

DIR = os.path.join(os.path.expanduser("~"), ".sp_ficohsa")
CACHE = os.path.join(DIR, "msal_cache.bin")
FLOW = os.path.join(DIR, "device_flow.json")


def app():
    os.makedirs(DIR, exist_ok=True)
    cache = PersistedTokenCache(build_encrypted_persistence(CACHE))
    return msal.PublicClientApplication(CLIENT_ID, authority=AUTHORITY, token_cache=cache)


def iniciar_login(escritura=False):
    flow = app().initiate_device_flow(scopes=SCOPES_ESCRITURA if escritura else SCOPES_LECTURA)
    if "user_code" not in flow:
        sys.exit(f"No se pudo iniciar el login: {flow}")
    with open(FLOW, "w") as f:
        json.dump(flow, f)
    print(f"PERMISO: {'lectura y escritura' if escritura else 'solo lectura'}")
    print(f"LINK: {flow['verification_uri']}")
    print(f"CODIGO: {flow['user_code']}")
    print(f"EXPIRA_EN_MIN: {flow['expires_in'] // 60}")


def esperar_login():
    with open(FLOW) as f:
        flow = json.load(f)
    res = app().acquire_token_by_device_flow(flow)
    os.remove(FLOW)
    if "access_token" not in res:
        sys.exit(f"Login fallido: {res.get('error')}: {res.get('error_description')}")
    print("Login OK:", res.get("id_token_claims", {}).get("preferred_username"), "| permisos:", res.get("scope"))


def token(escritura=False):
    a = app()
    cuentas = a.get_accounts()
    scopes = SCOPES_ESCRITURA if escritura else SCOPES_LECTURA
    res = a.acquire_token_silent(scopes, account=cuentas[0]) if cuentas else None
    if not res or "access_token" not in res:
        sys.exit("No hay sesion con ese permiso. Correr: python sp_conexion.py login"
                 + (" escritura" if escritura else ""))
    return res["access_token"]


def get(url, tk, params=None):
    r = requests.get(url, headers={"Authorization": f"Bearer {tk}"}, params=params, timeout=60)
    if r.status_code >= 400:
        sys.exit(f"HTTP {r.status_code} en {url}\n{r.text[:800]}")
    return r.json()


def sitio_y_lista(tk):
    site = get(f"{GRAPH}/sites/{HOST}:{SITIO}", tk)
    listas = get(f"{GRAPH}/sites/{site['id']}/lists", tk, {"$select": "id,name,displayName"})["value"]
    lst = next((l for l in listas if LISTA in (l.get("name"), l.get("displayName"))), None)
    if not lst:
        sys.exit(f"No se encontro la lista {LISTA}. Listas del sitio: {[l['displayName'] for l in listas]}")
    return site, lst


def columnas(tk, site, lst, completas=False):
    cols = get(f"{GRAPH}/sites/{site['id']}/lists/{lst['id']}/columns", tk)["value"]
    return cols if completas else [(c["name"], c["displayName"]) for c in cols if not c.get("hidden")]


def items(tk, site, lst):
    url = f"{GRAPH}/sites/{site['id']}/lists/{lst['id']}/items"
    params = {"expand": "fields", "$top": "999"}
    filas = []
    while url:
        data = get(url, tk, params)
        filas += [{**i["fields"], "_item_id": i["id"]} for i in data["value"]]
        url, params = data.get("@odata.nextLink"), None
    return filas


def actualizar_campos(tk, site, lst, cambios, lote=20, reintentos=5):
    base = f"/sites/{site['id']}/lists/{lst['id']}/items"
    pendientes = list(cambios)
    fallidos = []
    hechos = 0
    while pendientes:
        grupo, pendientes = pendientes[:lote], pendientes[lote:]
        for _ in range(reintentos):
            body = {"requests": [
                {"id": str(n), "method": "PATCH", "url": f"{base}/{item_id}/fields",
                 "headers": {"Content-Type": "application/json"}, "body": campos}
                for n, (item_id, campos) in enumerate(grupo)]}
            r = requests.post(f"{GRAPH}/$batch", json=body, timeout=120,
                              headers={"Authorization": f"Bearer {tk}"})
            if r.status_code >= 400:
                sys.exit(f"HTTP {r.status_code} en $batch\n{r.text[:800]}")
            resp = {x["id"]: x for x in r.json()["responses"]}
            reintentar = []
            espera = 0
            for n, cambio in enumerate(grupo):
                x = resp[str(n)]
                if x["status"] < 300:
                    hechos += 1
                elif x["status"] in (429, 503, 504):
                    reintentar.append(cambio)
                    espera = max(espera, int(x.get("headers", {}).get("Retry-After", 5)))
                else:
                    fallidos.append((cambio[0], x["status"], json.dumps(x.get("body"))[:300]))
            if not reintentar:
                break
            grupo = reintentar
            time.sleep(espera)
        else:
            fallidos += [(c[0], "reintentos agotados", "") for c in grupo]
        print(f"   actualizados {hechos}/{len(cambios)}", flush=True)
    return hechos, fallidos


def probar():
    tk = token()
    me = get(f"{GRAPH}/me", tk, {"$select": "displayName,userPrincipalName"})
    print("Usuario:", me["displayName"], "|", me["userPrincipalName"])
    site, lst = sitio_y_lista(tk)
    print("Sitio:", site["webUrl"])
    print("Lista:", lst["displayName"], "| id:", lst["id"])
    cols = columnas(tk, site, lst)
    print(f"Columnas visibles: {len(cols)}  (nombre interno -> nombre visible)")
    for n, d in cols:
        print(f"   {n:<40} -> {d}")
    filas = items(tk, site, lst)
    print("Items en la lista:", len(filas))
    if filas:
        print("Primer item:", {n: filas[0].get(n) for n, _ in cols[:10]})


def exportar(destino):
    tk = token()
    site, lst = sitio_y_lista(tk)
    cols = columnas(tk, site, lst)
    filas = items(tk, site, lst)
    with open(destino, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow([d for _, d in cols])
        for r in filas:
            w.writerow([r.get(n, "") for n, _ in cols])
    print(f"{len(filas)} filas -> {destino}")


if __name__ == "__main__":
    accion = sys.argv[1] if len(sys.argv) > 1 else "probar"
    if accion == "login":
        iniciar_login(escritura=len(sys.argv) > 2 and sys.argv[2] == "escritura")
    elif accion == "esperar":
        esperar_login()
    elif accion == "probar":
        probar()
    elif accion == "exportar":
        exportar(sys.argv[2] if len(sys.argv) > 2 else f"{LISTA}_sharepoint.csv")
    else:
        sys.exit("Uso: python sp_conexion.py [login [escritura] | esperar | probar | exportar <archivo.csv>]")
