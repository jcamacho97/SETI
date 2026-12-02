# Laboratorio de validación - nb_refinanciamiento.ipynb

Simulación del flujo tal como está desarrollado hoy en el notebook, corrida contra los csv
de `fuentes/`, que son exactamente los mismos datos de la última ejecución registrada del
proceso original (919 / 55 929 / 17 filas).

Script: `lab_refinanciamiento.py`. Se corre con `python lab_refinanciamiento.py`.

## Metodología

A diferencia del laboratorio de Seguros —donde Spark local se colgó y hubo que replicar la
lógica en pandas— aquí **sí levanta una sesión Spark de verdad**, así que el lab no
reimplementa nada: ejecuta las celdas del `.ipynb` una por una.

El lakehouse se simula sustituyendo `spark.read.table()` por una lectura de los csv, tipando
cada columna con el esquema que declara la documentación de cada fuente (35 / 7 / 2 columnas).
Es decir, el notebook corre creyendo que habla con Fabric.

Cuatro bloques de validación:

| Bloque | Qué contrasta | Comprobaciones |
|---|---|---:|
| A | El `.knwf` contra los parámetros que declara el notebook | 32 |
| B | El `.knwf` contra lo que documenta `Instrucciones.md` | 36 |
| D | Filas y columnas de cada nodo contra la ejecución registrada | 17 |
| E | Los datos resultantes contra las reglas y los invariantes | 28 |
| | **total** | **113** |

La única celda que el lab no ejecuta es la de persistencia Delta: escribe en el lakehouse,
está fuera del alcance de una validación y aquí no hay `delta.tables`.

## Resultado

**0 fallas, 2 avisos.** Los dos avisos son hallazgos conocidos y documentados, no defectos
del código: la discrepancia del formato de fecha del nodo 40 y la pérdida de dinero del nodo
1576.

---

## Bugs encontrados y corregidos

Los tres son defectos que introduje yo al portar a Spark. **Ninguno existe en el proceso
original** — son riesgos propios de la migración, y los tres valen la pena revisarlos en los
otros flujos.

### 1. El resultado no era reproducible (el más grave)

El nodo 2049 se queda con "la primera fila" de cada préstamo. En el proceso original eso es
el orden físico de la tabla; en Spark no existe tal cosa. Yo lo había resuelto con
`monotonically_increasing_id()`, que asigna ids según el particionamiento.

El lab corrió el mismo código sobre los mismos datos y dio **tres totales distintos**:

| Corrida | `Pagos Ficohsa` |
|---|---:|
| 1 | 34 906 703.23 |
| 2 | 33 670 872.43 |
| 3 | 32 893 335.82 |

Más de un millón de lempiras de diferencia entre corridas, sin tocar ni una línea. Bastó con
agregar un `.cache()` para que cambiara el plan y con él qué liquidación sobrevivía.

**Corregido**: el desempate ahora es un orden canónico por todas las columnas. Se corrió el
lab dos veces seguidas y el resultado es idéntico al centavo. Además el lab verifica que ese
orden no tenga empates dentro de un mismo préstamo, que es lo que garantiza que sea
determinista.

Sigue siendo un criterio arbitrario. Ver "Escenarios" abajo.

### 2. El plan crecía sin materializar nada

La cadena encadena seis joins y `consolidar()` lee su entrada tres veces. Sin materializar,
el plan llegó a **219 etapas y más de 800 broadcasts**, y cada `count()` recalculaba todo el
linaje desde los csv. El driver murió con `OutOfMemoryError: GC overhead limit exceeded`.

**Corregido**: `.cache()` en los cinco cortes de etapa (`df_40`, `df_42`, y las salidas de
`enganchar()`, `consolidar()` y el nodo 2049).

### 3. El caché se acumulaba entre re-ejecuciones

Consecuencia del arreglo anterior: cada re-ejecución en la misma sesión volvía a cachear sin
liberar lo anterior. En Fabric eso terminó tumbando la sesión después de decenas de corridas
(`Cannot call methods on a stopped SparkContext`).

**Corregido**: `spark.catalog.clearCache()` al inicio del notebook.

---

## Lo que pasó sin observaciones

### Conteos nodo por nodo (bloque D)

Los 17 puntos de control coinciden en filas **y** columnas con la ejecución registrada:

| Nodo | Filas | Cols | | Nodo | Filas | Cols |
|---:|---:|---:|---|---:|---:|---:|
| 25 | 621 | 35 | | 1584 | 619 | 39 |
| 26 | 619 | 35 | | 1576 | 623 | 40 |
| 40 | 619 | 36 | | 1569 | 623 | 41 |
| 41 | 55 929 | 43 | | 1574 | 623 | 41 |
| 42 | 1 186 | 43 | | 94 | 623 | 42 |
| 1592 | 620 | 37 | | 2049 | 619 | 42 |
| 66 | 619 | 37 | | 102 | 619 | 33 |
| 56 | 634 | 38 | | | | |
| 1571 | 619 | 38 | | | | |
| 1596 | 751 | 39 | | | | |

### Reglas contra los datos (bloque E)

- Todo canal de la salida está en la lista permitida; no sobrevive ningún `Garantias Bancarias`.
- Ninguna fecha quedó sin parsear; ninguna liquidación sin desembolso.
- Las seis ramas traen exactamente las filas que les corresponden (10 / 38 / 688 / 192 / 1 / 0).
- `Numero Prestamo` es único tras cada consolidación y tras el nodo 2049.
- Las tres fórmulas de salida se cumplen fila por fila, y ningún `Fondos Nuevos Neto` es negativo.
- Las 33 columnas salen en el orden exacto.

### El `.knwf` contra la documentación (bloques A y B)

Los 6 códigos de tipo de pago con sus renombres, los canales, la tasa 26.4491, las 33 columnas,
las 8 llaves de join, las 9 reglas de filtro, los 6 renombres y las 3 fórmulas: todo lo que
declara el notebook y todo lo que cita `Instrucciones.md` coincide con el `.knwf`.

Único ajuste: las fórmulas están documentadas con espacios alrededor de los operadores
(`$A$ + $B$`) y el `.knwf` las guarda pegadas (`$A$+$B$`). No cambia la operación; el lab las
compara ignorando espacios.

---

## El invariante de dinero

La prueba más útil del lab: consolidar duplicados no puede perder ni inventar montos.

| Columna | Antes | Después | Diferencia |
|---|---:|---:|---:|
| VALOR_PAGO_TC_FICOHSA | 696 579.82 | 696 579.82 | 0.00 |
| CHEQUE_CAJA_TERCEROS | 2 972 594.87 | 2 972 594.87 | 0.00 |
| CREDITO_CUENTA_LPS | 149 606 724.68 | 149 606 724.68 | 0.00 |
| **PAGO_PTAMO_LPS** | **37 290 816.98** | **32 196 756.00** | **−5 094 060.98** |
| CREDITO_CUENTA_USD | 349 925.00 | 349 925.00 | 0.00 |

Cuatro cierran en cero. El quinto es el nodo 1576, el único enganche sin consolidación
(pregunta funcional 3). El lab llegó a esa cifra por su cuenta, sin que se le dijera dónde
buscar.

---

## Escenarios para la sesión funcional

Como el desempate del nodo 2049 es arbitrario, se calcularon los tres criterios posibles
sobre los mismos datos. `Monto Lps` es 225 085 009.34 en los tres.

| Escenario | `PAGO_PTAMO_LPS` | `Pagos Ficohsa` | `Fondos Nuevos Neto` |
|---|---:|---:|---:|
| **A** - consolidado: suma, como los otros cinco enganches | 37 290 816.98 | 37 987 396.80 | 187 097 612.54 |
| **B** - orden canónico ascendente (el notebook hoy) | 32 196 756.00 | 32 893 335.82 | 192 191 673.52 |
| **C** - se conserva el mayor monto de cada préstamo | 34 987 660.02 | 35 684 239.84 | 189 400 769.50 |

El total real de liquidaciones tipo 3 es **37 290 816.98**, o sea que **solo el escenario A no
pierde dinero**. B y C descartan entre 2.3 y 5.1 millones de lempiras según qué fila se
conserve, y eso se traslada íntegro a `Fondos Nuevos Neto` inflándolo.

Entre B y C hay 2.8 millones de diferencia y ninguno tiene justificación de negocio: son dos
formas igual de válidas de romper un empate que no debería existir.

En el notebook se cambia con una línea: `CONSOLIDAR_PAGO_PTAMO_LPS = True` da el escenario A.
Hoy está en `False` para no alterar el comportamiento documentado sin autorización.

---

## Validación cruzada

Los escenarios se calcularon con una réplica independiente en pandas
(no comparte código con el notebook). El escenario B dio 32 196 756.00 / 32 893 335.82 /
192 191 673.52, **idéntico al centavo** a lo que produjo el notebook en Spark. Dos
implementaciones distintas llegando al mismo número.

---

## Limitaciones

- **Los datos son de un solo mes.** Las 619 filas de salida corresponden a mayo 2026, con
  `base_Liq_desembolsos` cubriendo del 01 al 20. Todo lo verificado aplica a esos datos; un mes
  con otra distribución de tipos de pago podría destapar casos que aquí no aparecen. En
  particular **el tipo 170 no tiene ni una fila**, así que la rama `PAGO_PTAMO_USD` y la
  conversión con la tasa 26.4491 nunca se ejercitaron con datos reales.
- **La regla de piso en cero del nodo 2372 tampoco se ejercitó**: ningún préstamo dio
  `Fondos Nuevos Neto` negativo este mes.
- **El lab no valida la escritura en Delta**, solo la transformación.
- **El orden canónico del nodo 2049 no reproduce el del proceso original**, solo garantiza que
  sea el mismo en cada corrida. Mientras la pregunta funcional 3 siga abierta, los totales del
  notebook no van a cuadrar contra los del proceso original para esos tres préstamos.
