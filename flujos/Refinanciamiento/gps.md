# GPS - Registro de trabajo (1 semana)

Detalle técnico día a día del trabajo sobre el flujo Refinanciamiento (cruce de los
desembolsos del mes contra el detalle de liquidaciones, para calcular cuánto de cada
desembolso se fue a pagar deuda existente con Ficohsa y cuánto quedó como fondos nuevos
para el cliente). Cada nodo referenciado corresponde a un nodo real extraído de
Refinanciamiento (1).knwf y desarrollado/validado en nb_refinanciamiento.ipynb.

Todos los días arrancan con las reuniones fijas del equipo:

- Daily del equipo.
- Checkpoint de avance técnico.
- Transferencia KN Reportes Productividad.

## Semana única — Lineage, notebook completo, laboratorio y auditoría de reglas

### Lunes

Mañana
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Llegada de los insumos: Refinanciamiento (1).knwf, Refinanciamiento.svg, el PDF de
  documentación profunda y mapeo-refinanciamiento-prestamos.xlsx.
- Apertura del .knwf como zip. A diferencia de Seguros —donde el orden se sacó del SVG a
  ojo— aquí se reconstruye el grafo desde workflow.knime: 69 nodos y 82 conexiones, más
  el settings.xml de cada nodo con su configuración real. El SVG queda como confirmación
  visual. El PDF resulta ser un volcado del
  mismo XML y además viene truncado: corta el bloque aggregationMethod del nodo 2049 y
  el flag include de los filtros, que son los dos datos decisivos. Se descarta como fuente y
  se trabaja contra el .knwf.

Tarde
- Llegan las tres fuentes a fuentes/: desembolsos_mes.csv (919 × 35),
  base_Liq_desembolsos.csv (55 929 × 7) y matriz_codigos.csv (17 × 2). Análisis de
  esquema leyendo los archivos completos, no una muestra.
- Identificación de las 3 fuentes (File Reader 27, 1583, 1568) y de la única
  salida (CSV Writer 1594, que escribía a una ruta local del equipo de lflores).
- Mapeo del DAG completo: rama de depuración de desembolsos, rama de liquidaciones con
  descripción, las seis ramas por tipo de pago y la cadena de seis enganches sobre la tabla
  principal.
- Hallazgo del patrón central: cuatro de los seis enganches vienen envueltos en un bloque
  de 8 nodos (Value Counter → RowID → Joiner → filtros count=1 → GroupBy con Sum →
  Concatenate → Column Filter) que reabsorbe las filas duplicadas sumando el monto. Son 32 de
  los 69 nodos: el mismo bloque repetido cuatro veces.

### Martes

Mañana
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Redacción de lineage_salida_1594_refinanciamiento.md: rama de depuración (25, 26,
  40), rama de liquidaciones (1593), acotamiento al mes (41, 42), las seis
  ramas por tipo de pago (43/46, 44/49, 45/50, 47/51, 48/1573,
  52/54), la cadena de enganches con su bloque de consolidación, el cierre
  (2049 → 95 → 1572/1567/1581 → 1599 → 100 → 2372 → 102 →
  1594), diagrama textual y observaciones críticas.

Tarde
- Redacción de Instrucciones.md nodo por nodo: reglas, llaves de join, fórmulas, tipos de
  columna leídos de ColumnClass/cell_class y el contenido completo de la matriz de códigos.
- Hallazgo sobre cómo se leen las reglas: cada Rule-based Row Filter guarda 5 entradas,
  pero las 4 primeras son los comentarios de plantilla que KNIME muestra por defecto (//) y
  nunca se borraron. La única real es la quinta. Y lo que decide el comportamiento no es la
  regla sino el flag include: los nodos 61 y 1570 tienen la misma regla
  ($count$=1) con comportamiento opuesto. Ocho de los diecisiete filtros están en ese
  caso.
- Documentación del tipado: Numero Prestamo e IDENTIDAD vienen como texto en el File
  Reader 27; Numero Prestamo tiene formato agencia-subaplicacion-prestamo y es la
  llave de todo el flujo, así que no puede llegar numérica desde la ingesta.

### Miércoles

Mañana
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Arranque de nb_refinanciamiento.ipynb en PySpark. El bloque de 8 nodos se resuelve con una
  sola función consolidar() llamada cuatro veces, y los seis enganches con enganchar(); de
  ahí que los 69 nodos quepan en 22 celdas de código.
- Nodos 25 (canales), 26 (excluye garantías bancarias, con el manejo de faltantes que
  el include=false implica), 40 (fecha), 1593 (descripción del tipo de pago),
  41/42 (acotamiento al mes) y las seis ramas por tipo de pago.

Tarde
- Cadena de los seis enganches, GroupBy 2049, cálculos (95, 1572, 1567,
  1581, 1599, 100, 2372) y Column Filter 102 con las 33 columnas finales.
- Validación en pandas contra los port_object_summary de la última corrida guardada:
  coinciden filas y columnas en los 16 puntos de control, hasta las 619 × 33 de la salida.
- Hallazgo: la matriz de códigos (nodo 1568) no influye en ningún número del reporte.
  DESCRIPCION solo vive en los nodos 1568, 1593 y 41, y muere en el 42 — no está entre las
  33 columnas de salida. Lo que decide qué se captura son los seis filtros con el código
  escrito a mano.
- Análisis de los códigos no capturados cruzando FECHA_VALIDA contra FECHA_APERTURA:
  quedan fuera L 18.8 millones, de los cuales el 96 % ocurre el mismo día de la apertura
  (códigos 66, 100, 136, 230, 160) y por lo tanto se comportan como parte del desembolso.
- Primera versión de preguntasfuncionales.md y pendientestecnicos.md.

### Jueves

Mañana
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Construcción de lab_refinanciamiento.py. A diferencia de Seguros, aquí sí levanta una
  sesión Spark local, así que el laboratorio no reimplementa nada: sustituye
  spark.read.table() por lectura de los csv —tipando cada columna con el esquema declarado
  en los File Reader— y ejecuta las celdas del .ipynb una por una.
- Tres bugs propios del port a Spark, encontrados y corregidos:
  1. El resultado no era reproducible. El nodo 2049 agrega con "primer valor", que en el
     proceso original es el orden físico de la tabla. Estaba resuelto con
     monotonically_increasing_id(), y el mismo código sobre los mismos datos dio tres
     totales distintos de Pagos Ficohsa (34.9M → 33.7M → 32.9M). Corregido con un orden
     canónico; dos corridas seguidas dan resultado idéntico al centavo.
  2. El plan crecía sin materializar. Seis joins encadenados y consolidar() leyendo su
     entrada tres veces: 219 etapas, 800+ broadcasts, driver muerto por OutOfMemoryError.
     Corregido con .cache() en los cinco cortes de etapa.
  3. El caché se acumulaba entre re-ejecuciones en la misma sesión. Corregido con
     spark.catalog.clearCache() al inicio.

Tarde
- Redacción de laboratorio_refinanciamiento.md: 113 comprobaciones, 0 fallas, 2 avisos. El
  invariante más útil es el de dinero — cuatro de las cinco consolidaciones cierran en 0.00
  exacto.
- Persistencia de la salida (nodo 1594): se reemplaza el overwrite provisional por el
  mismo patrón de upsert Delta que ya usan nb_seguros y nb_movimientos_banca_mas —saneo de
  nombres de columna, descarte de filas sin llave y MERGE sobre salida_refinanciamientos
  con llave Numero_Prestamo.
- Reescritura de las celdas markdown y comentarios del notebook en primera persona.
- Ajustes de rendimiento: spark.sql.shuffle.partitions = 8 (el default de 200 lanzaba
  200 tareas por shuffle para mover 600 registros, unas 3 000 tareas en todo el notebook), y
  simplificación del desempate del nodo 2049 de 42 columnas a las 6 de monto, que son las
  únicas que pueden diferir entre filas del mismo préstamo.

### Viernes

Mañana
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- trazabilidad_nodos.md: verificación estática de los 69 nodos contra el notebook.
  69 de 69 con su regla implementada — 65 con regla y 4 (los RowID) sin regla que
  implementar, porque solo materializan un identificador que en Spark no hace falta.
- Herramienta ver_nodo.py para inspeccionar el .knwf sin abrir KNIME: lista los 69 nodos
  con lo que hace cada uno, traduce las reglas a lenguaje llano y resuelve el flag include,
  que era donde estaba el riesgo de leer un filtro al revés.

Tarde
- Auditoría de los 12 joins y las 5 agregaciones buscando el mismo patrón del nodo 1576.
  Resultados en preguntasfuncionales.md 3b, 3c y 3d:
  - Son dos los enganches sin consolidación, no uno: el 1576 (PAGO_PTAMO_LPS) y el
    94 (PAGO_PTAMO_USD). El 94 no ha causado daño solo porque el tipo de pago 170 no
    tiene liquidaciones este mes; es el mismo defecto, latente.
  - El hueco del 1576 además desactiva la consolidación del nodo 93: como agrupa por
    PAGO_PTAMO_LPS, las filas duplicadas le quedan como grupos distintos y no las une
    (entra 7, sale 7).
  - El resto quedó limpio: las llaves de join son únicas donde tienen que serlo, los cuatro
    joins del conteo no hacen crecer filas, y solo una agregación en todo el flujo depende del
    orden.
- Cálculo de los tres escenarios posibles del nodo 1576 para llevarlos a la sesión funcional
  con números en la mano (consolidar / conservar el menor / conservar el mayor), con una
  réplica independiente en pandas que confirma los totales del notebook al centavo.
- Preparación de la consulta para funcional con el caso concreto del préstamo
  1-405-462463, que tuvo 3 liquidaciones por L 4 299 541.65 y del que el reporte
  contabiliza una sola.

## Notas de la semana

- El material de partida fue mejor que en los flujos anteriores: el .knwf traía los
  settings.xml completos y los resúmenes de ejecución de la última corrida, lo que permitió
  validar nodo por nodo contra números reales en vez de solo revisar código. En cambio el PDF
  de documentación resultó truncado justo en los datos decisivos.
- Dos limitaciones de los datos de prueba: son de un solo mes (mayo 2026, y el archivo de
  liquidaciones solo cubre del 01 al 20). El tipo de pago 170 no tiene ni una fila, así que la
  rama PAGO_PTAMO_USD y la conversión con la tasa 26.4491 nunca se ejercitaron; y ningún
  préstamo dio neto negativo, así que la regla de piso en cero del nodo 2372 tampoco.
- Los tres bugs del laboratorio son riesgos de la migración, no del proceso original. El
  patrón de "primer valor" del nodo 2049 aparece también en otros flujos: conviene revisarlo
  en Seguros y Banca Más.
- Queda pendiente la sesión con funcional sobre las 9 preguntas abiertas, con prioridad en
  el destino de la salida, el alcance de Pagos Ficohsa y los nodos 1576/94 sin consolidar.
