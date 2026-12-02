# GPS - Registro de trabajo (3 semanas)

Detalle técnico día a día del trabajo realizado sobre el flujo CARGA_LOGROS_BI, rama AGENCIAS
(convierte la base de productividad de agencias en el archivo de logros por producto que consume
Salesforce, objeto `Product2 achievement`). Cada nodo referenciado corresponde a un nodo real de
KNIME extraído de `CARGA_LOGROS_BI (1).knwf` y desarrollado/validado en `nb_agencias.ipynb`.

Todos los días arrancan con las reuniones fijas del equipo:

- "Daily" del equipo.
- "Checkpoint" de avance técnico.
- "Transferencia KN Reportes Productividad".

## Semana 1 — Lineage, ingesta, notebook por fases y auditoría nodo por nodo

### Lunes 17/08

"Mañana"
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Arranque del flujo CARGA_LOGROS_BI. Se abre `CARGA_LOGROS_BI (1).knwf` como zip: adentro está
  el proyecto completo (`workflow.knime` + una carpeta con `settings.xml` por nodo), igual que en
  Refinanciamiento. El SVG queda como confirmación visual del lienzo.
- Reconstrucción del grafo desde el DAG de conexiones. El workflow tiene dos ramas paralelas
  que no comparten un solo nodo: AGENCIAS (153 nodos, cierra en el filtro "455") y BANCA MAS
  (157 nodos, cierra en "456"). Las dos se unen recién en el Concatenate "457", que alimenta el
  Excel Writer "230". Se acuerda migrar primero AGENCIAS.
- Identificación de las 9 fuentes de AGENCIAS: File Reader "1" (base de productividad), "61"
  (carga de logros), "385" (PAF originación), "226" (usuarios Salesforce); CSV Reader "28"
  (productos Salesforce), "139" (entregas TC); Excel Reader "107" (familia de productos), "426"
  (maestro consolidado), "427" (hoja PESO PUESTO del mismo maestro).

"Tarde"
- Extracción de la configuración interna de cada nodo desde los `settings.xml` (reglas, llaves de
  join, expresiones, listas de columnas, flags `include`). Redacción de `Instrucciones_AGENCIAS.md`
  nodo por nodo en orden de flujo y de `Instrucciones_BANCA_MAS.md` para la rama gemela.
- "Hallazgo de método": cada `settings.xml` guarda además un `port_object_summary` con el
  "Rows: N, Cols: M" de la última corrida real del KNIME. Eso da un juego completo de conteos de
  referencia por nodo — se adopta como criterio de validación para todo el proyecto: no confiar
  en la configuración XML sola, contrastarla siempre contra los conteos.
- Primera aplicación del método: el flag `append_column` de los `String Manipulation`. El XML
  sugiere que crea una columna nueva, pero los conteos del nodo "38" muestran 32 columnas de
  entrada y 32 de salida. Se concluye que reemplaza en sitio y que `replaced_column` es el  destino en los dos modos. Queda documentado.

### Martes 18/08

"Mañana"
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Mapeo de fuentes a Excel: por cada tabla, el archivo que la alimenta, el esquema de columnas
  con su tipo declarado (`ColumnClass/cell_class` del reader) y cuáles usa realmente el flujo.
  Resultado: 63 de 332 columnas participan en la rama AGENCIAS.
- Se agrega una columna "lakehouse" al mapeo: los nombres de origen traen tildes, espacios,
  puntos y caracteres que Delta no admite (`No._IDENTIDAD`, `Gestión: Número de Gestión`,
  `Item de Entrega: Nombre / Valor`). Se define el saneado y la deduplicación de nombres.

"Tarde"
- "Hallazgo": el clasificador de columnas usadas marcaba `Producto_Logo_Valor` como "agregada y
  descartada". Al revisar el nodo "235" resulta que es una llave de agrupación del GroupBy,
  no una agregación: define el grano del dedup de entregas TC. Se corrige la regla del
  clasificador (leer `grouByColumns/InclList`, no `included_names`) y `sc_entregas_tc` pasa de 14
  a 15 columnas.
- Redacción de `nb_ingesta_fuentes.ipynb`: helper `crear_tabla` que lee el CSV con su separador y
  encoding reales (tres archivos vienen en CP1252, `User_sf.csv` necesita `multiLine` por saltos
  de línea dentro de campos), valida la cabecera completa contra la esperada antes de proyectar
  y escribe la tabla Delta. Las 8 tablas quedan cargadas contra
  `Files/ARCHIVOS_CARGA_LOGROS/` del lakehouse `lh_canales_productividadAgencia_silver`.
- Los 11 importes se ingestan como texto a propósito: el flujo los limpia en el String Cleaner
  "86" (quita `-` y `,`, que en el origen marcan "sin valor") y recién los convierte en "87".

### Miércoles 19/08

"Mañana"
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Fase 1 del notebook (nodos "1", "106", "385" a "412", "61", "60", "65"): lectura de la base,
  join con PAF originación, cadena de etapa de gestión ("389", "410", "390", "391", "398"),
  limpieza y conversión de importes ("86"/"87"), normalización de MONEDA ("84"), filtro de fecha
  de apertura ("108"), campos de logro ("146" a "150") y renombrado de fechas ("412").
- Metanodo "106" FECHAS y su metanodo interno "32" Mes Anterior, extraídos de
  `CARGA_LOGROS_BI_meta_nodo_fecha (1).knwf`. Se documentan sus 21 nodos internos en
  `Metanodo_FECHAS.md` y se implementan con la numeración de nodo al inicio de cada línea
  (`v_23` a `v_74` para Mes Anterior, `df_99`/`df_100`/`df_101` para los Constant Value Column).

"Tarde"
- "Hallazgos funcionales del metanodo de fechas", los tres anotados en `preguntasfuncionales.md`:
  el nodo "27" concatena el texto `"31"` para forzar el día — no calcula el último día del mes,
  así que en abril, junio, septiembre, noviembre y febrero produce una fecha inexistente y el
  parseo siguiente tiene `cancel_on_fail = true`; el desplazamiento de −9 días solo se aplica a
  `FECHA_FIN`; y el nodo "34" de la rama de `FECHA_INICIO` es un Date&Time Shift configurado en
  0 meses — alguien lo puso ahí con una intención y quedó neutralizado.
- Fase 2 (nodos "426" a "95"): filtro de vacaciones, join con `peso_puesto` y resolución del jefe
  de agencia. "Hallazgo": el `LIKE` de KNIME distingue mayúsculas y hoy no descarta a nadie —
  las 53 filas que mencionan vacaciones dicen "Ausencia de vacaciones", que es lo contrario.
- Fase 3 (metanodo "236" y nodos "19" a "112"): filtros de rama, normalización `upper`+`trim` de
  los dos lados del join y cruce con el catálogo de familia de productos.

### Jueves 20/08

"Mañana"
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Fusión con `nb_carga_logros_hn_jjs.ipynb`, el notebook del compañero que ya tenía resueltas las
  8 sub-ramas por funciones. Se numeran las fases y se arma el puente: fases 1 a 3 propias,
  fase 4 (tronco común "28"/"39"/"38") y fases 6 y 7 (las 8 ramas y el Concatenate "222") suyas, y
  una fase 5 nueva con las cabeceras de las sub-ramas que conecta las dos partes.
- "Hallazgo al revisar su código": cuatro nodos ("38", "400", "239", "240") estaban implementados
  como columna nueva porque el XML dice `append_column=true`. Los conteos de puertos lo
  desmienten (32→32, 91→91, 95→95, 95→95): reemplazan en sitio. Se corrigen los cuatro.
- "Hallazgo al fusionar": seis columnas quedaban desalineadas — su código usaba los nombres
  originales de KNIME (`CODIGO DEL JEFE INMEDIATO`, `Caso: Número de Gestión`, `Etapa de Gestión`,
  `Gestión: Número de Gestión`, `Numero cuenta`, `Validacion Minimo Requerido`) y las fases
  propias entregan los nombres saneados del lakehouse. Habría roto las 8 ramas a través del
  helper de rollup. Corregido.

"Tarde"
- Fase 8 (nodos "227", "377", "452", "416", "417", "418", "455") y cierre del cuerpo del notebook.
- Validación del flujo completo de punta a punta: sin uso antes de definición, las 8 funciones
  encuentran sus tablas, 10 `df_base_*` definidos = 10 consumidos, los 8 puertos del Concatenate
  coinciden con el KNIME y el esquema de salida coincide con el nodo "220" en contenido y orden.
- Primeras corridas en Fabric y ronda de errores: `Logo`/`Nombre_de_Gestion` no resueltas (se
  confirma contra los nodos "167"/"176" que el KNIME también las descarta),
  `_LEGACY_ERROR_TEMP_DELTA_0007` en la ingesta (resuelto con `overwriteSchema`, no con
  `mergeSchema` como sugiere el mensaje, que dejaría las columnas viejas), y
  `AMBIGUOUS_REFERENCE Family` en los 8 joins. Este último obliga a activar
  `spark.sql.caseSensitive = true`: en el workflow `PRODUCTO` y `Producto` son columnas
  distintas.
- "Hallazgo": varios Column Filter listan columnas que ya no existen en ese punto del flujo —
  el "144" lista 23 y salen 20, el "216" lista 25 y salen 17. KNIME las ignora en silencio; Spark
  falla. Se agrega el helper `select_existentes`.
- Caso límite del mismo hallazgo: el Column Filter "160" de la rama H no lista ninguna de las
  tres columnas de fecha `__C`. La rama sale con 13 columnas y no con 16, y es el Concatenate
  "222" el que rellena con NULL — no el filtro. Se implementa así, fiel al workflow.

### Viernes 21/08

"Mañana"
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Reorganización del notebook siguiendo la estructura de `nb_screening_batch_thetaray`: cabecera
  con descripción, propósito, tabla de fases, tabla de metanodos, tablas de entrada y salida y
  control de cambios; celda de parámetros aislada; librerías; funciones con docstring; y las 8
  fases como secciones colapsables. De 92 a 117 celdas.
- Se verifica que la reorganización no tocó la lógica tokenizando las celdas y comparando
  sentencia por sentencia: 305 contra 305, y todas las diferencias caen dentro de cadenas de
  `print`.

"Tarde"
- Auditoría nodo por nodo del notebook contra el `.knwf`: 179 nodos (154 del lienzo y 25
  internos de los tres metanodos), verificando reglas, llaves de join, listas de columnas y flags.
- Resultado: 5 errores reales, corregidos.
  - El "227" convertía todas las columnas numéricas a texto; el KNIME incluye una sola,
    `BRANCH_UNIT_BUSINESS_MEMBER__C`. Los montos y cantidades salían como string hacia Salesforce.
  - Los nodos "458" y "459" faltaban. El maestro pasa por dos conversiones antes del filtro de
    vacaciones, y el "458" es el que deja `CODIGOEMPLEADO` como texto. Explica el
    `DELTA_FAILED_TO_MERGE_FIELDS` sobre `CODIGO_JEFE_AGN` que venía saliendo.
  - El Cell Splitter "200" tiene `removeWhitespaces = true` y el split no recortaba los pedazos:
    la llave del join "191" quedaba con espacios.
  - Dos `dropDuplicates` (en "387" y "416") que no existen en el KNIME. Quitados por fidelidad.
- Se confirma como correcto el resto: los 17 Joiners uno por uno (llaves y tipo LEFT/INNER),
  los tres metanodos completos, las 11 columnas y opciones del String Cleaner "86", y las 15
  columnas del grano del GroupBy "235".
- Quedan documentados en `pendientestecnicos.md` tres puntos que no se tocan: el desempate del
  jefe de agencia (el Sorter "429" ordena por PESO y agencia, sin tercer criterio; KNIME se queda
  con el orden del archivo, que Spark no reproduce), `Valor Prima` (el "87" la convierte pero
  ningún nodo la usa) y los dos únicos nodos sin equivalente — el "201", que descarta columnas que
  el notebook nunca crea, y el "231", un GroupBy terminal de diagnóstico sin salida.
- Cierre: el flujo de AGENCIAS corre completo en Fabric. Cobertura final 154 de 179 nodos con
  código propio, 23 plegados dentro de otras celdas (lectores, renombrados y reglas combinadas)
  y 2 justificados.
- "Pendiente funcional bloqueante" levantado en `preguntasfuncionales.md`: el filtro "235" del
  metanodo "236" descarta por PRODUCTO, no por Family. `PRODUCTO = "Cliente Nuevo"` no cae
  ahí pero termina con `Family = "Cliente Nuevo Bca +"`, que ninguna sub-rama recoge — 941 filas
  se pierden en silencio.

## Semana 2 — Banca Más, unión de las dos ramas y validación contra el resultado esperado

### Lunes 24/08

"Mañana"
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Arranque de la rama BANCA MAS. Se compara contra AGENCIAS y aparece el mejor escenario
  posible: las dos ramas son casi la misma. De los 157 nodos de Banca Más, 145 tienen
  exactamente la misma configuración que su equivalente en Agencias.
- Mejor todavía, las dos ramas leen los mismos nueve archivos. Se confirma comparando las rutas
  una por una, así que el notebook de ingesta no se toca: las mismas tablas alimentan las dos.
- El metanodo que calcula las fechas también resulta idéntico. Se compara su configuración
  completa y no hay una sola diferencia, así que esa parte se reutiliza tal cual.

"Tarde"
- Se aíslan las diferencias reales, que son cinco. La más importante es un filtro que en
  Agencias descarta los dos puestos de Banca Más y en Banca Más se queda solo con ellos. Es
  literalmente lo que separa las dos ramas del proceso.
- Las otras cuatro: un filtro de la rama de pasivos que en Banca Más es menos exigente, dos
  reglas nuevas que dependen de una columna que Agencias no usa, y dos nodos que devuelven esas
  columnas a numérico antes de unir.
- Renumeración del notebook copiado. Cada paso del código lleva el número del nodo de KNIME que
  reproduce, así que hubo que traducir los 153 números de Agencias a los de Banca Más. Se hizo
  automático, siguiendo el grafo del workflow, y se verificó comparando las dos versiones
  sentencia por sentencia: solo cambiaron los nombres, ninguna operación.

### Martes 25/08

"Mañana"
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Marian avisa que modificó el flujo en KNIME y pasa el archivo actualizado. Al compararlo
  contra la versión anterior aparecen cinco cambios, no uno.
- El principal: movió un nodo de clasificación de financiamientos para que quede antes del
  cruce con el catálogo de productos, y le agregó seis reglas nuevas. Con eso el proceso ya
  reconoce Cuota Fácil, que era lo que no le estaba tomando.
- También cambió la llave con la que ese cruce se hace, agregó dos nodos al final del flujo y
  una columna del archivo de origen pasó de número a texto. Los cinco cambios se aplican a los
  dos notebooks.

"Tarde"
- Se arma el notebook que une las dos ramas. Es corto —lee las dos salidas y las apila en el
  orden del workflow— pero es el que cierra el proceso. Se le agrega la escritura a CSV para
  quien necesite el archivo, y una validación que contrasta los totales contra la corrida de
  referencia.
- Se documenta el procedimiento almacenado que corre después del flujo, porque es la pieza que
  sigue. Toma la salida de este proceso, la compara contra la carga del día anterior y genera
  solo las diferencias que hay que enviar a Salesforce.
- Del análisis del procedimiento salen tres cosas para revisar con quien lo escribió: un filtro  que en la práctica no filtra nada, un cruce que se hace distinto en un bloque que en los  otros, y tres puntos donde se pierden registros sin dejar rastro.

### Miércoles 26/08

"Mañana"
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Marian pasa el archivo con el resultado que el proceso debería dar y se arranca la validación.
  La primera comparación da 5.199 registros contra 13.479 esperados. Se investiga y aparecen
  tres causas distintas, ninguna relacionada con la otra.
- La primera: el catálogo de familias de producto estaba vacío en el lakehouse. Sin él, siete de
  las nueve familias no se pueden clasificar y desaparecen. Al cargarlo se recuperan.
- La segunda estaba en el filtro de la rama de cuentas de ahorro. La regla original compara un
  importe contra un texto vacío, algo que KNIME resuelve pero Spark no, y descartaba casi todo.
  Se consulta con funcional, que confirma que la intención es "que el importe no venga vacío", y
  se corrige. Vuelven 5.315 registros.
- La tercera afectaba a cinco registros que salían de más. Resultó ser un dato sucio en el
  origen: un campo que dice RRVAL pero trae dos caracteres invisibles pegados, así que la
  comparación fallaba. KNIME los recorta al leer y nuestra ingesta no.

"Tarde"
- Con las tres correcciones el proceso cierra exacto: 13.479 registros contra 13.479, las nueve
  familias una por una, y las cuatro sumatorias de importes coinciden al centavo, también
  desglosadas por familia.
- Se arma el informe de validación en Excel con catorce hojas: cantidades por familia,
  sumatorias, cotejo columna por columna, observaciones y las preguntas que quedan abiertas.
- Queda una sola columna con diferencia, la del código del jefe. Se investiga a fondo
  contrastando contra los archivos de origen y se confirma que el error era de la migración:
  una regla del flujo se había traducido mal y estaba borrando dígitos de los códigos. Marian
  confirma el comportamiento correcto con una prueba puntual y se corrige.
- De paso queda documentado de dónde sale el problema que esa regla intenta resolver: el código
  del jefe viene escrito como decimal en el archivo de la base, en el 99,97% de las filas,
  mientras que en el maestro está limpio.

### Jueves 27/08

"Mañana"
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Corrida completa de las dos ramas con las correcciones aplicadas y nueva comparación contra el
  archivo de referencia, para confirmar que la columna del código de jefe ya cierra.
- Validación de Banca Más con sus propios números de referencia. Hasta ahora se validó el total
  de las dos ramas juntas; falta contrastar esa rama por separado, que aporta 824 de los 13.479
  registros.

"Tarde"
- Armado del pipeline en Fabric que encadena los cuatro notebooks: primero la ingesta, después
  las dos ramas en paralelo, y al final la unión.
- Revisión de los pendientes técnicos acumulados y cierre de los que ya se resolvieron durante
  la validación.

### Viernes 28/08

"Mañana"
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Sesión funcional para resolver las preguntas que quedaron abiertas: el día 31 que el proceso
  arma como texto en vez de calcularlo, el desplazamiento de días que solo se aplica a una de
  las dos fechas, y los 941 registros que el flujo pierde sin avisar por una familia de producto
  que ninguna rama recoge.
- También hay que definir el destino final del archivo, que hoy en KNIME es un Excel en un
  escritorio.

"Tarde"
- Entrega de la documentación: los cuatro notebooks, el informe de validación, el plan de la
  rama Banca Más y el análisis del procedimiento almacenado.
- Cierre de sprint y repaso de lo que queda para arrancar la reconstrucción del procedimiento,  que es la siguiente etapa.

## Semana 3 — Reconstrucción del procedimiento de validaciones

### Lunes 31/08

"Mañana"
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Arranque de la etapa siguiente: el procedimiento almacenado que corre después del flujo. Es el
  que compara la carga del día contra la del día anterior y arma solo las diferencias que hay que
  mandar a Salesforce: lo nuevo, los ajustes, las penalizaciones y las cancelaciones.
- Se revisa el inventario de lo que hace falta para reconstruirlo. Tres cosas: la tabla con el
  histórico de cargas, que es contra la que se compara y hoy no existe en Fabric; el catálogo de
  agencias de Salesforce; y una columna del catálogo de productos que la ingesta no estaba
  trayendo.
- La tabla del histórico es la que bloquea. Se plantea la pregunta al equipo: si se migra el
  histórico que ya existe o si en Fabric se arranca de cero, porque de eso depende que la primera
  corrida mande todo como nuevo o solo las diferencias.

"Tarde"
- Se agrega la columna que faltaba al notebook de ingesta y se prepara la carga del catálogo de
  agencias.
- Se traduce la llave de negocio, que es lo primero que hay que resolver porque el procedimiento
  la usa seis veces: la combinación de perfil, producto, fechas, cuenta y número de gestión, con
  la normalización que hace que un vacío y un nulo se traten igual.

### Martes 01/09

"Mañana"
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Primera parte del procedimiento: separar la carga en dos, las penalizaciones por un lado y los
  logros por el otro, agrupar cada mitad y restar las penalizaciones de los logros que les
  corresponden. Las penalizaciones que no tienen un logro al cual aplicarse se agregan aparte.
- En esa parte se valida además que la agencia y el jefe existan en Salesforce. Se replica tal
  cual, pero se agrega un conteo de cuántos registros no encuentran su agencia o su jefe, porque
  hoy el procedimiento los deja en blanco sin avisar.

"Tarde"
- Se traducen las guardas de seguridad, que son las que evitan un desastre: si la carga nueva
  tiene menos del 80% del volumen de la anterior, o está vacía, o coincide en menos del 20% con
  el histórico, el proceso no genera cancelaciones. Sin eso, una carga incompleta mandaría a
  cancelar medio Salesforce.
- Se deja anotada una diferencia entre motores que hay que resolver: el procedimiento compara
  textos ignorando mayúsculas y acentos, algo que SQL Server hace solo y Spark no. Si no se
  replica bien, las penalizaciones se van por la rama equivocada.

### Miércoles 02/09

"Mañana"
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- El corazón del procedimiento: comparar la carga nueva contra el histórico y quedarse solo con
  lo que cambió. Para cada registro hay que dejar el valor nuevo y el anterior lado a lado, y de
  ahí decidir si es un alta o un ajuste.
- Si es un ajuste, lo que se manda no es el total sino la diferencia. Si es nuevo, el total. Esa
  distinción es la razón de ser de todo el procedimiento y es la parte que hay que probar con más
  cuidado.

"Tarde"
- Las penalizaciones se mandan en negativo, y lo mismo las cancelaciones: lo que estaba en el
  histórico y ya no aparece en la carga nueva.
- Las cancelaciones además tienen una ventana de fechas que cambia según el día del mes: antes
  del día 6 el proceso sigue cerrando el mes anterior, del 6 en adelante trabaja el mes en curso.

### Jueves 03/09

"Mañana"
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Última parte: el histórico versionado. Cada corrida cierra los registros vigentes poniéndoles
  fecha de fin y da de alta los nuevos, de manera que siempre se puede reconstruir qué se envió
  y cuándo.
- Pruebas de las tres situaciones que el proceso tiene que distinguir: un registro nuevo, un
  ajuste sobre uno existente y una cancelación.

"Tarde"
- Prueba de las guardas forzando los tres escenarios que las disparan, para confirmar que el
  proceso se frena en vez de generar cancelaciones masivas.
- Se documentan las diferencias contra el procedimiento original, que son las que hay que
  revisar con quien lo escribió: el filtro que en la práctica no filtra nada, el cruce que se
  hace distinto en un bloque que en los otros, y los cuatro bloques que están comentados y no
  se sabe si son descarte o quedaron pendientes.

### Viernes 04/09

"Mañana"
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Corrida completa de punta a punta: ingesta, las dos ramas, la unión y las validaciones,
  encadenadas en el pipeline. Se mide el tiempo total y se contrasta el resultado contra la
  corrida de referencia.
- Revisión de los conteos de control en cada paso, que son los que permiten detectar de un
  vistazo si una corrida futura viene mal.

"Tarde"
- Entrega y cierre de la etapa: el proceso completo corriendo en Fabric, el informe de
  validación actualizado y la documentación de lo que queda abierto.
- Repaso de los pendientes que dependen de decisiones del negocio y no del desarrollo, para
  llevarlos a la siguiente reunión funcional.
