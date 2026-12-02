# Preguntas funcionales

Preguntas para resolver con Leidy (o el equipo funcional). Ordenadas de mayor a menor
impacto dentro de cada rama. El detalle y los números completos de cada hallazgo están
en `laboratorio_rama_a.md` y `laboratorio_rama_b.md`.

## Rama A

## 1. El dedupe pierde el 68.7% de sus filas por CLIENTE vacío — ¿es aceptable?

La deduplicación (nodos 2517/2518) agrupa por `Fecha + CLIENTE`. El 27% de las filas
(811 de 2995) traen `CLIENTE = NULL` (literal, no vacío real). Como la llave solo tiene
esos dos campos, todas las filas de CLIENTE=NULL en una misma fecha caen en un solo
grupo, y el dedupe se queda con una sola fila de las 811 — se pierden 804.

739 de esas 811 filas son justo `TICKET` tipo `Z0xx` / `AREA = "Remitido a canal alterno
/ digital"` — el objeto central de este reporte, no un caso raro.

¿Se acepta esta pérdida (es el mismo comportamiento que ya tiene el KNIME real hoy), o la
llave de dedupe necesita otro campo de respaldo (por ejemplo `TICKET`, o `ID` cuando
exista) para no fusionar transacciones distintas que comparten fecha y no tienen cliente
identificado?

## 2. ¿Cruzar por CODIGOEMPLEADO en vez de por USUARIORED (nodo 2419)?

El cruce actual (`USUARIO` de la base = `USUARIORED` del maestro, en minúsculas) da 89%
de match (2665/2995). De las 330 filas sin cruce se confirmó que el empleado sí existe en
el maestro en todos los casos revisados, pero su `USUARIORED` está vacío o tiene un
dígito distinto al de `USUARIO` (ej. `hn38013` vs `HN38023` del mismo empleado).

El flujo de Seguros ya resuelve un problema parecido cruzando por `CODIGOEMPLEADO`
(extrayendo el número de `USUARIO`, quitando el prefijo "hn"). ¿Vale la pena aplicar el
mismo criterio acá para no depender de que `USUARIORED` esté bien diligenciado, o el
cruce por `USUARIORED` es intencional (por ejemplo, porque hay usuarios con nombre de
red que no tienen `CODIGOEMPLEADO` numérico)?

## 3. ¿Cantidad_Cambio_de_Pin debe llegar a la salida?

El csv actual trae una columna (`Cantidad_Cambio_de_Pin`) que no existía cuando se
configuraron los nodos de KNIME de este tramo — no aparece en ninguna de sus fichas.
Tal como está replicado el flujo, esta columna se descarta en el paso de deduplicación
(nodo 2518). ¿Debe incluirse en la salida `Salida Migracion Canales Alernos`, o
efectivamente no aplica a este reporte y se puede seguir descartando?

## Rama B

## 4. El reporte final deja fuera al 59% de las agencias con retiros de ventanilla — ¿es aceptable?

El cruce final (nodo 2453) es un `LeftOuterJoin` desde la rama ATM. `Retiros
Agencias.csv` tiene 198 agencias con actividad de ventanilla, pero solo 82 tienen algún
ATM mapeado en `Listado de agencias - ATM.csv` — así que **116 agencias (59%) con
retiros reales nunca aparecen** en "Mix Retiros ATM Vrs Ventanilla".

¿El reporte debe cubrir únicamente agencias con ATM (comportamiento actual), o debe
mostrar el universo completo de agencias con actividad — en cuyo caso el join tendría
que cambiar a Full Outer, dejando `Cantidad_Trnx_ATM` en 0/nulo para las agencias sin
cajero?

## 5. Solo el 36.5% del volumen de transacciones ATM tiene agencia asignada — ¿el listado de agencias está desactualizado?

`Base Transacciones ATM.csv` trae actividad real de 581 terminales distintos, pero
`Listado de agencias - ATM.csv` solo tiene 125 códigos de terminal registrados. Medido
en volumen de transacciones (no solo en cantidad de terminales), **el 63.5% de las
transacciones ATM se descarta** en el filtro del nodo 2445 porque su terminal no
aparece en el listado.

¿Hace falta actualizar `Listado de agencias - ATM.csv` con los terminales que faltan, o
esos terminales corresponden a cajeros que ya no deberían contarse (dados de baja,
duplicados, de otra red)?

## 6. Cuando una agencia tiene varios ATMs, el reporte solo identifica uno — ¿es aceptable?

El nodo 2446 suma las transacciones (`registros`) de todos los ATMs de una misma
agencia, pero identifica la agencia con el código/nombre de **un solo ATM elegido
arbitrariamente** (`First`). 31 de las 82 agencias del reporte final tienen más de un
ATM (una llega a tener 5). Para esas 31 agencias, `COD_ATM`/`Nombre_Cajero` van a
mostrar un cajero puntual mientras que `Cantidad_Trnx_ATM` es la suma de todos.

¿El reporte necesita el detalle por ATM individual (una fila por cajero), o el nivel de
agregación correcto es por agencia y entonces `COD_ATM`/`Nombre_Cajero` deberían
quitarse o reemplazarse por algo que sí represente a la agencia completa (por ejemplo,
la cantidad de ATMs)?
