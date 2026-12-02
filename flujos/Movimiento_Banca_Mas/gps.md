# GPS - Registro de trabajo (1 semana)

Detalle técnico día a día del trabajo realizado sobre el flujo Movimientos Banca Más
(comparación de la cartera Banca Más mes actual vs. mes anterior y diferencia de saldo por
ejecutivo). Cada nodo referenciado corresponde a un nodo real de KNIME extraído de
`movimientos_bca_mas.knwf` y desarrollado/validado en `nb_movimientos_banca_mas.ipynb`.

Todos los días arrancan con las reuniones fijas del equipo:

- "Daily" del equipo.
- "Checkpoint" de avance técnico.
- "Transferencia KN Reportes Productividad".

## Semana única — Lineage, notebook completo y carga incremental

### Lunes 20/07

"Mañana"
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Arranque del flujo Movimientos Banca Más. Se intenta extraer el orden de nodos desde
  `movimientos_bca_mas.svg` (mismo método que se usó para `seguros.svg`), pero sirve solo
  como guía visual. Se abre `movimientos_bca_mas.knwf` como zip: adentro está el proyecto
  KNIME completo (`workflow.knime` + una carpeta `settings.xml` por nodo), igual que en
  Referidos.
- Reconstrucción del grafo a partir del DAG de conexiones: 61 nodos en total — 60 activos
  y 1 huérfano ("2266", Rule-based Row Filter desconectado y sin `settings.xml`, no
  participa en el flujo). Se identifican las 2 fuentes (File Reader "29" mes anterior y
  "2102" mes actual) y la única salida (CSV Writer "1701").

"Tarde"
- Redacción de `lineage_salida_movimientos_bca_mas.md`: camino principal de la rama Mes
  Actual (2102, 1715, 31, 33, 35 → Joiner 1745), rama Mes Anterior (29, 30, 1706, 32, 34,
  36, 1730 → Joiner 1745), la cadena larga de Rule Engine de consolidación (37 al 1720),
  GroupBy 1698, Column Filter 1733, Math Formula 1734, Rule Engine 1739, Column Resorter
  1069, filtro 1728 y salida 1701. Diagrama textual y observaciones críticas: rutas de
  archivo del equipo de `lflores` sin remapear, nodos desde el 1730 en estado *IDLE* con
  advertencias de columnas `_Anterior` faltantes, y los nodos *(deprecated)* del KNIME
  original.

### Martes 21/07

"Mañana"
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Extracción de la configuración interna de cada nodo desde los `settings.xml` del `.knwf`
  (reglas, mapeo de renombres, llaves de join, expresiones, rutas). Redacción de
  `Instrucciones.md` nodo por nodo en orden de flujo, con entradas/salidas, propósito y
  tipo de dato de cada columna de las fuentes (leído de `ColumnClass/cell_class`).

"Tarde"
- "Hallazgo crítico": los filtros "35" y "36" están en modo *exclude* (`include=false`) —
  no conservan `TIPO_CUENTA = PLANILLA`, la **excluyen** (dejan las NO PLANILLA). Se
  corrige el lineage, que lo tenía al revés. Se confirma el Joiner "1745" como
  `FullOuterJoin` con `Cuenta = Cuenta_Anterior`, y el filtro final "1728" también en
  *exclude* (descarta `Usuario Perfil IN (13653, 22319, 35881, 36747)`).
- Se documenta el tipado por columna: `Fecha_Apertura` llega como texto (no fecha), y
  `EjecutivoPerfil` aparece como tipo mixto (Double/String) entre los dos meses — anotado
  para vigilar al portar.

### Miércoles 22/07

"Mañana"
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Llegan a `fuentes/` las dos fuentes: `Cartera_Banca_Mas.csv` (mes actual) y
  `Cartera_Banca_Mas_Mes_Anterior.csv` (mes anterior), 3000 filas cada una. Análisis de
  esquema y calidad leyendo el csv completo, no una muestra.
- "Hallazgos": ambos archivos traen la columna `Banca` **duplicada** (posiciones 3 y 19;
  la segunda con valor "Banca Mas" es la que usa el filtro de negocio). Los nombres de
  columna **difieren entre los dos archivos** para el mismo dato (`Codigo_Target` vs
  `TargetCodigo`, `Saldo_Total` vs `SaldoTotal`, `TIPO_CUENTA` vs `TIPO DE CUENTA`, etc.).
  El archivo del mes actual trae mojibake en ~357 filas (`PEREIRA NUÃ‘EZ` = `NÚÑEZ`); el
  del mes anterior no. Ambos con BOM al inicio. Coincidencia baja entre meses: solo 222
  cuentas comunes en crudo.

"Tarde"
- Arranque de `nb_movimientos_banca_mas.ipynb` en Spark. Normalización de esquema por
  **posición** (no por nombre, por la columna `Banca` duplicada), llevando cada fuente al
  esquema canónico de KNIME (mes anterior con sufijo `_Anterior`).
- Rama Mes Actual: nodos "31" (filtro Banca Mas), "33" (Codigo_Target = 14), "35"
  (excluye PLANILLA). Rama Mes Anterior: nodos "32/34/36" equivalentes y "1730"
  (`Cuenta_2_Anterior = Cuenta_Anterior` cuando `Perfil_Anterior > 0`). String to Number
  "1706" resuelto como cast de los saldos a double dentro de la normalización.

### Jueves 23/07

"Mañana"
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Nodo "1745" (Joiner `FullOuterJoin`). Cadena de consolidación (coalesce) en dos pasadas
  respetando el orden exacto del DAG: primera pasada rellena las columnas del mes actual
  desde su versión `_Anterior` (nodos 37 al 1727), segunda pasada rellena las `_Anterior`
  desde las ya consolidadas (nodos 1725 al 1720); los nodos de saldo (1711/1722/1742/1735)
  rellenan con `0.00`.
- Nodo "1698" (GroupBy por `Cuenta`, `First` con `ignorenulls`), "1733" (Column Filter, 18
  columnas), "1734" (Math Formula — `Diferencia_Saldo_Lps = Saldo_Total_Lps_Actual -
  Saldo_Total_Lps_Mes_Anterior`), "1739" (Rule Engine — marca Aumento/Disminución), "1069"
  (Column Resorter) y "1728" (filtro final de usuarios). Cierre del cuerpo del notebook.

"Tarde"
- Validación con Spark real (PySpark 3.5.1) contra los csv de `fuentes/`, ejecutando las
  celdas del notebook de punta a punta. Conteos por etapa: fuentes 3000 c/u → mes actual
  filtrado 1739, mes anterior 1780 → join full outer 3404 → salida final 3404 (1758
  "Aumento" / 1646 "Disminucion").
- Investigación de la baja coincidencia entre meses: es real (muestras parciales; 115 de
  las 222 cuentas comunes sobreviven a los filtros), no un problema de tipo en la llave.
  Se blindan los tipos de la llave (`Cuenta`/`Cuenta_Anterior` a double) y de las columnas
  tipadas, para que el flujo sea robusto ante cómo Fabric infiera el csv.
- Redacción de `preguntasfuncionales.md` (sentido de la diferencia de saldo para cuentas
  presentes en un solo mes, marca de 0 como "Aumento", usuarios excluidos, mojibake) y
  `pendientestecnicos.md` (columna `Banca` duplicada en la ingesta, nombres de tabla,
  tipos de la llave, determinismo del GroupBy First).

### Viernes 24/07

"Mañana"
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Definición de la carga: es un proceso periódico, así que la salida se persiste con
  **upsert** (actualizar registros modificados + insertar nuevos) usando `Cuenta` como
  llave. Se agrega la celda de guardado con `DeltaTable.merge`
  (`whenMatchedUpdateAll` + `whenNotMatchedInsertAll`) sobre
  `ARCHIVOS_KNIME.salida_movimientos_saldos_por_ejecutivo`; la primera corrida crea la
  tabla.
- "Hallazgo técnico": la tabla Delta no admite espacios en los nombres de columna, así que
  antes de escribir se saneen `Usuario Perfil` → `Usuario_Perfil` y
  `Flag Aumento/Disminucion` → `Flag_Aumento_Disminucion`. Se descarta `Cuenta` nula y se
  deduplica por `Cuenta` antes del merge para evitar el error "multiple source rows
  matched".

"Tarde"
- Validación de la semántica del upsert con dos corridas (crea la tabla, luego actualiza
  el saldo de una cuenta existente e inserta una cuenta nueva): correcto. La escritura
  Delta no se pudo ejecutar en el entorno local por la limitación de `winutils` de Spark
  en Windows (no aplica en Fabric); la semántica se validó con una simulación equivalente.
- Limpieza del notebook: se quitan los comentarios y textos de markdown verbosos, dejando
  el estilo sobrio de `nb_referidos_canales_alternos.ipynb` (título corto por nodo, código
  directo). Se reconfirma con el inventario y el DAG que el flujo tiene **una sola salida**
  (un único writer "1701", un único nodo sumidero).
- Cierre de sprint: repaso general del flujo contra el estado real en Fabric (tablas
  todavía sin cargar, ver `pendientestecnicos.md`) y actualización final de
  `preguntasfuncionales.md` y `pendientestecnicos.md`.
