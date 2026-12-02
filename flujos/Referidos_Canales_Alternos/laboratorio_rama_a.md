# Laboratorio de validación — Rama A (nb_referidos_canales_alternos.ipynb)

Simulación nodo por nodo de la Rama A, corrida contra los csv reales de `fuentes/`
(`Base_Canales_Alternos.csv`, 2995 filas, y `Maestro_Consolidado.csv`, 1542 filas). El
objetivo era el mismo que en el laboratorio de Seguros: probar con datos de verdad, no
solo leyendo el código, qué cruza y qué no.

## Metodología

No hay sesión Spark disponible en este entorno, así que se replicó cada paso del
notebook (join, concat_ws, groupBy+first, regla de COD_AGENCIA) directamente sobre los
csv reales. Los conteos deberían coincidir con lo que dé Fabric al correr el notebook de
verdad, salvo posibles diferencias de borde en el cast de tipos.

## 1. Hallazgo crítico: el dedupe (nodos 2517/2518) borra el 27% de las filas por CLIENTE vacío

La llave de deduplicación es `Concatenate = Fecha + "-" + CLIENTE`. El archivo trae 7
fechas distintas (`2026-07-01` a `2026-07-08`), y **811 de las 2995 filas (27%) traen el
texto literal `NULL` en CLIENTE** en vez de un nombre real.

Como la llave solo tiene Fecha+CLIENTE, todas las filas de una misma fecha con
CLIENTE=NULL caen en el mismo grupo — hay solo **7 grupos** (uno por fecha) para las 811
filas. El `GroupBy` con `first()` se queda con una sola fila por grupo, así que:

- Se pierden **804 de las 811 filas con CLIENTE=NULL** (99% de ellas).
- Eso es el **68.7% de toda la pérdida** que produce el dedupe (1171 filas perdidas en
  total sobre las 2995 originales).

No es un caso raro ni marginal: **739 de esas 811 filas son exactamente `TICKET` tipo
`Z0xx` con `AREA = "Remitido a canal alterno / digital"`** — es decir, son justo los
referidos a canal alterno, el objeto central de este reporte. `ID` también viene vacío en
800 de esas 811 filas, así que tampoco sirve como respaldo de la llave tal como está el
dato hoy.

**Esto es una pregunta funcional, no algo que se pueda decidir solo con el código**: ver
`preguntasfuncionales.md` pregunta 1.

## 2. Cruce contra Maestro Empleados (nodo 2419): 89% de match

De las 2995 filas, **2665 (89%) cruzan** contra `USUARIORED` (en minúsculas) del maestro.
De las 330 que no cruzan (22 valores de `USUARIO` distintos), se aisló la causa raíz
tomando 5 casos al azar y buscándolos por `CODIGOEMPLEADO` en vez de por `USUARIORED`:

- En **todos** los casos revisados el empleado **sí existe** en el maestro (el código
  numérico de `USUARIO` aparece como `CODIGOEMPLEADO` real).
- Pero en esos registros, `USUARIORED` está **en blanco** (ej. `CODIGOEMPLEADO 24554,
  33319, 33895` no tienen `USUARIORED` diligenciado), o trae un **dígito distinto** al de
  `USUARIO` (ej. `hn38013` en la base vs. `HN38023` en el maestro para el mismo empleado —
  posible error de tecleo o desfase entre sistemas).

Se probó además si el 89% se explica solo por usuarios en formato `hn#####`: de las 73
filas cuyo `USUARIO` NO sigue ese patrón (nombres de usuario tipo `cjgodoy`, `rdartica`,
etc.), **71 (97%) sí cruzan** — el cruce por texto funciona bien en general, el problema
es específico de la combinación `hn#####` + `USUARIORED` vacío/desfasado en el maestro.

No se encontraron `USUARIORED` duplicados en el maestro (1393 valores, todos únicos), así
que no hay riesgo de que el join multiplique filas (fan-out).

Ver `preguntasfuncionales.md` pregunta 2 — vale la pena confirmar si conviene cruzar por
`CODIGOEMPLEADO` (extrayendo el número de `USUARIO`, como ya hace el flujo de Seguros)
en vez de por `USUARIORED` como texto.

## 3. Relleno de COD_AGENCIA (nodo 2433): funciona en 87% de los casos que lo necesitan

1793 de las 2995 filas (60%) traen `COD_AGENCIA=NULL` en el archivo original. De esas:

- **1567 (87%) se rellenan correctamente** con `CODIGOAGENCIAT24` del maestro, vía el
  cruce del punto 2.
- **226 (7.5% del total de filas)** siguen sin agencia después de la regla, porque son
  parte del mismo 11% que no cruzó en el punto 2. No es un bug adicional, es consecuencia
  directa del hallazgo 2.

## 4. Columna `Cantidad_Cambio_de_Pin`: no estaba contemplada en los nodos reales de KNIME

El archivo actual trae una columna (`Cantidad_Cambio_de_Pin`) que no aparece en ninguna
de las listas de columnas de los nodos 2517/2518/2434/2420 del `.knwf` real — es decir,
no existía cuando se configuró este tramo del flujo en KNIME. Tal como está construido el
notebook (el `GroupBy` del nodo 2518 usa una lista explícita de columnas, replicando el
comportamiento real del nodo), esta columna nueva se descarta silenciosamente en el
dedupe. Ver `preguntasfuncionales.md` pregunta 3.

## 5. Otras observaciones (no bloquean, solo para tener presente)

- `SERVICIO` trae dos variantes del mismo texto (`"Remitido a canal alterno / digital"` y
  `"Y. Remitido a canal alterno / digital"`, con un prefijo `"Y. "` de más en algunas
  filas). No afecta ningún join/regla de la Rama A, solo queda así en la columna de salida.
- Ya resuelto en el código (no requiere pregunta): el texto literal `"NULL"` en `ID` y
  `COD_AGENCIA` se maneja con `.option("nullValue", "NULL")` en
  `fuentes/carga_base_canales_alternos.py`; sin ese ajuste esas columnas cargarían como
  `string` en vez de numéricas.

## Limitaciones de esta simulación

Igual que en el laboratorio de Seguros: no hay Spark real corriendo en este entorno, así
que esto es una traducción fiel a los mismos pasos (join, concat, groupBy+first) hecha a
mano sobre los csv. Los números deberían coincidir al correr el notebook real en Fabric.
El archivo de origen es una ventana de una semana (7 días), así que los porcentajes de
match/pérdida deberían confirmarse también contra un rango más amplio antes de asumir que
se mantienen igual en producción.
