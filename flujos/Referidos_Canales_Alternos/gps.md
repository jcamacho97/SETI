# GPS - Registro de trabajo (1 semana)

Detalle técnico día a día del trabajo realizado sobre el flujo Referidos Canales Alternos
(Rama A — Migración Canales Alternos, y Rama B — Mix Retiros ATM vs Ventanilla). Cada
nodo referenciado corresponde a un nodo real de KNIME extraído de
`Referidos_Canales_Alternos.knwf` y desarrollado/validado en `nb_referidos_canales_alternos.ipynb`.

Todos los días arrancan con las reuniones fijas del equipo:

- "Daily" del equipo.
- "Checkpoint" de avance técnico.
- "Transferencia KN Reportes Productividad".

## Semana única — Lineage, Rama A y Rama B completas

### Lunes 13/07

"Mañana"
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Arranque del flujo Referidos Canales Alternos. Se intenta extraer el orden de nodos
  desde `Referidos_Canales_Alternos.svg` (mismo método que se usó para `seguros.svg`),
  pero el texto del diagrama viene vectorizado (paths, no `<text>`) — no hay nada
  extraíble. Se abre `Referidos_Canales_Alternos.knwf` como zip: adentro sí está el
  proyecto KNIME completo (`workflow.knime` + una carpeta `settings.xml` por nodo), a
  diferencia de Seguros donde solo se tenía el SVG.

"Tarde"
- Reconstrucción completa del grafo de nodos a partir de `workflow.knime`: 28 nodos y
  26 conexiones. Se identifican las 5 fuentes (File Reader "2417/2441/2442/2447", XLS
  Reader "2590") y las 3 salidas (CSV Writer "2424/2457/2523").
- Redacción de `lineage_referidos_canales_alternos.md`: camino completo de la Rama A
  (2417,2419,2517,2518,2433,2434,2420,2424, con la rama auxiliar 2590,2422 y la salida
  alterna 2523) y de la Rama B (2442,2444,2443,2445,2446,2450,2452 cruzando con
  2447,2448,2449,2451 en el nodo 2453,2454,2455,2456,2457), diagrama textual y
  observaciones críticas: rutas de archivo del equipo de `lflores` sin remapear, el Rule
  Engine 2433 dependiendo de que el join 2419 haya traído `CODIGOAGENCIAT24`, el
  Rule-based Row Filter 2445 descartando terminales sin mapeo, el `LeftOuterJoin` del
  nodo 2453 como riesgo de universo incompleto, y los nodos *(deprecated)* del KNIME
  original.

### Martes 14/07

"Mañana"
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Extracción de esquema para las dos fuentes de la Rama A (`Base_Canales_Alternos.csv`,
  `Maestro_Consolidado.csv`): tipo inferido y longitud máxima observada por columna,
  leyendo el csv completo (no una muestra).

"Tarde"
- Cruce del esquema inferido contra el esquema real ya confirmado en Fabric para
  `Maestro_Consolidado` (reusando `Seguros/esquemas.md`, dado que es la misma tabla que
  usa el flujo de Seguros). Se detecta que `CODIGO_ASESOR_VASA` en este csv parece
  entero (todos los valores no vacíos son `0`), pero el esquema real de Fabric ya lo
  tiene como `string` — no hay que retiparlo solo por esta muestra.
- Redacción de `esquema_tablas_rama_a.md` con los avisos críticos: texto literal
  `"NULL"` (no vacío real) en `ID` y `COD_AGENCIA`, BOM al inicio de ambos archivos
  (mismo fenómeno que ya se ve como `%%65279...` dentro del propio `.knwf`), delimitador
  distinto entre las dos fuentes (`,` vs `;`), y `COD_AGENCIA`/`CODIGOAGENCIAT24` sin
  caber en Int32.

### Miércoles 15/07

"Mañana"
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Construcción de `fuentes/carga_base_canales_alternos.py`: loader con
  `.option("nullValue", "NULL")` para no perder el tipo numérico de `ID`/`COD_AGENCIA`,
  limpieza de BOM en el nombre de columna, y cast explícito de `Fecha` a `string` para
  evitar que quede como `timestamp` por el formato ISO.
- Arranque de `nb_referidos_canales_alternos.ipynb`, Rama A: nodo "2422" (String
  Manipulation — `lowerCase(USUARIORED)`), nodo "2419" (Joiner — `USUARIO` =
  `USUARIORED` en minúsculas, agrega `CODIGOEMPLEADO`/`CODIGOAGENCIAT24`).

"Tarde"
- Nodo "2517" (Column Aggregator — `Concatenate = Fecha + "-" + CLIENTE`), nodo
  "2523" (salida "antes de eliminar duplicados", directo desde 2517).
- Nodo "2518" (GroupBy por `Concatenate` con lista explícita de 17 columnas — se
  confirma que replicar la lista real del nodo, en vez de agregar "todas las columnas",
  es lo que hace que `Cantidad_Cambio_de_Pin` se descarte solo en este paso: esa columna
  no existía cuando se configuró el nodo real en KNIME).
- Nodo "2433" (Rule Engine — rellena `COD_AGENCIA` faltante con `CODIGOAGENCIAT24`),
  nodo "2434" (drop de `Concatenate`/`CODIGOAGENCIAT24`), nodo "2420" (Column
  Resorter, columnas nuevas al final), nodo "2424" (salida final). Cierre de la Rama A
  en el notebook.

### Jueves 16/07

"Mañana"
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Laboratorio de validación de la Rama A contra los csv reales de `fuentes/`. Sin sesión
  Spark disponible en este entorno, se replica cada paso (join, `concat_ws`,
  `groupBy`+`first`, regla de agencia) a mano en PowerShell.
- "Hallazgo crítico": el dedupe por `Fecha + CLIENTE` colapsa 804 de las 811 filas con
  `CLIENTE` vacío (68.7% de toda la pérdida del dedupe), concentradas en `TICKET` tipo
  `Z0xx` / "Remitido a canal alterno / digital" — el objeto central de este reporte, no
  un caso raro.
- Cruce contra Maestro Empleados: 89% de match (2665/2995); causa raíz aislada en las
  330 filas sin cruce (empleado existe, pero `USUARIORED` vacío o con un dígito distinto
  al de `USUARIO`). Relleno de `COD_AGENCIA` exitoso en el 87% de los casos que lo
  necesitaban.
- Redacción de `laboratorio_rama_a.md`, `preguntasfuncionales.md` (3 preguntas) y
  `pendientestecnicos.md` con el cierre de la Rama A.

"Tarde"
- Llegan a `fuentes/` las 3 fuentes de la Rama B: `Listado de agencias - ATM.csv`,
  `Base Transacciones ATM.csv`, `Retiros Agencias.csv` (esta última con volumen real:
  87,843 filas).
- Extracción de esquema: se detecta que `Listado de agencias - ATM.csv` viene en
  "Windows-1252 sin BOM" (las otras dos fuentes de esta rama son UTF-8 con BOM), y que
  `ACCOUNT_1` en `Retiros Agencias.csv` no es numérica — es un número de cuenta con
  prefijo de moneda (`HNL100005396`) — aunque no es un problema porque el nodo real la
  usa solo con `Count`, nunca con `Sum`.
- Redacción de `esquema_tablas_rama_b.md`. Construcción de los tres scripts de carga
  (`carga_listado_agencias_atm.py` con `encoding=windows-1252`,
  `carga_base_transacciones_atm.py`, `carga_retiros_agencias.py`).

### Viernes 17/07

"Mañana"
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Desarrollo completo de la Rama B en el notebook: nodo "2444" (strip de
  `acc_termid` — confirmado necesario porque el 100% de los valores del csv traen
  padding de espacios), nodo "2443" (Joiner — Trnx ATM + Listado de agencias), nodo
  "2445" (filtro de terminales sin `Código T24`), nodo "2446" (GroupBy por agencia:
  `Sum` de `registros`, `First` para identidad del ATM), nodos "2450/2452"
  (renombrado), nodo "2448" (Count de retiros de ventanilla por agencia), nodo
  "2451" (renombrado), nodo "2453" (Joiner final ATM vs Ventanilla), nodos
  "2454/2455" (`Total_Trnx` y `Porcentaje_Trnx ATM`), nodo "2456" (orden final),
  nodo "2457" (salida).

"Tarde"
- Laboratorio de validación de la Rama B contra los csv reales (`Retiros Agencias.csv`
  con volumen real, no una muestra chica).
- "Hallazgo crítico 1": el `LeftOuterJoin` del nodo 2453 arranca desde la rama ATM —
  116 de 198 agencias (59%) con retiros de ventanilla reales nunca llegan al reporte
  final, porque solo 82 agencias tienen algún ATM mapeado.
- "Hallazgo crítico 2": `Listado de agencias - ATM.csv` solo mapea 125 de los 581
  terminales que realmente operan — medido en volumen de transacciones, el 63.5% de las
  transacciones ATM se descarta en el filtro del nodo 2445.
- "Hallazgo 3": 31 de las 82 agencias del reporte final tienen más de un ATM, y el
  nodo 2446 solo identifica uno (`First`) mientras suma las transacciones de todos.
- Redacción de `laboratorio_rama_b.md` y actualización de `preguntasfuncionales.md`
  (3 preguntas nuevas, 6 en total entre las dos ramas) y `pendientestecnicos.md`.
- "Sesión con Leidy" para repasar las 6 preguntas funcionales acumuladas: pérdida de
  filas por `CLIENTE` vacío en el dedupe (Rama A), cruce por `CODIGOEMPLEADO` vs.
  `USUARIORED` (Rama A), si `Cantidad_Cambio_de_Pin` debe llegar a la salida (Rama A),
  universo de agencias del reporte Mix ATM/Ventanilla (Rama B), actualización del
  listado de agencias ATM (Rama B), e identificación del ATM cuando una agencia tiene
  varios (Rama B).
- Cierre de sprint: repaso general de las dos ramas contra el estado real en Fabric
  (tablas todavía sin cargar, ver `pendientestecnicos.md`) y definición de qué queda
  para la siguiente semana según lo que resuelva Leidy.
