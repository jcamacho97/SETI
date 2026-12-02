# Preguntas funcionales — CARGA_LOGROS_BI / rama AGENCIAS

Dudas de negocio acumuladas durante el análisis del workflow. **No se resuelven sobre la marcha**:
se llevan a sesión con funcional.

**Alcance: rama AGENCIAS.** Todos los nodos citados son de esa rama; BANCA MAS queda fuera.

Cada pregunta indica los **nodos KNIME** y, cuando la etiqueta del dibujo no coincide con el
número, **cómo se ve el nodo en el SVG**. Detalle completo en
[Referencia_nodos_SVG_AGENCIAS.md](Referencia_nodos_SVG_AGENCIAS.md).

> **Cómo ubicar un nodo en el SVG.** KNIME escribe una sola etiqueta bajo cada nodo: la anotación
> si la tiene, y si no `Node <id>`. De los 154 nodos de AGENCIAS, **126 se ven como `Node <id>`** y
> **28 llevan anotación**, así que esos 28 no se encuentran buscando el número. Los que llevan
> **dos** almohadillas (`##27`) están *dentro* de un metanodo y no aparecen en el lienzo principal.

Orden por impacto: las tres primeras cambian resultados o bloquean el cierre de una fase.

| # | Tema | Nodos | Cómo se ve en el SVG |
|---|---|---|---|
| 1 | `FECHA_FIN` fuerza el día 31 | `#106` → `##27`, `##32` | *Cambiar fecha medicion* |
| 2 | Desfase de −9 días solo en `FECHA_FIN` | `#106` → `##29`, `##34` | *Cambiar fecha medicion* |
| 3 | 941 filas sin sub-rama que las recoja | `#236` (`##235`), `#112` | `Node 236`, `Node 112` |
| 4 | Terna duplicada en `familia_productos` | `#107` → `#6` | *Familia Productos*, `Node 6` |
| 5 | Prefijos: ¿el join usa el valor limpio? | `#38`, `#400`, `#239`, `#240` | `Node <id>` |
| 7 | `CURRENCYISOCODE` fijo en HNL | `#84` → `#148` | `Node 84`, `Node 148` |
| 6 | Logro y logro parcial idénticos | `#149`, `#150` | `Node 149`, `Node 150` |
| 8 | Mínimo requerido exige `Valor_Considerar_VCP` | `#189` | *Pasivos* (sub-rama) |
| 9 | `PESO` y jefe de agencia | `#429`, `#430` | `Node 429`, `Node 430` |
| 10 | `ROLLUP_TO__C` sin resolver | 8 nodos | `Node <id>` |
| 11 | Sub-ramas con volumen cero | `#154`, `#202` | *TC ADICIONAL*, *Pensiones* |
| 12 | Exclusión `Estrategia_TC = RRVAL` | `#408` | `Node 408` |
| 13 | Vacaciones: el filtro hoy no descarta a nadie | `#431`, `#432` | `Node 431`, `Node 432` |
| 14 | `REQUEST_NUMBER__C` vacío | `#188`, `#193`, `#210`, `#214` | `Node <id>` |
| 15 | Filas vacías en el origen | `#1` → `#108` | *BASE PRODUCTIVIDAD LEYDI*, `Node 108` |

---

## 🔴 Bloqueantes — resolver antes de seguir

### 1. `FECHA_FIN` fuerza el día **31** literal

> **Nodos:** metanodo `FECHAS` **#106** — en el SVG se ve como **`Cambiar fecha medicion`**, no
> como "106" ni como "FECHAS" → dentro está el componente `Mes Anterior #32` → nodos internos
> **##27** (arma la fecha) y **##32** (la parsea). Hay que abrir el metanodo para verlos.

**Qué hace hoy.** `##27` aplica `join(substr($FECHA_CORTE$,0,8),"31")`, es decir concatena el
año-mes con el texto `"31"`.

**Por qué importa.** En abril, junio, septiembre, noviembre y febrero eso produce una fecha que no
existe (`2026-02-31`). El `String to Date_Time ##32` que viene después tiene
`cancel_on_fail = true`, así que el nodo debería fallar. La corrida de referencia que tenemos es
de **agosto**, un mes de 31 días, por eso nunca se vio el problema.

**Pregunta.** ¿El fin del período es siempre el último día del mes? Si es así hay que usar el
último día real, no el 31. ¿O hay algún motivo para que sea literalmente 31?

**Qué cambia.** Si se corrige, el flujo deja de romperse 5 meses al año. Si se replica tal cual,
hay que documentar que solo puede ejecutarse en meses de 31 días.

---

### 2. El desfase de **−9 días** se aplica solo a `FECHA_FIN`, no a `FECHA_INICIO`

> **Nodos:** `FECHAS` **#106** (*Cambiar fecha medicion*) → `Mes Anterior #32` → **##29**
> (shift −9 días, rama de `FECHA_FIN`) y **##34** (shift 0 meses, rama de `FECHA_INICIO`)

**Qué hace hoy.**

| Campo | Cálculo | Nodos internos |
|---|---|---|
| `FECHA_INICIO` | día 01 del mes de la **fecha de corte** | `##35` → `##34` (0 meses) → `##33` → `##37` |
| `FECHA_FIN` | día 31 del mes de (**fecha de corte − 9 días**) | `##30` → `##29` (−9 días) → `##27` → `##38` |

**Por qué importa.** Si el flujo corre dentro de los primeros 9 días de un mes, `FECHA_FIN` cae en
el mes anterior y `FECHA_INICIO` en el mes en curso: **el fin queda antes que el inicio**.
Ejemplo: corriendo el 2026-03-05 → inicio `2026-03-01`, fin `2026-02-31` (que además no existe).

**Un indicio fuerte.** El nodo **##34**, en la rama de `FECHA_INICIO`, es un `Date&Time Shift`
**configurado en 0 meses**: un nodo que existe para desplazar fechas, puesto en cero. Alguien lo
colocó ahí con una intención y quedó neutralizado. Si `FECHA_INICIO` debía moverse al mes
anterior, ese es el nodo a corregir.

**Pregunta.** ¿La intención es que ambas fechas sigan el mismo mes de referencia? ¿El −9 días
existe para que una corrida a principios de mes reporte el mes anterior? Si es así, ¿el `##34`
debería estar en −1 mes?

Detalle completo del metanodo en [Metanodo_FECHAS.md](Metanodo_FECHAS.md).

---

### 3. 941 filas no llegan a la salida y nadie las recoge

> **Nodos:** `Filtros Temp` **#236** (`Node 236`), filtro interno **##235** · bifurcación **#112**
> (`Node 112`) · los 8 filtros de familia

**Qué pasa.** Con el extracto actual, de las 8.463 filas del punto de bifurcación **#112**:

| Family | Filas | Sub-rama que la recoge | En el SVG |
|---|---|---|---|
| Cuentas de Ahorro y Cheques | 4.328 | `#185` | *Pasivos* |
| Seguros | 1.939 | `#215` | *Seguros* |
| Tarjetas de Crédito | 365 | `#23` | `Node 23` |
| Financiamientos | 330 | `#172` | *Financiamientos* |
| Débitos Automáticos | 277 | `#68` | `Node 68` |
| Préstamos | 204 | `#198` | *Préstamos* |
| Certificados de Depósito | 41 | `#185` | *Pasivos* |
| Fondos de Pensión | 38 | `#202` | *Pensiones* |
| **Cliente Nuevo Bca +** | **936** | **ninguna** | — |
| **(sin Family)** | **5** | **ninguna** | — |

**Por qué pasa.** El filtro **##235** dentro de `Filtros Temp` descarta
`PRODUCTO IN ("Cliente Digital","Cliente Nuevo Bca +","Cuenta Referida")`, pero actúa sobre
**`PRODUCTO`**, no sobre `Family`. El catálogo `familia_productos` mapea
`PRODUCTO = "Cliente Nuevo"` — que el filtro **no** excluye — a `Family = "Cliente Nuevo Bca +"`.
Esas filas pasan el filtro, obtienen una familia que ninguna de las 8 sub-ramas captura, y se
pierden sin dejar rastro.

**Pregunta.** ¿Esas 936 filas deben descartarse (y entonces el filtro debería ser por `Family`, o
incluir también `"Cliente Nuevo"`), o falta una sub-rama que las procese?

**Qué cambia.** Es el 11 % de las filas que llegan a la bifurcación.

---

## 🟠 Reglas que conviene confirmar

### 4. El catálogo `familia_productos` tiene una terna duplicada

> **Nodos:** fuente **#107** (*Familia Productos*) → join **#6**

La combinación `TARJETA DE CRÉDITO | PRIMERA CUENTA | (vacío)` aparece **dos veces** en el
catálogo, con el mismo `Family` y el mismo `Tipo`.

El join **#6** no deduplica, así que la fila de la base que cruza esa terna **se duplica**: la
salida de la fase pasa de 8.462 a **8.463 filas**. Esa fila va a contarse dos veces como logro en
la sub-rama de Tarjetas de Crédito.

**Pregunta.** ¿Es un error de captura del catálogo? Si lo es, basta con borrar la fila repetida.
Hoy el notebook lo reproduce tal cual para no desviarse del KNIME.

---

### 5. Tres `String Manipulation` que limpian prefijos: ¿el join debe usar el valor limpio?

> **Nodos:** **#38** (`ExternalId`, quita `TAD`), **#400** y **#239** (`Etapa de Gestión`, quitan
> `EG-`), **#240** (`Numero cuenta`, antepone `00000`)

Los cuatro tienen `append_column=true` apuntando a su propia columna. Los conteos del `.knwf`
confirman que **reemplazan en sitio**: #38 entra con 32 columnas y sale con 32, #400 con 91 y 91,
#239 y #240 con 95 y 95.

Es decir, los joins y reglas que vienen después usan el valor **ya limpio**: #159 cruza contra el
`ExternalId` sin `TAD`, y #401 lee la `Etapa de Gestión` sin `EG-`.

**Pregunta.** ¿Es el comportamiento buscado? Si los prefijos `TAD` y `EG-` deben conservarse para
el cruce, estos nodos estarían de más y los joins darían distinto.

---

### 6. `CURRENCYISOCODE` se fija en `"HNL"` siempre

> **Nodos:** **#84** (normaliza `MONEDA`) → **#148** (fija `CURRENCYISOCODE`)

El nodo **#84** normaliza `MONEDA` a USD / EUR / HNL con ocho reglas, y **acto seguido** el nodo
**#148** escribe `"HNL"` en `CURRENCYISOCODE` para toda fila con `FECHA_APERTURA`, ignorando esa
normalización. La salida real lo confirma: HNL en el 100 % de las 5.773 filas.

**Pregunta.** ¿Los logros se reportan siempre en lempiras? Si es así, ¿para qué sirve la
normalización de `MONEDA`? ¿Hay que convertir los montos en dólares a lempiras antes de sumar, o
ya vienen convertidos en `Valor_Considerar_VCP`?

---

### 7. `ATTAINMENT_AMOUNT__C` y `MONTO_LOGRO_PARCIAL__C` se calculan idénticos

> **Nodos:** **#149** (`ATTAINMENT_AMOUNT__C`) y **#150** (`MONTO_LOGRO_PARCIAL__C`)

Los dos nodos aplican **exactamente la misma regla** sobre la misma lista de 9 productos, ambos
devolviendo `Valor_Considerar_VCP`. En AGENCIAS nada los diferencia después: los dos campos salen
con el mismo valor en toda la rama.

**Pregunta.** ¿El "logro parcial" debería tener un cálculo propio, o es correcto que en Agencias
sea igual al logro total?

---

### 8. El mínimo requerido exige además `Valor_Considerar_VCP > ""`

> **Nodos:** **#189**, en la sub-rama de Certificados de Depósito y Cuentas de Ahorro/Cheques
> (en el SVG esa sub-rama lleva la anotación *Pasivos*)

La condición completa es
`Validacion Minimo Requerido = "Cumple Minimo Requerido" AND Valor_Considerar_VCP > ""`.

Es el único filtro de familia que agrega una condición sobre el valor además del cumplimiento del
mínimo, y afecta a la sub-rama con más volumen (4.369 filas entre las dos familias).

**Pregunta.** ¿La segunda condición es deliberada? Una fila que cumple el mínimo pero llega sin
`Valor_Considerar_VCP` se descarta acá y no cuenta como logro.

---

### 9. Interpretación de `PESO` y cálculo del jefe de agencia

> **Nodos:** join **#428** → sorter **#429** → GroupBy **#430** → renombrado **#96**

El flujo ordena por `PESO` **ascendente** (**#429**) y toma el primero de cada agencia como jefe
(**#430**), que luego se renombra a `CODIGO_JEFE_AGN` (**#96**). Eso asume que **menor peso =
mayor jerarquía**.

**Medido en la Fase 2.** El catálogo `peso_puesto` solo tiene 4 puestos y el join **#428** es
INNER: de las **1.560 filas del maestro solo sobreviven 205**. El otro 87 % de los colaboradores
no participa del cálculo de jerarquía. Aun así salen las 112 agencias esperadas.

**Preguntas.**
1. ¿Es correcta la lectura de que menor `PESO` = mayor jerarquía?
2. ¿El catálogo debería cubrir más puestos, o 4 es lo correcto porque solo esos pueden ser jefe
   de agencia?

**Sobre el `Mean` de `CODIGODELJEFEINMEDIATO`:** ya no hace falta preguntarlo. El GroupBy **#430**
lo promedia, pero el Column Filter **#97** lo descarta enseguida y nunca llega a la salida. Es
cálculo muerto. El `CODIGO DEL JEFE INMEDIATO` que usa el `ROLLUP_TO__C` viene de la base, no del
maestro. No se replicó en el notebook.

---

### 10. `ROLLUP_TO__C` sin resolver

> **Nodos:** la misma regla se repite en **8 nodos**, uno por sub-rama:
> `#151`, `#163`, `#169`, `#178`, `#182`, `#197`, `#203`, `#217`

La regla es: si `COD_AGENCIA = COD_AGENCIA_MAESTRO` → `CODIGO DEL JEFE INMEDIATO`; si no →
`CODIGO_JEFE_AGN`. En la salida real quedaron **3 filas de 5.773 con `ROLLUP_TO__C` nulo**.

**Medido en la Fase 2.** Tras el join **#95**, **31 filas quedan sin `CODIGO_JEFE_AGN`**: su
`COD_AGENCIA` no está entre las 112 agencias del maestro. Esas son las candidatas a terminar con
el `ROLLUP_TO__C` sin resolver.

**Preguntas.**
1. ¿Qué debe pasar cuando ninguna de las dos vías resuelve? ¿Se descarta la fila, se asigna un
   responsable por defecto, se reporta como excepción?
2. ¿Por qué hay agencias en la base de productividad que no están en el maestro?

> Si funcional cambia este criterio, hay **8 nodos** que tocar en esta rama.

---

## 🟡 Contexto que ayudaría a validar

### 11. Sub-ramas con volumen cero o muy bajo

> **Nodos:** TC Adicional **#154** (*TC ADICIONAL*) → `#155` · Fondos de Pensión **#202**
> (*Pensiones*) → `#209`

| Sub-rama | Corrida `.knwf` | Extracto actual |
|---|---|---|
| Tarjetas de Crédito Adicional | 0 filas | **0 filas** |
| Fondos de Pensión | 0 filas | 38 filas |
| Certificados de Depósito | — | 41 filas |

**Pregunta.** ¿Es normal que Tarjetas de Crédito Adicional no tenga movimientos? Si nunca tiene,
no podemos validar esa sub-rama (12 nodos) contra ningún dato real. ¿Existe algún período con
movimiento que se pueda usar de prueba?

---

**Y hay un defecto confirmado en esa sub-rama.** El `Column Filter` **#160** lista
`FECHA_FIN`, `FECHA_CORTE` y `FECHA_INICIO`, que el **#412** ya había renombrado a
`END_DATE__C`, `LAST_REPORT_DATE__C` y `START_DATE__C`, y **no lista los nombres nuevos**.
KNIME ignora los que no existen y descarta los que no están en la lista, así que la rama
**pierde las tres fechas**.

Se ve en los conteos de la corrida: `#155` sale con **13 columnas**, mientras las otras siete
ramas salen con 16. Los otros filtros (`#144`, `#216`, `#176`, `#167`, `#195`, `#180`, `#212`)
listan los dos juegos de nombres y por eso conservan las fechas.

**Consecuencia.** El día que esta rama tenga movimientos, esos logros llegan a Salesforce **sin
período**: `START_DATE__C`, `END_DATE__C` y `LAST_REPORT_DATE__C` en blanco. Como hasta ahora
siempre dio 0 filas, nunca se notó.

**Pregunta.** ¿Se corrige el `#160` para que liste los nombres nuevos? En el notebook se
reproduce el comportamiento actual: las tres columnas se rellenan con nulo para no romper el
esquema de salida.

---

### 12. Exclusión por `Estrategia_TC = "RRVAL"`

> **Nodos:** **#408**

El nodo descarta esas filas. En el extracto actual son **solo 3**.

**Pregunta.** ¿Qué es RRVAL y por qué no debe contar como logro?

---

### 13. Exclusión de colaboradores de vacaciones (hoy no excluye a nadie)

> **Nodos:** **#431** (marca `Excluir`) → **#432** (filtra)

Se detecta con `COMENTARIO LIKE "*Vacaciones*"` sobre un campo de **texto libre** del maestro.
El `LIKE` de KNIME distingue mayúsculas.

**Con el extracto actual el filtro no descarta a nadie:** no hay ningún `Vacaciones` con V
mayúscula en las 1.560 filas del maestro. Y las 53 que sí mencionan vacaciones dicen
**`Ausencia de vacaciones`**, o sea justo lo contrario.

**Dos preguntas.**
1. ¿Debería estar excluyendo a alguien? Hoy el nodo no hace nada.
2. Si alguien escribe `Ausencia de Vacaciones` con V mayúscula, el filtro lo excluye **por error**,
   porque busca la palabra dentro del texto sin mirar lo que dice alrededor.

¿Existe un campo estructurado de estado del colaborador que convenga usar en su lugar?

---

### 14. `REQUEST_NUMBER__C` se vacía deliberadamente

> **Nodos:** regla `$COD_PRODUCTO$ > "" => ""` en `#188`, `#193`, `#210`, `#214`

Esos cuatro nodos dejan el campo en blanco. Las otras cuatro sub-ramas sí lo llenan, tomándolo de
otra columna: Financiamientos y Débitos Automáticos lo sacan de `Gestión: Número de Gestión`
(renombrado en `#177` / `#166`), Tarjetas de Crédito de `COD_PRODUCTO` (`#145`) y TC Adicional de
`Etapa de Gestión` (`#158`).

En la salida real está vacío en **4.743 de 5.773 filas**.

**Pregunta.** ¿Salesforce espera ese campo vacío en la mayoría de los registros, o debería llevar
siempre el número de gestión?

---

### 15. Filas vacías en el origen

> **Nodos:** lectura **#1** (*BASE PRODUCTIVIDAD LEYDI*) → filtro **#108**

`Base_productividad.csv` trae 47.002 filas, pero **solo 13.207 tienen contenido**: las otras
33.795 son líneas de puras comas. El filtro de `FECHA_APERTURA` las elimina.

**Pregunta.** ¿Es esperado que el sistema origen genere ese relleno? Conviene saberlo antes de
automatizar, porque afecta el tamaño de la tabla en el lakehouse.
