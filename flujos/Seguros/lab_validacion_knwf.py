import csv
import re
import shutil
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET


BASE = Path(__file__).resolve().parent
DATOS = BASE / "datos"
KNWF = BASE / "Seguros.knwf"
TMP = BASE / ".knwf_lab_tmp"


def read_csv(name):
    path = DATOS / name
    for encoding in ("utf-8-sig", "latin-1", "ISO-8859-1"):
        try:
            with path.open("r", encoding=encoding, newline="") as f:
                rows = list(csv.DictReader(f))
            return rows, encoding
        except UnicodeDecodeError:
            continue
    raise RuntimeError(f"No se pudo leer {path}")


def clean_amount(value):
    if value is None:
        return None
    value = str(value).strip().replace(",", "")
    if value in ("", "=", "NULL"):
        return None
    try:
        return float(value)
    except ValueError:
        return None


def as_num_text(value):
    if value is None:
        return ""
    value = str(value).strip()
    if value.endswith(".0"):
        value = value[:-2]
    return value


def extract_knwf_settings():
    if TMP.exists():
        shutil.rmtree(TMP)
    TMP.mkdir(parents=True)
    with zipfile.ZipFile(KNWF) as zf:
        zf.extractall(TMP)

    details = {}
    for node_id in ("2387", "2388", "2385", "1297", "2035", "2034", "1066"):
        matches = list((TMP / "Seguros").glob(f"* (#{node_id})/settings.xml"))
        if not matches:
            continue
        path = matches[0]
        rel = str(path.relative_to(TMP / "Seguros"))
        text = path.read_text(encoding="utf-8", errors="ignore")
        rules = re.findall(r'<entry key="\d+" type="xstring" value="([^"]*)"', text)
        include_match = re.search(r'<entry key="include" type="xboolean" value="([^"]+)"', text)
        join_mode = re.search(r'<entry key="joinMode" type="xstring" value="([^"]+)"', text)
        details[node_id] = {
            "settings_file": rel,
            "rules": [r for r in rules if "=&gt;" in r or "=>" in r],
            "include": include_match.group(1) if include_match else None,
            "joinMode": join_mode.group(1) if join_mode else None,
        }

    shutil.rmtree(TMP)
    return details


def group_count(rows, col):
    return Counter((row.get(col) or "NULL") for row in rows)


def print_top(title, counter, limit=25):
    print(f"\n## {title}")
    for key, value in counter.most_common(limit):
        print(f"{key!r}: {value}")


def build_1921(df_1066):
    df_1921 = []
    for row in df_1066:
        out = dict(row)
        if out.get("usuarioIngresoCert") == "hn06122":
            out["usuarioIngresoCert"] = "embenitez"
        elif out.get("usuarioIngresoCert") == "hn06163":
            out["usuarioIngresoCert"] = "dmmatute"
        elif out.get("usuarioIngresoCert") == "hn13669":
            out["usuarioIngresoCert"] = "fibaca"
        if out.get("FRECUENCIA_PAGO") == "ANUAL":
            out["Prima Mensual"] = out.get("PRIMAANUALIZADA")
        out["descripcion Producto"] = out.get("DESCRIPCIONPRODUCTO")
        out["Numero Certificado"] = out.get("NUMEROCERTIFICADO")
        out["Validacion Prima"] = out.get("VALIDACION_PRIMA")
        out["Valor Prima"] = out.get("Prima Mensual")
        if out.get("Validacion Prima") != "PRIMA PAGADA":
            continue
        codigo = out.get("codigoEmpleado")
        codigo2 = "" if codigo is None else str(codigo)
        codigo2 = codigo2.replace("hn", "").replace("HN", "").replace("SINCOD", "")
        out["CodigoEmpleado_2"] = codigo2
        if out.get("nombreEmpleado") is not None:
            out["nombreEmpleado"] = str(out["nombreEmpleado"]).upper()
        df_1921.append(out)
    return df_1921


def left_join(left_rows, right_rows, left_keys, right_keys):
    index = defaultdict(list)
    for row in right_rows:
        key = tuple(as_num_text(row.get(k)) for k in right_keys)
        index[key].append(row)

    joined = []
    matched = 0
    for left in left_rows:
        key = tuple(as_num_text(left.get(k)) for k in left_keys)
        hits = index.get(key)
        if not hits:
            joined.append(dict(left))
            continue
        matched += len(hits)
        for right in hits:
            out = dict(left)
            for k, v in right.items():
                if k in right_keys:
                    continue
                if k not in out:
                    out[k] = v
                else:
                    out[f"{k}_right"] = v
            joined.append(out)
    return joined, matched


def main():
    knwf = extract_knwf_settings()
    print("# LAB validacion KNWF vs datos")
    print("\n## Reglas KNWF extraidas")
    for node_id, info in knwf.items():
        print(f"Nodo {node_id}: include={info['include']} joinMode={info['joinMode']} file={info['settings_file']}")
        for rule in info["rules"]:
            print(f"  regla: {rule}")

    cobranzas, enc_cob = read_csv("cobranzas.csv")
    aperturas, enc_ape = read_csv("Aperturas1.csv")
    frecuencia, enc_frec = read_csv("FrecuenciaPagoPrima.csv")
    print("\n## Fuentes")
    print(f"cobranzas.csv rows={len(cobranzas)} encoding={enc_cob}")
    print(f"Aperturas1.csv rows={len(aperturas)} encoding={enc_ape}")
    print(f"FrecuenciaPagoPrima.csv rows={len(frecuencia)} encoding={enc_frec}")

    # Ramal cobranzas: 1334 -> 2387/2388 -> 2392 -> 2559 -> 1065
    df_1334 = []
    for row in cobranzas:
        out = dict(row)
        prima = clean_amount(out.get("PRIMAANUALIZADA"))
        out["Prima Mensual"] = None if prima is None else prima / 12
        df_1334.append(out)

    # KNWF: 2388 include=true for DOLAR; 2387 include=false for DOLAR.
    df_2388 = [r for r in df_1334 if r.get("MONEDAPOLIZA") == "DOLAR"]
    df_2387 = [r for r in df_1334 if r.get("MONEDAPOLIZA") != "DOLAR"]

    df_2391 = []
    for row in df_2388:
        out = dict(row)
        if clean_amount(out.get("NUMEROCERTIFICADO")) and out.get("Prima Mensual") is not None:
            out["Prima Mensual"] = out["Prima Mensual"] * 26.5631
        df_2391.append(out)

    df_2392 = df_2387 + df_2391
    df_2559 = []
    for row in df_2392:
        out = dict(row)
        if as_num_text(out.get("NUMEROCERTIFICADO")) == "89714" and out.get("NOMBRESCLIENTE") == "WENDY XIOMARA":
            out["NUMEROCERTIFICADO"] = "897141"
        df_2559.append(out)

    cols_1065 = [
        "FECHAULTIMOPAGO", "PRIMAANUALIZADA", "NUMEROIDENTIFICACION",
        "DESCRIPCIONPRODUCTO", "NUMEROCERTIFICADO", "NOMBRE_CLIENTE_COMPLETO",
        "FECHAPRIMERPAGO", "VALIDACION_PRIMA", "Prima Mensual",
    ]
    df_1065 = [{c: r.get(c) for c in cols_1065} for r in df_2559]

    print("\n## Ramal cobranzas")
    print(f"df_1334={len(df_1334)}")
    print(f"df_2388 DOLAR include=true={len(df_2388)}")
    print(f"df_2387 NO DOLAR include=false={len(df_2387)}")
    print(f"df_2392 concat={len(df_2392)}")
    print(f"df_1065={len(df_1065)}")

    # Ramal aperturas: 2061 -> 2385 -> 2592 -> 1941 -> 2368 -> 2560 -> 2575 -> 1297
    frec_by_cert = {}
    for row in frecuencia:
        cert = as_num_text(row.get("CERTIFICADO"))
        if cert and cert not in frec_by_cert:
            frec_by_cert[cert] = row.get("FRECUENCIA_PAGO")

    df_2061 = []
    for row in aperturas:
        out = dict(row)
        out["FRECUENCIA_PAGO"] = frec_by_cert.get(as_num_text(out.get("Certificado")))
        df_2061.append(out)

    df_2385 = []
    for row in df_2061:
        out = dict(row)
        if out.get("Producto") == "PPT":
            out["detalleDocumentos"] = "CON DOCUMENTO"
        df_2385.append(out)

    df_2592 = []
    for row in df_2385:
        out = dict(row)
        if as_num_text(out.get("Certificado")) == "274933":
            out["detalleDocumentos"] = "CON DOCUMENTO"
        df_2592.append(out)

    df_1941 = []
    for row in df_2592:
        out = dict(row)
        if as_num_text(out.get("Certificado")) == "89714" and out.get("Cliente") == "WENDY XIOMARA PEREIRA SANCHEZ":
            out["Certificado"] = "897141"
        df_1941.append(out)

    df_2368 = []
    for row in df_1941:
        out = dict(row)
        if out.get("usuarioIngresoCert") == "dynamo.hn.ws":
            out["detalleDocumentos"] = "CON DOCUMENTO"
        df_2368.append(out)

    df_2560 = []
    for row in df_2368:
        out = dict(row)
        if as_num_text(out.get("Certificado")) in ("262705", "88554"):
            out["Codigo Agencia"] = "70"
        df_2560.append(out)

    df_2575 = []
    for row in df_2560:
        out = dict(row)
        if as_num_text(out.get("Certificado")) in ("262705", "88554"):
            out["usuarioIngresoCert"] = "hn24554"
        df_2575.append(out)

    # KNWF: 1297 has SIN DOCUMENTO => TRUE, include=false.
    df_1297 = [r for r in df_2575 if r.get("detalleDocumentos") != "SIN DOCUMENTO"]
    df_1297_wrong = [r for r in df_2575 if r.get("detalleDocumentos") == "SIN DOCUMENTO"]

    print("\n## Ramal aperturas")
    print(f"df_2061={len(df_2061)}")
    print(f"df_2385={len(df_2385)}")
    print(f"df_2575={len(df_2575)}")
    print(f"df_1297 KNWF include=false NO SIN DOCUMENTO={len(df_1297)}")
    print(f"df_1297 si se implementa al reves SIN DOCUMENTO={len(df_1297_wrong)}")
    print_top("df_2575 usuarioIngresoCert", group_count(df_2575, "usuarioIngresoCert"), 15)
    print_top("df_1297 usuarioIngresoCert", group_count(df_1297, "usuarioIngresoCert"), 15)

    # Join 1066.
    df_1066, matched_1066 = left_join(
        df_1065,
        df_1297,
        ("NUMEROCERTIFICADO", "DESCRIPCIONPRODUCTO"),
        ("Certificado", "Producto"),
    )
    df_1066_wrong, matched_wrong = left_join(
        df_1065,
        df_1297_wrong,
        ("NUMEROCERTIFICADO", "DESCRIPCIONPRODUCTO"),
        ("Certificado", "Producto"),
    )

    print("\n## Nodo 1066")
    print(f"matches con KNWF={matched_1066}")
    print(f"matches con 1297 invertido={matched_wrong}")
    print_top("df_1066 usuarioIngresoCert con KNWF", group_count(df_1066, "usuarioIngresoCert"), 20)
    print_top("df_1066 usuarioIngresoCert con 1297 invertido", group_count(df_1066_wrong, "usuarioIngresoCert"), 20)

    # Chain after 1066: 1209 -> 2597 -> 1068 -> 1563 -> 1070 -> 1072 -> 1920 -> 1073 -> 1921.
    df_1921 = build_1921(df_1066)
    df_1921_wrong = build_1921(df_1066_wrong)

    df_2035 = [r for r in df_1921 if r.get("usuarioIngresoCert") in ("robot.hn.ws", "dynamo.hn.ws")]
    df_2034_knwf = [r for r in df_1921 if r.get("usuarioIngresoCert") != "robot.hn.ws"]
    df_2034_wrong = [r for r in df_1921 if r.get("usuarioIngresoCert") == "robot.hn.ws"]

    print("\n## Nodos 1921/2035/2034")
    print(f"df_1921={len(df_1921)}")
    print(f"df_1921 con 1297 invertido={len(df_1921_wrong)}")
    print(f"df_2035 robot/dynamo include=true={len(df_2035)}")
    print(f"df_2034 KNWF include=false NO robot={len(df_2034_knwf)}")
    print(f"df_2034 si se implementa al reves SOLO robot={len(df_2034_wrong)}")
    print_top("df_1921 usuarioIngresoCert", group_count(df_1921, "usuarioIngresoCert"), 25)
    print_top("df_1921 usuarioIngresoCert con 1297 invertido", group_count(df_1921_wrong, "usuarioIngresoCert"), 25)

    print("\n## Muestras df_2035")
    for row in df_2035[:20]:
        print({
            "Numero Certificado": row.get("Numero Certificado"),
            "descripcion Producto": row.get("descripcion Producto"),
            "usuarioIngresoCert": row.get("usuarioIngresoCert"),
            "CodigoEmpleado_2": row.get("CodigoEmpleado_2"),
            "codigoEmpleado": row.get("codigoEmpleado"),
        })

    print("\n## Caso control 159802/PPT")
    for label, rows in (("df_1065", df_1065), ("df_1297", df_1297), ("df_1066", df_1066), ("df_1921", df_1921)):
        hits = [
            r for r in rows
            if as_num_text(r.get("NUMEROCERTIFICADO") or r.get("Numero Certificado") or r.get("Certificado")) == "159802"
            and (r.get("DESCRIPCIONPRODUCTO") or r.get("descripcion Producto") or r.get("Producto")) == "PPT"
        ]
        print(f"{label}: {len(hits)}")
        for row in hits[:3]:
            print({
                "cert": row.get("NUMEROCERTIFICADO") or row.get("Numero Certificado") or row.get("Certificado"),
                "prod": row.get("DESCRIPCIONPRODUCTO") or row.get("descripcion Producto") or row.get("Producto"),
                "usuarioIngresoCert": row.get("usuarioIngresoCert"),
                "detalleDocumentos": row.get("detalleDocumentos"),
                "Moneda": row.get("Moneda"),
                "Region": row.get("Region"),
            })


if __name__ == "__main__":
    main()
