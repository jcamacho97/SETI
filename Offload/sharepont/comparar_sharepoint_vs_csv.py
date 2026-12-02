import sys, csv, json, re, datetime
from collections import Counter, defaultdict
sys.path.insert(0, r'C:\Users\CAA4746\Documents\SETI\flujos\Mapeos-SHAREPOINT')
from sp_conexion import token, get, GRAPH, items
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

CARPETA = r'C:\Users\CAA4746\Documents\SETI\Offload\sharepont'
OUT = CARPETA + r'\Informe_comparacion_SharePoint_vs_CSV.xlsx'

# (lista SharePoint, csv, campo clave SP, campo descripcion SP)
PARES = [
    ('CAT_PROCESSING_CODE', 'CAT_PROCESSING_CODE.csv', 'PROCESSING_CODE',            'PROCESSING_CODE_DESCRIPTION'),
    ('CAT_RED_EMISOR',      'CAT_RED_EMISOR.csv',      'ACQUIRING_INSTITUTION_CODE', 'ACQUIRING_NETWORK'),
    ('CAT_CODE_RESPONSE',   'CAT_CODIGO_RESPUESTA.csv','RESPONSE_CODE',              'RESPONSE_CODE_DESCRIPTION'),
]

def s(v):
    if v is None: return ''
    if isinstance(v, float) and v == int(v): v = int(v)
    return str(v)

def leer_csv(f):
    raw = open(f'{CARPETA}\\{f}', 'rb').read().decode('utf-8-sig')
    rows = list(csv.reader(raw.splitlines(), delimiter=';'))
    return rows[0], rows[1:]

tk = token()
site = get(f"{GRAPH}/sites/ficohsa0.sharepoint.com:/sites/PCAD-DEVQA/OFFL_DEV", tk)
listas = {l['name']: l for l in get(f"{GRAPH}/sites/{site['id']}/lists", tk, {"$select": "id,name,displayName"})["value"]}

def tipos(vals):
    return Counter(type(v).__name__ for v in vals)

resultados = {}
for lista, csvf, kf, df in PARES:
    cab, filas_csv = leer_csv(csvf)
    sp = items(tk, site, listas[lista])
    # tipos tal como los devuelve SharePoint (numero vs texto)
    t_k, t_d = tipos([r.get(kf) for r in sp]), tipos([r.get(df) for r in sp])
    csv_pairs = [(f[0], f[1]) for f in filas_csv]
    sp_pairs = [(s(r.get(kf)), s(r.get(df)), r) for r in sp]
    # clave -> lista de descripciones
    cmap, smap = defaultdict(list), defaultdict(list)
    for k, d in csv_pairs: cmap[k].append(d)
    for k, d, r in sp_pairs: smap[k].append((d, r))
    detalle = []
    for k in sorted(set(cmap) | set(smap), key=lambda x: (not x.isdigit(), int(x) if x.isdigit() else 0, x)):
        cd, sd = cmap.get(k, []), smap.get(k, [])
        if not sd:
            for d in cd: detalle.append((k, d, '', 'FALTA EN SHAREPOINT', '', ''))
        elif not cd:
            for d, r in sd: detalle.append((k, '', d, 'SOBRA EN SHAREPOINT', r.get('ID'), s(r.get('Created'))[:10]))
        else:
            sdd = [d for d, _ in sd]; rest = list(sdd)
            for d in cd:
                if d in rest:
                    rest.remove(d)
                    r = next(r for dd, r in sd if dd == d)
                    detalle.append((k, d, d, 'IGUAL', r.get('ID'), s(r.get('Created'))[:10]))
                else:
                    # parecida (espacios / mayusculas)?
                    norm = lambda x: re.sub(r'\s+', ' ', x).strip().lower()
                    cand = next((x for x in rest if norm(x) == norm(d)), None)
                    if cand is not None:
                        rest.remove(cand); r = next(r for dd, r in sd if dd == cand)
                        detalle.append((k, d, cand, 'DIFIERE SOLO EN ESPACIOS/MAYUSCULAS', r.get('ID'), s(r.get('Created'))[:10]))
                    elif rest:
                        x = rest.pop(0); r = next(r for dd, r in sd if dd == x)
                        detalle.append((k, d, x, 'DESCRIPCION DISTINTA', r.get('ID'), s(r.get('Created'))[:10]))
                    else:
                        detalle.append((k, d, '', 'FALTA EN SHAREPOINT (clave repetida en el CSV)', '', ''))
            for x in rest:
                r = next(r for dd, r in sd if dd == x)
                detalle.append((k, '', x, 'SOBRA EN SHAREPOINT (clave repetida)', r.get('ID'), s(r.get('Created'))[:10]))
    dup_csv = {k: v for k, v in cmap.items() if len(v) > 1}
    dup_sp = {k: [d for d, _ in v] for k, v in smap.items() if len(v) > 1}
    creados = sorted({s(r.get('Created'))[:10] for r in sp}); autores = Counter()
    for r in sp:
        a = r.get('AuthorLookupId') or r.get('Author')
        autores[s(a)] += 1
    resultados[lista] = dict(csv=csvf, cab=cab, kf=kf, df=df, n_csv=len(filas_csv), n_sp=len(sp), detalle=detalle,
                             dup_csv=dup_csv, dup_sp=dup_sp, t_k=dict(t_k), t_d=dict(t_d),
                             creados=creados, vacios_sp=sum(1 for k, d, _ in sp_pairs if not k or not d),
                             titulos=sum(1 for r in sp if s(r.get('Title'))), campos=sorted(sp[0].keys()) if sp else [])

json.dump({k: {kk: vv for kk, vv in v.items() if kk != 'detalle'} | {'estados': dict(Counter(x[3] for x in v['detalle']))}
           for k, v in resultados.items()}, open('sp_resumen.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)

# ---------------- Excel ----------------
wb = openpyxl.Workbook()
H = Font(bold=True, color='FFFFFF'); HF = PatternFill('solid', fgColor='1F4E78')
VERDE = PatternFill('solid', fgColor='C6EFCE'); ROJO = PatternFill('solid', fgColor='FFC7CE'); AMAR = PatternFill('solid', fgColor='FFEB9C')
def cab(ws, row, vals):
    for i, v in enumerate(vals, 1):
        c = ws.cell(row, i, v); c.font = H; c.fill = HF; c.alignment = Alignment(wrap_text=True, vertical='center')
def ancho(ws, w):
    for i, x in enumerate(w, 1): ws.column_dimensions[get_column_letter(i)].width = x

ws = wb.active; ws.title = 'Resumen'
ws['A1'] = 'Comparacion CSV vs listas de SharePoint (sitio OFFL_DEV)'; ws['A1'].font = Font(bold=True, size=14)
ws['A2'] = f'Generado: {datetime.datetime.now():%Y-%m-%d %H:%M} | Sitio: {site["webUrl"]} | Solo lectura'
cab(ws, 4, ['Lista SharePoint', 'CSV', 'Filas CSV', 'Items SharePoint', 'Iguales', 'Faltan en SharePoint', 'Sobran en SharePoint',
            'Descripcion distinta', 'Solo espacios/mayusculas', 'Resultado'])
r = 5
for lista, d in resultados.items():
    e = Counter(x[3].split(' (')[0] for x in d['detalle'])
    falta, sobra = e['FALTA EN SHAREPOINT'], e['SOBRA EN SHAREPOINT']
    dist, esp = e['DESCRIPCION DISTINTA'], e['DIFIERE SOLO EN ESPACIOS/MAYUSCULAS']
    ok = (falta == 0 and sobra == 0 and dist == 0 and esp == 0)
    vals = [lista, d['csv'], d['n_csv'], d['n_sp'], e['IGUAL'], falta, sobra, dist, esp, 'IDENTICAS' if ok else 'CON DIFERENCIAS']
    for i, v in enumerate(vals, 1): ws.cell(r, i, v)
    ws.cell(r, 10).fill = VERDE if ok else ROJO; r += 1
ws.cell(r + 1, 1, 'Como se comparo').font = Font(bold=True)
notas = ['La clave y la descripcion se comparan por POSICION de columna (el CSV y la lista usan nombres distintos):',
         '   CAT_PROCESSING_CODE: PRCODE / DETALLE_PROCESSING_CODE  ->  PROCESSING_CODE / PROCESSING_CODE_DESCRIPTION',
         '   CAT_RED_EMISOR: ACQINST / RED_ADQUIRENTE  ->  ACQUIRING_INSTITUTION_CODE / ACQUIRING_NETWORK',
         '   CAT_CODIGO_RESPUESTA.csv: RESPCODE / DETALLA_CODIGO_RESPUESTA  ->  lista CAT_CODE_RESPONSE: RESPONSE_CODE / RESPONSE_CODE_DESCRIPTION',
         'Comparacion exacta, caracter por caracter. Si no coincide exacto se revisa si solo cambian espacios o mayusculas.',
         'La lista CAT_CODE_RESPONSE se asocio con CAT_CODIGO_RESPUESTA.csv por indicacion del usuario.']
for i, t in enumerate(notas): ws.cell(r + 2 + i, 1, t)
ancho(ws, [26, 26, 11, 15, 10, 20, 20, 18, 22, 18])

for lista, d in resultados.items():
    w = wb.create_sheet(f'Detalle {lista}'[:31])
    cab(w, 1, [f'Clave ({d["cab"][0]} / {d["kf"]})', f'Descripcion CSV ({d["cab"][1]})', f'Descripcion SharePoint ({d["df"]})', 'Estado', 'ID item SharePoint', 'Creado (SharePoint)'])
    for i, row in enumerate(d['detalle'], 2):
        for j, v in enumerate(row, 1): w.cell(i, j, v)
        w.cell(i, 4).fill = VERDE if row[3] == 'IGUAL' else (AMAR if 'ESPACIOS' in row[3] else ROJO)
    ancho(w, [26, 42, 42, 40, 16, 18]); w.freeze_panes = 'A2'; w.auto_filter.ref = f'A1:F{len(d["detalle"]) + 1}'

w = wb.create_sheet('Diferencias')
cab(w, 1, ['Lista', 'Clave', 'Descripcion CSV', 'Descripcion SharePoint', 'Estado', 'ID item'])
i = 2
for lista, d in resultados.items():
    for row in d['detalle']:
        if row[3] != 'IGUAL':
            for j, v in enumerate((lista, row[0], row[1], row[2], row[3], row[4]), 1): w.cell(i, j, v)
            i += 1
if i == 2: w.cell(2, 1, 'Sin diferencias: las tres listas coinciden con los CSV.')
ancho(w, [24, 14, 42, 42, 44, 12]); w.freeze_panes = 'A2'

w = wb.create_sheet('Calidad de datos')
cab(w, 1, ['Lista', 'Dato', 'Valor'])
rows = []
for lista, d in resultados.items():
    rows += [(lista, 'Claves repetidas en el CSV', json.dumps(d['dup_csv'], ensure_ascii=False) if d['dup_csv'] else 'ninguna'),
             (lista, 'Claves repetidas en SharePoint', json.dumps(d['dup_sp'], ensure_ascii=False) if d['dup_sp'] else 'ninguna'),
             (lista, 'Items SharePoint con clave o descripcion vacia', d['vacios_sp']),
             (lista, 'Tipo de dato de la clave en SharePoint', json.dumps(d['t_k'])),
             (lista, 'Tipo de dato de la descripcion en SharePoint', json.dumps(d['t_d'])),
             (lista, 'Items con valor en la columna Title (Titulo)', d['titulos']),
             (lista, 'Fechas de creacion de los items', ', '.join(d['creados']))]
for i, row in enumerate(rows, 2):
    for j, v in enumerate(row, 1): w.cell(i, j, v)
ancho(w, [24, 48, 90])
wb.save(OUT)
print('OK', OUT)
for lista, d in resultados.items():
    print(lista, 'csv', d['n_csv'], 'sp', d['n_sp'], dict(Counter(x[3] for x in d['detalle'])), '| dup csv', d['dup_csv'], '| dup sp', d['dup_sp'], '| tipos', d['t_k'], d['t_d'], '| vacios', d['vacios_sp'], '| titulos', d['titulos'])
