# Preguntas funcionales - Refinanciamiento

Preguntas para resolver en la sesión con el equipo funcional. Ordenadas de mayor a menor impacto.

Todas las cifras de abajo salen de correr la lógica del notebook contra los CSV de `fuentes/`,
que son exactamente los mismos datos de la última ejecución guardada del KNIME
(919 / 55 929 / 17 filas). La reimplementación reproduce los conteos de KNIME nodo por nodo,
así que los números son los que hoy produce el flujo en producción.

---

## 1. Destino real de la salida (nodo 1594)

El CSV Writer escribía directo a:

```
C:\Users\lflores\Desktop\Rutas\Refinanciamientos\Salida Refinanciamientos 2.csv
```

Ruta local del equipo de una persona, con política `Overwrite`. Falta definir dónde debe
quedar en Fabric: ¿tabla Delta en el lakehouse, archivo en `Files/`, o un export a CSV
generado desde el notebook?

- ¿Nombre de la tabla? La propuesta provisional es `ARCHIVOS_KNIME.salida_refinanciamientos`.
- ¿Sobrescritura completa cada corrida (como el `Overwrite` de KNIME) o acumulación
  histórica por periodo con `MERGE`? Si es histórico, hace falta una columna de periodo,
  porque hoy no existe ninguna en las 33 columnas de salida.
- El "2" en el nombre del archivo sugiere que hubo una salida 1. ¿Existe otra salida de
  este flujo que no esté en el workflow?

Por ahora el notebook deja el resultado en `df_1594` con `display()` y la escritura
desactivada (`ESCRIBIR_SALIDA = False`).

---

## 2. `Pagos Ficohsa` solo cubre 3 de los 6 tipos de pago que el flujo captura

Esta es la pregunta de mayor impacto sobre el número final.

El flujo trae seis columnas de monto, pero el nodo 1599 suma solo tres:

| Columna | Tipo de pago | ¿Entra a `Pagos Ficohsa`? | Monto del mes |
|---|---|---|---:|
| `PAGO_PTAMO_LPS` | 3 - DESEMBOLSO INTERNO PAGO PR, DD | **sí** | 37 290 816.98 |
| `Pago Ptmo Dolares Lps` | 170 - DESEMBOLSO INTERNO PAGO PR, DD $ | **sí** | 0.00 |
| `VALOR_PAGO_TC_FICOHSA` | 8 - DES. CH. CAJA PAGO T/C FICOHSA | **sí** | 696 579.82 |
| `CREDITO_CUENTA_LPS` | 9 - DESEMBOLSO MANUAL BCC/BCA | no | 149 606 724.68 |
| `CHEQUE_CAJA_TERCEROS` | 158 - DESEMB CH DE CAJA A TERCEROS | no | 2 972 594.87 |
| `CREDITO_CUENTA_USD` | 202 - DESEMBOLSO MANUAL BCC/BCA $ | no | 349 925.00 |

La fórmula literal del nodo 1599 es:

```
$PAGO_PTAMO_LPS$ + $Pago Ptmo Dolares Lps$ + $VALOR_PAGO_TC_FICOHSA$
```

Dos precisiones para leer bien la tabla:

- **`PAGO_PTAMO_USD` (código 170) sí está cubierto**, aunque su nombre no aparezca en la
  fórmula: entra como `Pago Ptmo Dolares Lps`, que es esa misma columna convertida a lempiras
  en el nodo 95. Son los dos lados, lempiras y dólares, del mismo concepto (código 3 y 170,
  "DESEMBOLSO INTERNO PAGO PR, DD"). Por eso se cuenta como cubierto.
- **Los montos de la tabla son a nivel del nodo 42**, antes de que el nodo 2049 descarte
  duplicados. Si se suman los tres que sí entran dan L 37 987 396.80, pero el `Pagos Ficohsa`
  que realmente sale es L 34 906 703.23. La diferencia son exactamente **L 3 080 693.57**, que
  es la pérdida descrita en la pregunta 3 — las dos cifras cuadran entre sí.

La lectura razonable es que las tres que sí entran son las que representan dinero que se
quedó en Ficohsa pagando deuda previa, y las otras tres son dinero que efectivamente salió
al cliente (crédito a cuenta, cheque a terceros). Se documenta como interpretación, no como
regla confirmada.

- ¿Se confirma ese criterio?
- Si es así, las tres columnas que no suman viajan a la salida solo como referencia. ¿Se
  siguen necesitando en el reporte o se pueden quitar?

## 2b. Códigos de liquidación que el flujo no recoge

Antes de la tabla, un punto que evita perseguir el archivo equivocado:

> **La matriz de códigos no influye en ningún número del reporte.** `DESCRIPCION` solo
> aparece en tres nodos: el File Reader #1568 que la lee, el Joiner #1593 que la pega y el
> Joiner #41 que la arrastra. Ahí muere: las seis ramas de tipo de pago solo pasan
> `CODIGO_LLAVE_PRESTAMO` y `VALOR_PAGO` a la cadena principal, y `DESCRIPCION` no está entre
> las 33 columnas de salida. Hoy la matriz es puramente decorativa.
>
> Lo que decide qué se captura son los **seis filtros con el código escrito a mano**
> (nodos 43, 44, 45, 47, 48, 52). Agregar un código a la matriz no cambia nada; agregar una
> rama sí.

Dicho eso: de las 1 186 liquidaciones que corresponden a desembolsos del mes (nodo 42),
quedan fuera **L 18 810 607.06** en 257 filas. La columna de días es la diferencia entre
`FECHA_VALIDA` de la liquidación y `FECHA_APERTURA` del préstamo, y separa bastante bien dos
grupos:

| Código | Descripción en la matriz | Filas | Monto | Días tras la apertura (mín/mediana/máx) |
|---:|---|---:|---:|---|
| 66 | DESEMBOLSO PTMO FIDEICOMISO L | 57 | 11 366 150.29 | 0 / 0 / 0 |
| 100 | *(no está)* | 65 | 6 423 562.77 | 0 / 0 / 0 |
| 136 | *(no está)* | 3 | 199 466.50 | 0 / 0 / 0 |
| 230 | DESEMBOLSO PTMO FIDEICOMISO $ | 14 | 147 032.00 | 0 / 0 / 0 |
| 160 | *(no está)* | 2 | 7 228.23 | 0 / 0 / 0 |
| 90 | *(no está)* | 86 | 383 148.94 | 1 / 1 / 3 |
| 2 | *(no está)* | 20 | 164 327.10 | 1 / 7 / 14 |
| 10 | *(no está)* | 6 | 43 583.05 | 1 / 1 / 2 |
| 16 | *(no está)* | 2 | 43 093.76 | 1 / 1.5 / 2 |
| 218 | *(no está)* | 1 | 33 000.00 | 10 / 10 / 10 |
| 148 | *(no está)* | 1 | 14.42 | 6 / 6 / 6 |

Como referencia, los seis códigos que **sí** se capturan van todos de 0 a 3 días.

Preguntas concretas:

- **Los cinco de día 0 (L 18 143 439.79, el 96 % de lo no capturado)** ocurren el mismo día de
  apertura del préstamo, igual que los códigos capturados. Se parecen a parte del desembolso.
  El más grande, **66 - DESEMBOLSO PTMO FIDEICOMISO L (L 11.37M en 57 préstamos)**, ya está en
  la matriz que el flujo carga pero nadie lo recoge. ¿Es omisión, o el fideicomiso se excluye a
  propósito? Misma pregunta para 230 (su equivalente en dólares) y para 100, 136 y 160.
- **Los de día 1 o más (L 667 167.27)** parecen movimientos posteriores del préstamo (pagos,
  cuotas), no parte del desembolso. ¿Se confirma que no aplican a este reporte? El código 2 es
  el más sospechoso: es el movimiento más frecuente de todo `base_Liq_desembolsos`
  (36 488 de 55 929 filas) y aquí aparece con mediana de 7 días.
- Si funcional decide incorporar alguno, hay que definir **a cuál de las seis columnas de monto
  se suma, o si abre columna propia**, y si entra o no a `Pagos Ficohsa` (ver pregunta 2).

### Si además se quiere completar la matriz

Es una decisión aparte, de documentación, no afecta números. La matriz tiene 17 códigos y
`base_Liq_desembolsos` trae 48 distintos — pero todas las descripciones de la matriz empiezan
con "DES."/"DESEMB", así que probablemente sea un catálogo **solo de códigos de desembolso**, y
esté completa para lo que fue hecha. Faltarían nada más los que se confirmen como desembolso:
100, 136 y 160 (los de día 0). Vive en tres lugares que hay que mantener sincronizados:

| Dónde | Qué es |
|---|---|
| `fuentes/matriz_codigos.csv` | copia de trabajo en este proyecto |
| `C:\Users\lflores\Desktop\Rutas\Refinanciamientos\Matriz Codigos Liquidacion.csv` | original que leía KNIME (File Reader #1568) |
| `ARCHIVOS_KNIME.matriz_codigos` | tabla en Fabric que consume el notebook |

Falta saber **quién mantiene ese archivo**: es un CSV a mano, sin dueño documentado, y no se
actualiza solo cuando el core agrega un tipo de pago nuevo.

---

## 3. El enganche de `PAGO_PTAMO_LPS` no consolida duplicados (nodos 1576 y 2049)

Los otros cinco enganches de monto están rodeados del patrón Value Counter → GroupBy(Sum)
que suma las liquidaciones múltiples de un mismo préstamo. El de `PAGO_PTAMO_LPS` (nodo 1576)
no lo tiene: entra con 619 filas y sale con 623.

Esas 4 filas extra llegan al GroupBy 2049, que agrega con `First` — es decir, **se queda con
una liquidación y descarta las demás en vez de sumarlas**. En el mes analizado son tres
préstamos:

| Numero Prestamo | Liquidaciones tipo 3 | Total real | Lo que llega a la salida |
|---|---:|---:|---:|
| 1-405-462463 | 3 | 4 299 541.65 | 2 274 669.70 |
| 1-411-462030 | 2 | 276 316.36 | 83 980.42 |
| 1-411-462578 | 2 | 1 057 790.27 | 194 304.59 |

Efecto neto: `Pagos Ficohsa` queda **L 3 080 693.57 por debajo** de lo real y
`Fondos Nuevos Neto` **L 3 080 693.57 por encima**, sobre un total de L 190 178 306.11 (~1.6 %).

- ¿Es un bug (falta el patrón de consolidación, igual que en los otros cinco) o hay una razón
  de negocio para quedarse con una sola liquidación?
- Si es bug, ¿se corrige en el notebook desde ya, o el notebook debe replicar el
  comportamiento actual para que los números cuadren contra el proceso original durante la
  transición?

Hoy el notebook **replica el comportamiento documentado** (no consolida). Cambiarlo es una
línea: `CONSOLIDAR_PAGO_PTAMO_LPS = True`.

### 3b. El mismo hueco existe en `PAGO_PTAMO_USD` (nodo 94), pero todavía no se ve

Al auditar los seis enganches buscando el mismo patrón, aparece que **son dos los que no
tienen consolidación**, no uno:

| Enganche | Columna | Consolidación |
|---:|---|---|
| 1592 | `VALOR_PAGO_TC_FICOHSA` | GroupBy 1579 |
| 56 | `CHEQUE_CAJA_TERCEROS` | GroupBy 1582 |
| 1596 | `CREDITO_CUENTA_LPS` | GroupBy 1585 |
| 1576 | `PAGO_PTAMO_LPS` | **ninguna** |
| 1569 | `CREDITO_CUENTA_USD` | GroupBy 93 |
| 94 | `PAGO_PTAMO_USD` | **ninguna** |

El nodo 94 no ha causado daño porque el tipo de pago 170 **no tiene ni una liquidación este
mes**. Pero es el mismo defecto latente: en cuanto un préstamo tenga dos liquidaciones de tipo
170, se va a perder una — y esa columna sí entra a `Pagos Ficohsa` (convertida a lempiras con
la tasa 26.4491), así que el error pegaría directo en `Fondos Nuevos Neto`.

Si la respuesta a la pregunta 3 es "hay que consolidar", debería aplicarse **a los dos**.

### 3c. El hueco del nodo 1576 además desactiva la consolidación del nodo 93

Efecto en cascada que conviene tener presente. El GroupBy 93 suma `CREDITO_CUENTA_USD`
agrupando por todas las demás columnas — y entre esas está `PAGO_PTAMO_LPS`.

Cuando el nodo 1576 deja filas duplicadas con distinto `PAGO_PTAMO_LPS`, para el GroupBy 93
esas filas son grupos diferentes y no las une. Se ve en los conteos de la última corrida:

| GroupBy | Entra | Sale | |
|---:|---:|---:|---|
| 1579 | 2 | 1 | consolidó |
| 1582 | 23 | 8 | consolidó |
| 1585 | 228 | 96 | consolidó |
| **93** | **7** | **7** | **no consolidó nada** |

Este mes no tuvo consecuencia porque solo hay 1 liquidación de tipo 202 en total. Pero si un
préstamo llegara a tener duplicados de tipo 3 **y** de tipo 202 a la vez, el nodo 93 tampoco
sumaría los dólares. Arreglar el 1576 arregla esto de paso.

### 3d. Lo que sí quedó limpio

Para no dejar la duda abierta sobre el resto del flujo, se revisaron los 12 joins y las 5
agregaciones:

- **Las llaves de join son únicas donde tienen que serlo.** Los desembolsos depurados traen
  619 filas con 619 `Numero Prestamo` distintos, y la matriz 17 códigos sin repetir. Por eso
  los nodos 41 y 1593 no pueden multiplicar filas.
- **Los cuatro joins del patrón de duplicados** (1598, 1580, 1589, 88) cruzan contra una tabla
  de conteo que es única por construcción: ninguno hace crecer las filas.
- **Solo una agregación depende del orden en todo el flujo**: el `First` del nodo 2049. Las
  otras cuatro usan `Sum`, que da lo mismo en cualquier orden. El riesgo de no
  reproducibilidad está aislado en un solo punto.

---

## 4. Canales excluidos (nodo 25)

El filtro deja pasar `Agencias`, `Banca Mas`, `Fico Auto`, `Proyecto Indura`, `Banca Privada`
y `CAT`. Sobre los 919 desembolsos del mes eso descarta 298:

| Canal descartado | Filas |
|---|---:|
| XXXX | 233 |
| Banca Emprendedor | 51 |
| Pensiones | 9 |
| Banca Hipotecaria | 5 |

- `XXXX` es el grupo más grande y parece un marcador de canal no informado. ¿Qué son esos
  233 desembolsos y es correcto dejarlos fuera?
- `Banca Emprendedor`, `Pensiones` y `Banca Hipotecaria` ¿están fuera a propósito, o son
  canales que nacieron después de que se escribió el filtro? La lista está escrita a mano
  dentro del nodo, así que no se actualiza sola cuando aparece un canal nuevo.
- ¿Conviene invertir el filtro (lista de canales excluidos en vez de incluidos) para que un
  canal nuevo entre por defecto y se vea, en lugar de desaparecer en silencio?

---

## 5. Exclusión de Garantías Bancarias (nodo 26)

Se descartan los 95 préstamos con `Tipo Prestamo I = "Garantias Bancarias"` (quedan 2 después
del filtro de canal). ¿El criterio es que una garantía bancaria no es un desembolso de
fondos y por eso no aplica el concepto de fondos nuevos? Se pregunta para dejarlo escrito,
porque es un filtro sin comentario en el workflow.

---

## 6. Tasa de cambio fija 26.4491 (nodo 95)

`Pago Ptmo Dolares Lps = PAGO_PTAMO_USD * 26.4491`, con la tasa escrita dentro de la fórmula.

- ¿Es una tasa oficial de cierre que alguien actualiza a mano cada mes, o quedó congelada de
  una corrida vieja?
- ¿Debería leerse de una tabla de tasas por fecha, o cruzar contra la tasa del día de
  `FECHA_APERTURA` de cada préstamo?

En el mes analizado no hay ninguna liquidación de tipo 170, así que la tasa no afectó el
resultado — pero en cuanto aparezca una, sí.

Relacionado: `CREDITO_CUENTA_USD` (tipo 202, L 349 925.00 este mes) **no** se convierte a
lempiras en ningún nodo, aunque por el nombre y por el `$` de su descripción está en dólares.
Viaja a la salida en su moneda original, mezclada con columnas en lempiras. ¿Es correcto?

---

## 7. Faltantes: solo tres columnas se rellenan con 0.00

Los nodos 1572, 1567 y 1581 convierten los faltantes en `0.00`, pero solo para las tres
columnas que entran a `Pagos Ficohsa`. Las otras tres llegan al CSV con el valor faltante:

| Columna | Filas sin valor (de 619) |
|---|---:|
| `CHEQUE_CAJA_TERCEROS` | 596 |
| `CREDITO_CUENTA_LPS` | 63 |
| `CREDITO_CUENTA_USD` | 618 |

¿Se quiere que en la salida aparezcan como vacío (que es lo que hace hoy) o como `0.00`,
igual que las otras tres? Importa para quien consuma el reporte en Excel o en Power BI,
porque vacío y cero se suman igual pero se cuentan distinto.

---

## 8. Piso en cero de `Fondos Nuevos Neto` (nodo 2372)

La regla `$Fondos Nuevos Neto$ < 0 => 0.00` implica que se aceptó que a veces los pagos a
Ficohsa superan el monto desembolsado.

En el mes analizado **ningún préstamo cae en ese caso**, así que la regla hoy no hace nada.
Antes de darla por buena:

- ¿Un neto negativo es un error de datos (por ejemplo, liquidaciones de otro préstamo que se
  pegaron por una llave repetida) o un caso real de negocio?
- Si es error, taparlo con 0.00 lo esconde. ¿Se prefiere que el flujo marque esos casos en
  una columna de alerta en vez de aplanarlos?

---

## 9. Ventana de tiempo de la corrida

El workflow no filtra por fecha en ningún nodo: el recorte lo traen ya puestos los dos
archivos de entrada. `base_Liq_desembolsos` cubre del **2026-05-01 al 2026-05-20** y
`desembolsos_mes` trae aperturas de mayo 2026.

Que el corte venga de afuera y no del flujo tiene una consecuencia: el join del nodo 41 cruza
**solo por `CODIGO_LLAVE_PRESTAMO`, sin condición de fecha**. Si algún día el archivo de
liquidaciones llegara con más de un periodo, a cada préstamo se le pegarían también las
liquidaciones de meses anteriores y posteriores, sin que nada lo impida.

- ¿Quién y cómo genera `Base Desembolsos Agencias.csv` y `Base Descripcion Liquidacion
  Desembolsos.csv`? ¿Ambos salen siempre del mismo periodo?
- El corte del 20 de mayo llama la atención: ¿el reporte se corre a mitad de mes, o el archivo
  quedó incompleto en esta copia?
- Si una liquidación de un préstamo del mes llega con retraso (se registra el mes siguiente),
  ¿el reporte se vuelve a correr, o esa liquidación se pierde?
- ¿Conviene que el notebook filtre explícitamente por `FECHA_VALIDA` contra el periodo de la
  corrida, en vez de confiar en que los archivos vengan bien recortados?

---

## ~~10. Nombre del flujo~~ (resuelta, 2026-07-28)

**Confirmado: el flujo es Refinanciamiento.** "Referidos Canales Alternos" es otro flujo
distinto, que se trabajará por separado en su propia carpeta (`flujos/Referidos_Canales_Alternos`).

Todo lo que hay en esta carpeta —lineage, instrucciones, `nb_refinanciamiento.ipynb`— es de
Refinanciamiento y no hay nada que renombrar ni mover.
