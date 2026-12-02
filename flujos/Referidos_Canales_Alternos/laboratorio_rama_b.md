# Laboratorio de validación — Rama B (nb_referidos_canales_alternos.ipynb)

Simulación nodo por nodo de la Rama B, corrida contra los csv reales de `fuentes/`
(`Base Transacciones ATM.csv`, 581 filas; `Listado de agencias - ATM.csv`, 125 filas;
`Retiros Agencias.csv`, 87,843 filas — esta última con volumen real, no una muestra
chica). Misma metodología que en `laboratorio_rama_a.md`: sin Spark disponible en este
entorno, se replicó cada paso (strip, join, filter, groupBy+first/sum/count) a mano
sobre los csv.

## 1. Hallazgo crítico: solo 82 de las agencias con retiros de ventanilla llegan al reporte final — se pierde el 59%

El cruce final (nodo 2453) es un `LeftOuterJoin` con la rama ATM como lado izquierdo.
Eso significa que el universo del reporte final queda limitado a **las agencias que
tienen al menos un ATM mapeado**, no a todas las agencias con actividad.

- **Retiros Agencias.csv tiene 198 agencias distintas** con actividad de ventanilla.
- **Solo 82 de esas agencias tienen algún ATM mapeado** en `Listado de agencias -
  ATM.csv` y por lo tanto aparecen en el reporte.
- **116 de 198 agencias (59%) con retiros de ventanilla reales nunca aparecen en "Mix
  Retiros ATM Vrs Ventanilla"**, porque el join arranca del lado de ATM.

Al revés no hay pérdida: las 82 agencias con ATM sí tienen dato de ventanilla (0 de 82
quedan con `Cantidad_Trnx_Caja` nulo).

Si el propósito del reporte es comparar el uso de ATM vs. ventanilla **agencia por
agencia**, un `LeftOuterJoin` desde ATM deja fuera a la mayoría de las agencias del
banco (las que no tienen cajero automático, o cuyo cajero no está en el listado). Ver
`preguntasfuncionales.md` pregunta 4.

## 2. Hallazgo crítico: solo el 36.5% del volumen de transacciones ATM llega a tener agencia asignada

El cruce `acc_termid` (Trnx ATM) = `acc_termid` (Listado de agencias) tiene:

- **21.3% de match a nivel de terminal** (124 de 581 terminales existen en el listado
  de agencias).
- Pero medido en **volumen de transacciones** (suma de `registros`), el impacto es
  todavía mayor: de 490,112 transacciones totales, **solo 178,727 (36.5%) terminan con
  un `codigo_t24` asignado** — el resto (311,385, 63.5%) se descarta en el filtro del
  nodo 2445 porque su terminal no está en el listado de agencias.

`Listado de agencias - ATM.csv` solo tiene 125 códigos de terminal registrados, mientras
que `Base Transacciones ATM.csv` trae actividad real de 581 terminales distintos — el
listado de mapeo está muy desactualizado o incompleto frente a los cajeros que
realmente están operando. Ver `preguntasfuncionales.md` pregunta 5.

## 3. Ambigüedad real: 31 de las 82 agencias finales tienen más de un ATM, y el reporte solo muestra uno

El nodo 2446 (`GroupBy` por `codigo_t24`) suma `registros` de todos los terminales de
una misma agencia, pero usa el método `First` para `acc_termid`/`terminal_location` — es
decir, se queda con el código y nombre de **un solo cajero elegido arbitrariamente**
(el primero que aparezca) para representar a toda la agencia.

Se confirmó sobre los datos reales: **31 de las 82 agencias que llegan al reporte final
tienen más de un ATM** (una llega a tener 5 ATMs distintos). Para esas 31 agencias
(38% del total del reporte), las columnas `COD_ATM` y `Nombre_Cajero` de la salida van
a mostrar un cajero puntual, mientras que `Cantidad_Trnx_ATM` es la suma de **todos**
los cajeros de esa agencia — el dato del cajero individual y el conteo que aparece a su
lado no corresponden a la misma cosa. Ver `preguntasfuncionales.md` pregunta 6.

## 4. Confirmado: el padding de espacios en Base Transacciones ATM.csv es real y por eso existe el strip() del nodo 2444

El 100% de los valores de `acc_termid` en el csv fuente traen espacios de relleno
pegados (ej. `"SHN00058        "`, 16 caracteres en vez de 8) — confirma que el
`String Manipulation` (nodo 2444, `strip()`) no es un paso cosmético sino necesario:
sin él, el join contra el listado de agencias (que sí viene limpio) daría 0% de match.

Ya corre bien en el notebook (`df_2444` usa `trim()` sobre `acc_termid`).

## 5. Otras observaciones (no bloquean, solo para tener presente)

- `terminal_location`, `acc_ident` y `terminal_city` en `Base Transacciones ATM.csv`
  **también** traen el mismo padding de espacios que `acc_termid`, pero **ningún nodo
  del flujo real los limpia** — se descartan antes de la salida final (Column Filter
  2450), así que hoy no afecta el reporte, pero si alguno de esos campos llega a
  necesitarse más adelante, va a traer el relleno intacto.
- `ACCOUNT_1` (Retiros Agencias.csv) no es un monto ni un identificador simple — es un
  número de cuenta con prefijo de moneda (`HNL100005396`). El nodo 2448 la usa solo para
  contar filas (`Count`), así que el contenido real de la columna no afecta el resultado,
  pero conviene no reutilizarla en otro contexto asumiendo que es numérica.
- `Retiros Agencias.csv` viene con `ANIO=2026` y `MES=7` en el 100% de las filas
  revisadas — es una ventana de un solo mes, igual que la Rama A (una semana). Los
  porcentajes de este laboratorio deberían confirmarse contra un rango más amplio antes
  de asumir que se mantienen en producción.

## Limitaciones de esta simulación

Mismo caso que en `laboratorio_rama_a.md`: sin Spark real disponible, esto es una
traducción fiel de cada paso (join, filter, groupBy con first/sum/count) hecha a mano
sobre los csv. A diferencia de la Rama A, `Retiros Agencias.csv` sí tiene volumen real
(87,843 filas, no una muestra chica), así que los porcentajes de esa fuente en
particular son más confiables como señal que los de la Rama A.
