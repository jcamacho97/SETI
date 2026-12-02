# -*- coding: utf-8 -*-
"""Muestra la configuracion real de cualquier nodo del workflow.

Uso:
    python ver_nodo.py              lista los 69 nodos
    python ver_nodo.py 25           detalle del nodo 25
    python ver_nodo.py 25 --xml     el settings.xml completo, sin filtrar
    python ver_nodo.py --reglas     todas las reglas del flujo de un jalon
"""
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

BASE = Path(__file__).resolve().parent
KNWF = BASE / "Refinanciamiento (1).knwf"
NS = "{http://www.knime.org/2008/09/XMLConfig}"


def cargar():
    zf = zipfile.ZipFile(KNWF)
    nodos = {}
    for nombre in zf.namelist():
        m = re.search(r"/([^/]+) \(#(\d+)\)/settings\.xml$", nombre)
        if m:
            nodos[m.group(2)] = (m.group(1), nombre, zf)
    return zf, nodos


def config(zf, ruta):
    """Aplana el bloque <config key='model'> a {ruta: valor}."""
    raiz = ET.fromstring(zf.read(ruta))
    out = {}
    for hijo in raiz:
        if hijo.get("key") != "model":
            continue

        def rec(el, pre):
            for c in el:
                k = c.get("key")
                r = f"{pre}/{k}" if pre else k
                if c.tag == NS + "entry":
                    out[r] = c.get("value")
                else:
                    rec(c, r)

        rec(hijo, "")
    return out


def reglas(m):
    """Separa las reglas reales de los comentarios de plantilla."""
    reales, comentarios = [], []
    for k, v in m.items():
        if re.fullmatch(r"rules/\d+", k) and v:
            (comentarios if v.strip().startswith("//") else reales).append((int(k.split("/")[1]), v))
    return [v for _, v in sorted(reales)], [v for _, v in sorted(comentarios)]


def traducir_condicion(cond):
    """Pasa la condicion de KNIME a lenguaje llano."""
    cond = cond.strip()
    m = re.fullmatch(r"MISSING\s+\$(.+?)\$", cond)
    if m:
        return f"{m.group(1)} esta vacio", True
    m = re.fullmatch(r"\$(.+?)\$\s+IN\s+\((.*)\)", cond)
    if m:
        valores = [v.strip().strip('"') for v in m.group(2).split(",")]
        if len(valores) == 1:
            return f'{m.group(1)} == "{valores[0]}"', False
        return f"{m.group(1)} es alguno de ({', '.join(valores)})", False
    m = re.fullmatch(r"\$(.+?)\$\s*(=|<|>|<=|>=)\s*(.+)", cond)
    if m:
        op = "==" if m.group(2) == "=" else m.group(2)
        return f"{m.group(1)} {op} {m.group(3).strip()}", False
    if cond.upper() == "TRUE":
        return "siempre", False
    return cond, False


def traducir_regla(m, reales):
    """Devuelve las lineas de la logica real del nodo, ya resuelta con include."""
    if not reales:
        return []

    partes = []
    for r in reales:
        if "=>" not in r:
            continue
        cond, resultado = r.split("=>", 1)
        partes.append((cond.strip(), resultado.strip()))

    lineas = []

    # --- Rule-based Row Filter: el resultado es TRUE/FALSE y manda 'include' ---
    if "include" in m:
        conserva = m["include"] == "true"
        cond, era_missing = traducir_condicion(partes[0][0])
        accion = "CONSERVAR la fila" if conserva else "DESCARTAR la fila"
        contrario = "descartar" if conserva else "conservar"
        otro = "en cualquier otro caso" if era_missing else "en cualquier otro caso (incluido faltante)"
        ancho = max(len(cond) + 3, len(otro))
        lineas.append(f"    si {cond:<{ancho - 3}}  ->  {accion}")
        lineas.append(f"    {otro:<{ancho}}  ->  {contrario}")
        return lineas

    # --- Rule Engine: cada regla asigna un valor a una columna ---
    destino = m.get("replace-column-name") or m.get("new-column-name") or "la columna"
    textos = []
    for cond, res in partes:
        c, _ = traducir_condicion(cond)
        if res == f"${destino}$":
            res_txt = "sin cambio"
        else:
            res_txt = f"{destino} = {res}"
        textos.append((("si " + c) if c != "siempre" else "en cualquier otro caso", res_txt))
    ancho = max(len(t[0]) for t in textos)
    for izq, der in textos:
        lineas.append(f"    {izq:<{ancho}}  ->  {der}")
    return lineas


def resumen(m):
    """Una linea con lo que hace el nodo, para el listado."""
    reales, _ = reglas(m)

    if "include" in m and reales:
        cond, _ = traducir_condicion(reales[0].split("=>")[0])
        accion = "conserva si" if m["include"] == "true" else "descarta si"
        return f"{accion} {cond}"

    if reales and m.get("replace-column-name"):
        col = m["replace-column-name"]
        cond, _ = traducir_condicion(reales[0].split("=>")[0])
        valor = reales[0].split("=>")[1].strip()
        return f"{col} = {valor} si {cond}"

    if "expression" in m:
        return f"{m.get('replaced_column', '?').strip()} = {m['expression']}"

    if "leftTableJoinPredicate/0" in m:
        der = [m[k] for k in sorted(m) if re.fullmatch(r"rightIncludeCols/\d+", k)]
        trae = "todas las columnas" if m.get("rightIncludeAll") == "true" else ", ".join(der)
        return f"{m['leftTableJoinPredicate/0']} = {m['rightTableJoinPredicate/0']}  (trae {trae})"

    if "all_columns/0/old_column_name" in m:
        return f"{m['all_columns/0/old_column_name']} -> {m['all_columns/0/new_column_name']}"

    if "grouByColumns/InclList/array-size" in m:
        n = int(m["grouByColumns/InclList/array-size"])
        met = [m[k] for k in sorted(m, key=lambda x: (len(x), x))
               if re.fullmatch(r"aggregationColumn/aggregationMethod/\d+", k)]
        if len(set(met)) == 1 and met[0].startswith("Sum"):
            col = m.get("aggregationColumn/columnNames/0", "?")
            return f"suma {col} agrupando por las otras {n} columnas"
        conteo = {x: met.count(x) for x in set(met)}
        return f"agrupa por {m['grouByColumns/InclList/0']}, agrega {conteo}"

    if "column-filter/excluded_names/array-size" in m:
        n = int(m["column-filter/excluded_names/array-size"])
        cols = [m[f"column-filter/excluded_names/{i}"] for i in range(min(n, 3))]
        extra = "..." if n > 3 else ""
        return f"elimina {n} columna(s): {', '.join(cols)}{extra}"

    if "selected-column" in m:
        return f"{m['selected-column']} -> {m.get('new-column-name')} ({m.get('date-format')})"

    if "columnName" in m:
        return f"cuenta filas por {m['columnName']}"

    if m.get("newColumnName4RowKeyValues"):
        return f"pasa el RowID a la columna {m['newColumnName4RowKeyValues']}"

    if "numOfColumns" in m:
        archivo = (m.get("DataURL") or "").split("/")[-1].replace("%20", " ")
        return f"lee {m['numOfColumns']} columnas de {archivo}"

    if "filename" in m:
        return f"escribe {m['filename'].split(chr(92))[-1]}"

    if "intersection_of_columns" in m:
        return "une verticalmente las dos entradas"

    return ""


def detalle(nid, tipo, m):
    print(f"\n{'=' * 70}")
    print(f"NODO #{nid}  -  {tipo}")
    print("=" * 70)

    reales, comentarios = reglas(m)
    if reales:
        print("\nLOGICA REAL")
        for linea in traducir_regla(m, reales):
            print(linea)

    if reales or comentarios:
        print(f"\nREGLAS TAL CUAL ({len(reales)} reales, {len(comentarios)} comentarios de plantilla)")
        for r in reales:
            print(f"    {r}")
        for c in comentarios:
            print(f"    (ignorar) {c}")

    if "include" in m:
        modo = "CONSERVA" if m["include"] == "true" else "DESCARTA"
        print(f"\n  include = {m['include']}  ->  {modo} las filas que cumplen la regla")

    if "expression" in m:
        print(f"\nFORMULA\n    {m['expression']}")
        print(f"    resultado en la columna: {m.get('replaced_column')}")

    if m.get("replace-column-name"):
        print(f"\n  columna que reemplaza: {m['replace-column-name']}")

    if "leftTableJoinPredicate/0" in m:
        print("\nJOIN")
        print(f"    modo   : {m.get('joinMode')}")
        print(f"    llaves : {m['leftTableJoinPredicate/0']} = {m['rightTableJoinPredicate/0']}")
        der = [m[k] for k in sorted(m) if re.fullmatch(r"rightIncludeCols/\d+", k)]
        if m.get("rightIncludeAll") == "true":
            print("    trae del lado derecho: todas las columnas")
        else:
            print(f"    trae del lado derecho: {der}")
        print(f"    elimina la llave derecha: {m.get('rmRightJoinCols')}")

    if "all_columns/0/old_column_name" in m:
        print("\nRENOMBRES")
        i = 0
        while f"all_columns/{i}/old_column_name" in m:
            print(f"    {m[f'all_columns/{i}/old_column_name']} -> {m[f'all_columns/{i}/new_column_name']}")
            i += 1

    if "grouByColumns/InclList/array-size" in m:
        n = int(m["grouByColumns/InclList/array-size"])
        print(f"\nGROUPBY: agrupa por {n} columna(s)")
        for i in range(n):
            print(f"    {m[f'grouByColumns/InclList/{i}']}")
        met = [m[k] for k in sorted(m, key=lambda x: (len(x), x))
               if re.fullmatch(r"aggregationColumn/aggregationMethod/\d+", k)]
        if met:
            print(f"\n  AGREGACIONES ({len(met)}):")
            for i, metodo in enumerate(met):
                col = m.get(f"aggregationColumn/columnNames/{i}", "?")
                print(f"    {metodo:<12} {col}")

    if "column-filter/excluded_names/array-size" in m:
        n = int(m["column-filter/excluded_names/array-size"])
        print(f"\nCOLUMN FILTER (modo {m.get('column-filter/enforce_option')})")
        print(f"  excluye {n} columna(s):")
        for i in range(n):
            print(f"    {m[f'column-filter/excluded_names/{i}']}")

    if "selected-column" in m:
        print("\nCONVERSION DE FECHA")
        print(f"    {m['selected-column']} -> {m.get('new-column-name')}")
        print(f"    formato: {m.get('date-format')}")

    if "columnName" in m:
        print(f"\n  cuenta valores de: {m['columnName']}")

    if "numOfColumns" in m:
        n = int(m["numOfColumns"])
        print(f"\nFILE READER: {n} columnas")
        print(f"  archivo: {m.get('DataURL')}")
        for i in range(n):
            clase = m[f"ColumnProperties/{i}/ColumnClass/cell_class"].split(".")[-1]
            print(f"    {m[f'ColumnProperties/{i}/ColumnName']:<32} {clase}")

    if "filename" in m:
        print(f"\nSALIDA\n    {m['filename']}")


def main():
    zf, nodos = cargar()
    args = [a for a in sys.argv[1:]]

    if "--reglas" in args:
        print("TODAS LAS REGLAS DEL FLUJO\n")
        for nid in sorted(nodos, key=int):
            tipo, ruta, _ = nodos[nid]
            m = config(zf, ruta)
            reales, _ = reglas(m)
            for r in reales:
                modo = ""
                if "include" in m:
                    modo = "  [CONSERVA]" if m["include"] == "true" else "  [DESCARTA]"
                print(f"  #{nid:<5} {r}{modo}")
        return

    if not args:
        print(f"{len(nodos)} nodos en {KNWF.name}\n")
        print(f"  {'nodo':<7} {'tipo':<24} que hace")
        print("  " + "-" * 100)
        for nid in sorted(nodos, key=int):
            tipo, ruta, _ = nodos[nid]
            print(f"  #{nid:<6} {tipo[:23]:<24} {resumen(config(zf, ruta))}")
        print("\nDetalle de uno:      python ver_nodo.py 25")
        print("Solo las reglas:     python ver_nodo.py --reglas")
        return

    nid = args[0].lstrip("#")
    if nid not in nodos:
        print(f"El nodo #{nid} no existe. Corre sin argumentos para ver la lista.")
        return

    tipo, ruta, _ = nodos[nid]
    if "--xml" in args:
        print(zf.read(ruta).decode("utf-8"))
    else:
        detalle(nid, tipo, config(zf, ruta))


if __name__ == "__main__":
    main()
