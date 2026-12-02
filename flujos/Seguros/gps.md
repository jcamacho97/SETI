# GPS - Registro de trabajo (3 semanas)

Detalle tÃ©cnico dÃ­a a dÃ­a del trabajo realizado sobre `nb_seguros.ipynb` (flujos 2, 3 y
1079) y de lo que sigue. Cada nodo referenciado corresponde a un nodo real de KNIME
documentado en `instrucciones.md` y desarrollado/validado en el notebook.

Todos los dÃ­as arrancan con las reuniones fijas del equipo:

- **Daily** del equipo.
- **Checkpoint** de avance tÃ©cnico.
- **Transferencia KN Reportes Productividad**.

## Semana 1 â€” Desarrollo flujo 2 (salida 1080) y flujo 3 (ColocaciÃ³n PAF + Cobranza PAF)

### Lunes

**MaÃ±ana**
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Lectura de `seguros.svg` e `instrucciones.md` para reconstruir la cadena completa del
  flujo 2: nodo **2574** (Concatenate â€” uniÃ³n vertical de colocaciÃ³n auto + rezago seguro
  auto), nodo **2416** (Rule Engine â€” reemplaza USUARIO segÃºn POLIZA), nodo **2394**
  (String Manipulation â€” `substr(USUARIO, 2)` + limpieza de caracteres sueltos), nodo
  **2395** (String to Number â€” cast de USUARIO a entero).

**Tarde**
- Nodo **2393** (Joiner â€” USUARIO = CODIGOEMPLEADO contra Maestro Empleados), nodo **2396**
  (Column Rename â€” INICIO_ENDOSOâ†’FECHA_APERTURA, USUARIOâ†’COD_EMPLEADO,
  CODIGOAGENCIAT24â†’COD_AGENCIA, VENDEDORâ†’NOMBRE_COLABORADOR, CODMONEDAâ†’MONEDA), nodo
  **2071** (Joiner â€” NUMERO_IDENTIDAD = LEGAL_ID contra id_t24). Ajustado contra KNWF: `NUMERO_IDENTIDAD` viene como `StringCell` en los File Reader #2067/#2573; el notebook conserva texto y falla si Fabric lo entrega como numero.

### Martes

**MaÃ±ana**
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Nodo **2398** (Rule Engine â€” GENDER â†’ Genero, con default "No Aplica"), nodo **2397**
  (String to Date/Time â€” FECHA_APERTURA). La ficha del nodo indica formato `yyyy-MM-dd`
  pero el dato real en el csv fuente viene en `M/d/yyyy`; se implementa con el formato
  observado; el notebook ahora soporta los formatos validados con KNWF y muestras locales.
- Cierre del nodo **1080** (salida del flujo 2, `df_1080`).

**Tarde**
- Arranque del flujo 3: fuentes `df_colocacion_paf` / `df_cobranza_paf`.
- Nodo **2404** (Rule-based Row Filter â€” Activa = 1), nodo **2413** (Cell Splitter â€”
  separa "NÃºmero de GestiÃ³n" por "-").

### MiÃ©rcoles

**MaÃ±ana**
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Nodo **2405** (Joiner â€” cruce con Cobranza PAF por nÃºmero de cuenta), nodo **2406**
  (String Manipulation â€” upperCase de Propietario), nodo **2407** (Rule-based Row Filter â€”
  MONTO_LPS no nulo).

**Tarde**
- Nodo **2408** (Joiner â€” IDENTIDAD = LEGAL_ID contra id_t24), nodo **2409** (Joiner â€”
  cruce con Maestro Empleados por nombre), nodo **2471** (Column Filter, EnforceExclusion).

### Jueves

**MaÃ±ana**
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Nodo **2476** (String to Date/Time â€” Fecha_Completado; misma discrepancia de formato que
  el nodo 2397, documentado `dd/MM/yyyy` vs. real `M/d/yyyy H:mm` con hora incluida), nodo
  **2470** (Column Rename final: Info_Cuenta_Numero_de_Cuenta_2â†’Numero_de_Cuenta,
  Propietario_Nombre_completoâ†’Propietario_del_caso, etc.).

**Tarde**
- **Bug real encontrado y corregido**: el nodo 2405 no traÃ­a la columna IDENTIDAD (la
  ficha del nodo solo lista NUMCUENTA/MONTO_LPS/ESTADO/CARTERA), pero el nodo 2408 la
  necesita â€” el notebook iba a fallar por columna no encontrada. Corregido agregando
  IDENTIDAD al select del 2405.

### Viernes

**MaÃ±ana**
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- ConstrucciÃ³n del nodo **2474** (Concatenate â€” uniÃ³n de `df_2470` con la rama del
  compaÃ±ero, `df_2477`). Como esa rama todavÃ­a no existe, queda como paso a paso
  defensivo (`df_2474 = df_2470` mientras `df_2477` no estÃ© disponible).

**Tarde**
- Demo de avance: flujo 2 y flujo 3 corriendo de punta a punta con datos reales de
  `datos/`.
- Primera versiÃ³n de `preguntasfuncionales.md` y `pendientestecnicos.md` con los
  hallazgos de la semana.

## Semana 2 â€” ValidaciÃ³n con laboratorio, flujo 1079 completo y esquema real de Fabric

### Lunes

**MaÃ±ana**
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- No fue posible levantar una sesiÃ³n Spark local (Windows sin Hadoop/winutils
  configurado). Se arma un laboratorio en pandas (`lab_common.py`) que replica lÃ­nea por
  lÃ­nea la limpieza de columnas de `codigodecarga.py` y el mismo criterio de
  `inferSchema` de Spark, para poder validar el notebook con datos reales sin depender de
  una sesiÃ³n Spark.

**Tarde**
- ValidaciÃ³n del flujo 2 con datos reales: 21 de 22 filas cruzan en el nodo 2393. Se
  confirma empÃ­ricamente que si Fabric tipa `NUMERO_IDENTIDAD` como numero, el dato ya llega daÃ±ado frente a `LEGAL_ID`. El notebook ahora exige string para no ocultar esa pÃ©rdida.

### Martes

**MaÃ±ana**
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- ValidaciÃ³n del flujo 3: 34% de match en el nodo 2409, correlacionado casi perfectamente
  con el campo Ãrea (solo empleados de agencia estÃ¡n en Maestro_Consolidado); 34% de
  match tambiÃ©n en el nodo 2408. ConfirmaciÃ³n del nodo 2413 (Cell Splitter): sobre 2942
  gestiones activas, el 100% de "NÃºmero de GestiÃ³n" se separa en exactamente 2 partes.

**Tarde**
- TraducciÃ³n y ejecuciÃ³n del flujo 1079 completo (primera mitad): nodos **1334** (Prima
  Mensual), **2388/2387/2389/2390/2391/2392** (ramal DOLAR/LEMPIRA), **2559** (correcciÃ³n
  puntual de certificado), **1065** (selecciÃ³n ramal cobranzas), **1553** (ramal Inxu),
  **2555** (uniÃ³n cobranzas + cobranzasII), **1945** (normalizaciÃ³n maestro empleados),
  **2061** (join aperturas + frecuencia de pago), **2385/2592/1941/2368/2560/2575**
  (reglas de correcciÃ³n de documentos/certificados), **1297** (filtro SIN DOCUMENTO),
  **1066** (join principal cobranzas + aperturas).

### MiÃ©rcoles

**MaÃ±ana**
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- **Bug real encontrado**: el nodo 2387 filtraba `MONEDAPOLIZA == "DOLAR"` en vez de
  excluir DOLAR (el comentario de la celda decÃ­a lo correcto, el cÃ³digo no). Efecto
  medido: se perdÃ­a el 97% de `cobranzas.csv` (4182 de 4320 filas en LEMPIRA) y se
  duplicaban las 138 filas en DOLAR. Corregido en `nb_seguros.ipynb`.
- ContinuaciÃ³n de la traducciÃ³n: **1209/2597/1067/1068/1563/1070**, Camino A
  (**1072/1920/1073/1921/2035/2036/2039/2520/2037/2040**).

**Tarde**
- Camino B (**2034/1948/2041/2521**), consolidaciÃ³n
  (**2042/2043/2044/2045/2046/2047/1160/2515/2522**) y Metanode 1078 (nodos internos
  3â†’5â†’8â†’38â†’39â†’40â†’36â†’41â†’42, integraciÃ³n con Inxu).
- **Hallazgo estructural de mayor prioridad**: Camino A da 0 filas por diseÃ±o, no por
  falta de datos. La regla del nodo 2368 (`dynamo.hn.ws` â†’ "CON DOCUMENTO") voltea el
  100% de las filas de ese canal antes de que lleguen al filtro "SIN DOCUMENTO" del nodo
  1297, y `robot.hn.ws` no aparece ni una sola vez en `Aperturas1.csv`. Documentado como
  pregunta funcional de mayor prioridad (dos lecturas posibles: la regla 2368 es
  intencional y el filtro de Camino A quedÃ³ obsoleto, o la regla estÃ¡ mal ubicada).

### Jueves

**MaÃ±ana**
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Cierre del flujo 1079: Ramal ID (**1342/1928/1550**) conectado directamente al
  cÃ¡lculo de factores de prima (**2050/2062/2063/2064/2065/2258**), sin cruce contra
  histÃ³rico de seguros (**2429/2430/2431 eliminados**),
  selecciÃ³n final (**2066/1161**).
- Relectura completa de `instrucciones.md` (creciÃ³ a 1370 lÃ­neas). Se confirma la
  estructura real de tres hojas de salida del workflow original: SEGUROS_INXU (nodo 1079,
  desde `df_1161`), AUTO (nodo 1080) y **PAF (nodo 2414, no 2474)** â€” falta toda la cadena
  `2474â†’2426â†’2427â†’2428â†’2475â†’2410â†’2411â†’2412â†’2414` para llegar a la hoja PAF real.

**Tarde**
- ConstrucciÃ³n de `dump_esquemas_fabric.py` (lectura de `printSchema()` de las 13 tablas
  del notebook) y validaciÃ³n contra el esquema real de Fabric (`esquemas.md`). Se
  confirman y corrigen: nombre real de columna `Info_Cuenta_Numero_de_Cuenta_2` (con
  guion bajo, distinto a lo simulado antes), tipos reales de `CODIGODELJEFEINMEDIATO` y
  `CODIGOAGENCIAT24` en `maestro_consolidado` (distintos a la ficha XLS original de
  KNIME), cast explÃ­cito necesario en el nodo 2061 (`Certificado` int vs `CERTIFICADO`
  string, confirmado real), mismatch de tipos entre `cobranzas` y `cobranzasii` en el
  nodo 2555 (`NUMEROIDENTIFICACION` string vs bigint, `NUMEROCUENTA` double vs bigint).

### Viernes

**MaÃ±ana**
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- ConstrucciÃ³n de `datos_prueba_fabric.py`: filas sintÃ©ticas con schema leÃ­do en vivo de
  cada tabla (`spark.table(...).schema`) para no depender de tipos adivinados. Incluye un
  caso diseÃ±ado a propÃ³sito con identidad que empieza en cero, para demostrar en Fabric
  â€”con datos reales insertados, no solo con la muestra de `datos/`â€” el problema de
  ingesta numerica previa al nodo 2071.

**Tarde**
- Corrida del script de datos de prueba contra Fabric real; ajustes por errores de tipo
  encontrados en el camino (`CANNOT_DETERMINE_TYPE`, `DELTA_FAILED_TO_MERGE_FIELDS`,
  mismatch float/long) hasta dejarlo corriendo limpio contra las 5 tablas.
- Cierre de semana: actualizaciÃ³n final de `laboratorio_seguros.md`,
  `preguntasfuncionales.md` (13 preguntas) y `pendientestecnicos.md` con el estado
  consolidado de los tres flujos.

## Semana 3 â€” Cierre de la cadena PAF/SEGUROS_INXU y mapeo de fuentes de datos

### Lunes

**MaÃ±ana**
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Carga de la fuente **HistÃ³rico PAF** (nodo 2425, `Historico PAF.csv`) como tabla de
  Fabric â€” todavÃ­a no tiene csv de referencia en `datos/` ni tabla confirmada; primer
  paso antes de poder construir el nodo 2426. Confirmar nombre real de tabla con
  `spark.catalog.listTables()`, igual que se hizo para el resto de fuentes al inicio del
  flujo 2.
- Desarrollo del nodo **2426** (Joiner â€” `left.NÃºmero de Cuenta = right.Info_Cuenta:
  NÃºmero de Cuenta(2)`, agrega columna `Fecha Pagado`). Confirmar que el nombre de columna
  del lado derecho coincide con el real de HistÃ³rico PAF antes de dar el join por bueno
  (mismo tipo de sorpresa que ya pasÃ³ con `Info_Cuenta_Numero_de_Cuenta_2` en flujo 3).

**Tarde**
- Desarrollo del nodo **2427** (Rule-based Row Filter â€” `MISSING $Fecha Pagado$ => TRUE`,
  conserva los que no cruzaron contra el histÃ³rico).
- Prueba puntual en el laboratorio con una fila sintÃ©tica (mismo patrÃ³n que
  `datos_prueba_fabric.py`) para confirmar que el cruce 2426â†’2427 se comporta como se
  espera antes de conectarlo a datos reales.
- Registrar en `pendientestecnicos.md` cualquier tipo de dato que no coincida con lo
  documentado en `instrucciones.md`, siguiendo el mismo patrÃ³n usado para los nodos 2061
  y 2405.

### Martes

**MaÃ±ana**
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Nodo **2428** (Column Filter, EnforceExclusion â€” excluye Ãºnicamente `Fecha Pagado`;
  confirmar que las columnas incluidas coinciden con las que trae `df_2470`/`df_2477`
  unidas en el nodo 2474, para no arrastrar columnas fantasma hacia la hoja final).
- Nodo **2475** (GroupBy por `Numero de Gestion`, agregaciÃ³n `first`/`Keep original
  name(s)` sobre el resto de columnas segÃºn la ficha) â€” revisar si aplica el mismo patrÃ³n
  de `first(ignorenulls=True)` que ya se usÃ³ en el nodo 2522 del flujo 1079.

**Tarde**
- Nodo **2410** (Rule-based Row Filter â€” `MISSING $CODIGOAGENCIAT24$ => TRUE`).
- Nodo **2411** (Rule Engine â€” Genero a partir de GENDER). La ficha del nodo solo lista
  las reglas `GENDER=1â†’Masculino` y `GENDER=2â†’Femenino`, sin la clÃ¡usula `TRUE` de
  respaldo que sÃ­ tiene su equivalente en el flujo 2 (nodo 2398) â€” confirmar con
  instrucciones.md si falta en la documentaciÃ³n o si de verdad no hay default acÃ¡, para
  no dejar el campo en null por accidente en vez de "No Aplica".

### MiÃ©rcoles

**MaÃ±ana**
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Nodo **2412** (Column Filter, EnforceExclusion) â€” confirmar la lista final de columnas
  contra la que necesita la hoja PAF.
- Nodo **2414** (salida hoja PAF) â€” cierre de la cadena completa desde el nodo 2474 hasta
  la salida final, coordinado con la rama del compaÃ±ero (nodo 2477). Mismo tema
  pendiente que `df_1080`/`df_2470`: definir destino real en Fabric (tabla Delta, archivo
  en Files, o export a Excel) antes de implementar la escritura.
- Corrida de extremo a extremo del flujo 3 completo (2404 â†’ 2470 â†’ 2474 â†’ 2426 â†’ 2427 â†’
  2428 â†’ 2475 â†’ 2410 â†’ 2411 â†’ 2412 â†’ 2414) con las filas de prueba de
  `datos_prueba_fabric.py`, para confirmar que no queda ningÃºn nodo intermedio rompiendo
  la cadena.

**Tarde**
- ConstrucciÃ³n del nodo de salida faltante del flujo 1079 (equivalente a 1080/2414, hoja
  SEGUROS_INXU) a partir de `df_1161` â€” mismo patrÃ³n: definir destino real antes de
  escribir.
- Ajuste del filtro de Camino A / regla 2368 segÃºn la definiciÃ³n que confirme el equipo
  funcional (pregunta funcional 11): si la lectura es "regla 2368 intencional", documentar
  y cerrar la pregunta sin tocar cÃ³digo; si es "regla mal ubicada", mover la regla 2368 a
  despuÃ©s del split de Camino A/B y revalidar en el laboratorio que Camino A vuelve a
  recibir filas.
- Revalidar en cascada el impacto del ajuste anterior sobre Camino B, la consolidaciÃ³n
  (nodos 2042-2047) y el Metanode 1078, por si el cambio altera el volumen que llega a
  `df_1161`.

### Jueves

**MaÃ±ana**
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Inicio del inventario de insumos para las 16 fuentes de seguros del workflow: por cada
  fuente documentada en `instrucciones.md` (Cobranzas, CobranzaII, Aperturas1, Frecuencia
  Pago Prima, Maestro Empleados, Inxu, ID, ID T24, ColocaciÃ³n Auto, Rezago Seguro Auto,
  ColocaciÃ³n PAF, Cobranza PAF, Tipo PAF, Base OriginaciÃ³n, ColocaciÃ³n Tableau, HistÃ³rico
  Seguros/PAF) confirmar si ya existe como tabla en Fabric (`spark.catalog.listTables()`)
  y si el csv de referencia en `datos/` estÃ¡ vigente.
- Cruzar el inventario contra `esquema_tablas.md` y `esquemas.md`: marcar quÃ© fuentes ya
  tienen esquema real confirmado (las que se validaron con `dump_esquemas_fabric.py`) y
  cuÃ¡les siguen dependiendo de la ficha vieja de KNIME o de una simulaciÃ³n de
  `codigodecarga.py` sin confirmar.

**Tarde**
- ContinuaciÃ³n del inventario: identificar puntualmente las fuentes que **no** tienen
  csv de referencia en `datos/` ni tabla confirmada todavÃ­a â€” al menos Base OriginaciÃ³n
  (`PAF Originacion.csv`), ColocaciÃ³n Tableau (`Base Colocacion TC Tableau.csv`), Tipo PAF
  (`Tipo PAF.csv`) e HistÃ³rico PAF (`Historico PAF.csv`), que son justamente las que
  alimentan la rama del compaÃ±ero y el nodo 2426.
- Armar la lista de preguntas puntuales para la sesiÃ³n con Leidy: de dÃ³nde sale cada
  fuente sin origen confirmado, si el archivo se sube manual o llega por proceso
  automÃ¡tico, y con quÃ© frecuencia se actualiza cada una.

### Viernes

**MaÃ±ana**
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- **SesiÃ³n con Leidy** para identificar el origen especÃ­fico de cada una de las 16
  fuentes: cuÃ¡les vienen de Salesforce (candidatas: ColocaciÃ³n PAF, Base OriginaciÃ³n,
  ColocaciÃ³n Tableau, por el tipo de campos tipo "GestiÃ³n"/"Propietario del caso"),
  cuÃ¡les de Inxu, cuÃ¡les del core bancario T24 (ID, ID T24), cuÃ¡les son archivos
  manuales/exportes puntuales (Maestro Empleados, Tipo PAF), y con quÃ© periodicidad se
  genera cada una.
- Para cada fuente, confirmar tambiÃ©n el campo que se usa como llave de cruce aguas abajo
  (identidad, nÃºmero de cuenta, nÃºmero de certificado) y si ese campo llega ya normalizado
  desde el sistema origen o si la normalizaciÃ³n la hace el propio flujo.

**Tarde**
- Documentar el mapeo fuente â†’ sistema de origen que salga de la sesiÃ³n con Leidy en un
  archivo nuevo (`fuentes_origen.md`): sistema origen, frecuencia de actualizaciÃ³n, llave
  de cruce, y si el archivo pasa por `codigodecarga.py` o llega directo a Fabric.
- Actualizar `preguntasfuncionales.md` y `pendientestecnicos.md` con lo que haya quedado
  pendiente de la sesiÃ³n (por ejemplo, si Salesforce resulta ser el origen de ColocaciÃ³n
  PAF, revisar si eso cambia algo de la pregunta funcional 3 sobre formato de identidad).
- Cierre de sprint: repaso general de los tres flujos + la cadena PAF/SEGUROS_INXU contra
  el estado real en Fabric, y actualización de `laboratorio_seguros.md` con cualquier
  hallazgo nuevo de la semana.

## Semana 4 — Migración de fuentes al lakehouse real, corrección de bugs y documentación

### Lunes

**Mañana**
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Inventario completo de las 16 fuentes contra la hoja MAPEO-SEGURO de
  `Insumos_Seguros.xlsx`: 13 tablas con mapeo definido (origen lakehouse → nombre de campo
  en el notebook). Construcción de `Mapeo_Seguros_por_Tabla.xlsx` (una hoja por tabla, con
  columna de validación Confirmado/Parcial/Inconsistencia) contrastando cada bloque contra
  `Instrucciones.md`, el propio `nb_seguros.ipynb` y los csv de `datos/`.

**Tarde**
- Resolución de ambigüedades de fuente en sesión con Juan: se confirma que **ID** e
  **ID_T24** comparten intencionalmente la misma tabla física
  (`RE_T24_THU_F.PROD_AGENCIAS_CLIENTES_T24`, no es error de copiado), y que **INXU** tiene
  su origen en `maestro_consolidado` aunque hoy sigue leyendo de `ARCHIVOS_KNIME.inxu` sin
  problema (ya trae las 5 columnas completas). Actualización del Excel de mapeo con ambos
  hallazgos.

### Martes

**Mañana**
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Repunte de las primeras fuentes de `ARCHIVOS_KNIME` (staging) al lakehouse real:
  **Aperturas 1** → `RE_NAP_THU_F.APERTURAS_BANCA_SEGUROS`, **Frecuencia Pago Prima** →
  `RE_NAP_THU_F.CARTERA_BANCA_SEGUROS`, **ID**/**ID_T24** →
  `RE_T24_THU_F.PROD_AGENCIAS_CLIENTES_T24`. Cada nombre de columna destino se verificó
  contra los metadatos de esquema reales que ya tenía capturados el propio notebook (Data
  Wrangler), no solo contra el Excel de Insumos_Seguros, tras confirmar que Fabric sanitiza
  acentos/espacios/paréntesis/barras al ingerir (ej. "Suma Aseg." → `Suma_Aseg`,
  "Prima/Cuota" → `Prima_Cuota`).

**Tarde**
- Repunte de **Colocación PAF**, **Cobranza PAF**, **Base Originación**, **Colocación
  Tarjetas Créditos** y **Tipo PAF** → `RE_VPLUS_THU_T.REG_GESTIONES_PAF` /
  `RE_NAP_THU_F.REG_GESTIONES_COMPLETAS`. 9 de 13 tablas del mapeo migradas usando
  `withColumnRenamed` (nunca `select`) para no arriesgar alguna columna usada más adelante
  en el notebook que no estuviera documentada en Insumos_Seguros.

### Miércoles

**Mañana**
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Investigación de **Histórico PAF**: se confirma con Juan que no es una tabla externa —
  el propio flujo de Seguros la retroalimenta con un rezago de 2 meses. Se diseña e
  implementa la lógica de upsert (`MERGE` por `Numero_de_Gestion`) para actualizar
  `ARCHIVOS_KNIME.historico_paf` en cada corrida sin generar filas duplicadas en
  reejecuciones, coordinado con la carga manual del histórico completo que hará Juan.

**Tarde**
- Error real en la primera corrida contra Fabric: `NameError: name 'df_2388' is not
  defined`. Diagnóstico contra `Seguros.knwf` (`settings.xml` real de los nodos #2387 y
  #2388): bug de copy-paste de nombre de variable (la lógica del nodo 2388 quedó guardada
  bajo `df_2387`, duplicando el nombre). Corregido, y validados cruzadamente los 15
  filtros `Rule-based Row Filter` restantes del notebook contra su flag include/exclude
  real — sin más bugs de lógica invertida. Se confirma además que los nodos #2430/#2431 (el
  cruce contra histórico de seguros) fueron eliminados intencionalmente según
  `Instrucciones.md`, no una omisión del notebook.

### Jueves

**Mañana**
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Comentado de los 103 `display()` del notebook para reducir el consumo de recursos en
  cada corrida (verificado uno por uno que ninguno cambia lógica, solo la vista previa).
- Documentación inicial de portada de `nb_seguros.ipynb` (título, descripción, tabla de
  flujos 1079/1080/PAF con su tabla destino, control de cambios), siguiendo el mismo
  estándar que ya tiene `nb_agencias.ipynb` en Carga de Logros.

**Tarde**
- Cierre de las 3 columnas faltantes de **Cobranzas**/**CobranzasII**
  (`NOMBRE_CLIENTE_COMPLETO`, `NOMBREEMPLEADO`, `VALIDACION_PRIMA`) tras recibir de Juan la
  regla de negocio real de `VALIDACION_PRIMA` (Fecha Primer Pago no nula y Detalle
  Documento = "CON DOCUMENTO" → "PRIMA PAGADA", si no "PENDIENTE"). Verificado contra
  `CARTERA_BANCA_SEGUROS.csv` actualizado y repunte final de `df_cobranzas`/
  `df_cobranzasii` — 11 de 13 tablas del mapeo original ya migradas al lakehouse real.

### Viernes

**Mañana**
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Continuación del mapeo de fuentes en SharePoint (`Mapeos-SHAREPOINT/sp_conexion.py`):
  creación de los campos correspondientes en la lista de **Maestro Consolidado**, para
  dejar la equivalencia de fuentes documentada también ahí, en paralelo al Excel de mapeo
  del lakehouse.

**Tarde**
- Entrega de la lista final de las 16 fuentes con su tabla Fabric correspondiente, en
  formato listo para pegar en Excel. Actualización de `preguntasfuncionales.md` y
  `pendientestecnicos.md` con lo que queda pendiente: nombre real de tabla destino de
  "Salida de Seguro" (`HISTORICO_SEGUROS` documentado vs. las 3 tablas reales de salida
  `salida_seguros_auto`/`paf`/`inxu`), y validación en Fabric de las 11 tablas ya
  repuntadas (no se pudo correr Spark real en este equipo).

**Cierre de semana — el mapeo de fuentes NO queda cerrado, siguen pendientes:**
- **Cobranza PAF** (`RE_STA_THU_F.REG_COBRANZA_PAF`): el código ya apunta ahí, pero falta
  correrlo contra Fabric real para confirmar que la tabla existe con ese nombre y que las 5
  columnas (`NUMCUENTA`, `MONTO_LPS`, `IDENTIDAD`, `ESTADO`, `CARTERA`) llegan como se
  espera.
- **Colocación Auto** (`ARCHIVOS_KNIME.colocacion_auto`): sigue sin tabla destino definida
  en Insumos_Seguros — no forma parte del mapeo MAPEO-SEGURO, hay que confirmar con Leidy si
  de verdad no aplica o si falta documentarla.
- **Histórico Seguros / Histórico PAF**: sigue sin resolver cuál es el nombre real de tabla
  destino de "Salida de Seguro" (`HISTORICO_SEGUROS` documentado en Insumos_Seguros vs. las
  3 tablas reales que el notebook escribe hoy — `salida_seguros_auto`/`paf`/`inxu`) y si
  histórico de seguros (certificados) sigue el mismo patrón de retroalimentación de 2 meses
  que ya se confirmó para histórico PAF.

Estas tres quedan como arranque de la Semana 5.



