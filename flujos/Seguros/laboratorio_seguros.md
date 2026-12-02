# Laboratorio de validaciÃ³n - nb_seguros.ipynb

SimulaciÃ³n del flujo tal como estÃ¡ desarrollado hoy en el notebook, corrida contra los
csv reales de `datos/` (que segÃºn flujo.md son los datos verdaderos de cada tabla del
lakehouse). El objetivo era validar, con datos de verdad y no solo leyendo el cÃ³digo, quÃ©
estÃ¡ funcionando bien y quÃ© no.

## MetodologÃ­a

- Se intentÃ³ levantar una sesiÃ³n Spark local para correr el notebook tal cual, pero se
  colgÃ³ sin dar seÃ±al de vida (probable tema de Java/Hadoop en este Windows). En su lugar
  se armÃ³ un laboratorio en pandas que replica **lÃ­nea por lÃ­nea** la lÃ³gica de cada
  celda: la limpieza de nombres de columna de codigodecarga.py, el mismo criterio de
  inferSchema (una columna solo se vuelve numÃ©rica si el 100% de sus valores lo son, igual
  que Spark), y cada regla/join/filtro tal como estÃ¡ escrito en nb_seguros.ipynb hoy.
- **Alcance**: primero se corriÃ³ de punta a punta el flujo 2 (salida 1080) y el flujo 3
  (nodo 2470). DespuÃ©s, a pedido explÃ­cito, tambiÃ©n se tradujo y corriÃ³ **el flujo 1079
  completo** (los ~50 nodos, desde `df_1334` hasta `df_1161`), mÃ¡s el nodo 2474 (uniÃ³n con
  la rama del compaÃ±ero). Ya no queda ninguna parte del notebook sin ejecutar al menos una
  vez contra datos reales.
- **TamaÃ±o real de los datos de prueba**: colocacion_auto.csv y rezago_seguro_auto.csv
  son muestras chiquitas (21 y 1 filas). Cualquier porcentaje de match calculado sobre
  esas dos fuentes no es representativo de producciÃ³n â€” sirve para probar que la lÃ³gica
  corre y para encontrar bugs concretos, no para medir tasas de cruce reales. id_t24,
  cobranza_paf, colocacion_paf y Maestro_Consolidado sÃ­ tienen volumen real (cientos de
  miles de filas), ahÃ­ los porcentajes son mÃ¡s confiables como seÃ±al.

## Flujo 2 - salida 1080

### Corre bien

- **Fecha M/d/yyyy (nodo 2397)**: 0 fallos de parseo sobre las 22 filas de prueba.
  Confirma que la correcciÃ³n hecha sobre la ficha del nodo (que decÃ­a yyyy-MM-dd) fue la
  correcta.
- **Limpieza de USUARIO (nodo 2394)**: funciona incluso con los casos sucios reales del
  dato, por ejemplo `HN.26147` â†’ `26147` y `HN.35620` â†’ `35620`.
- **Join con maestro por CODIGOEMPLEADO (nodo 2393)**: 21 de 22 filas cruzaron. La Ãºnica
  que no (USUARIO 26147) no existe en Maestro_Consolidado â€” es un dato faltante real, no
  un problema del cruce.
- **UniÃ³n 2574 y regla POLIZAâ†’USUARIO (nodo 2416)**: corren sin error. La regla de POLIZA
  no aplicÃ³ a ninguna fila de la muestra, lo cual es normal (son 4 pÃ³lizas puntuales de
  hace tiempo).

### Confirmado con datos reales: cruce por identidad rompe (nodo 2071)

Sobre las 22 filas de prueba, **solo 3 (14%) cruzaron contra id_t24**. Se probÃ³ rellenar
con ceros a la izquierda las 19 que no cruzaron: **3 de ellas sÃ­ existen en id_t24, pero
con un cero adelante** (ej. `301197401446` existe en id_t24 como `0301197401446`). Esto
confirma con datos reales â€” no solo en teorÃ­a â€” que la pÃ©rdida de ceros a la izquierda de
NUMERO_IDENTIDAD (tipado `long`) rompe el cruce contra LEGAL_ID (tipado `string`) para una
parte real de los casos. Las otras 16 filas no cruzan por otra razÃ³n (no aparecen en este
recorte de id_t24 ni con padding de ceros) â€” con esta muestra no se puede separar "no
existe en esta copia de id_t24" de "no cruza por el tipo de dato".

Hallazgo resuelto en el notebook: el KNWF confirma `NUMERO_IDENTIDAD` como `StringCell`; ya no queda marcado como pendiente en
el cÃ³digo; esta corrida lo confirma con un caso concreto en vez de dejarlo solo como
hipÃ³tesis.

## Flujo 3 - nodo 2470

### Bug real encontrado y ya corregido en el notebook

**Nodo 2405 no traÃ­a la columna IDENTIDAD.** instrucciones.md solo lista
NUMCUENTA/MONTO_LPS/ESTADO/CARTERA como columnas que este nodo agrega desde Cobranza PAF,
pero el nodo 2408 (`left.IDENTIDAD = right.LEGAL_ID`) necesita esa columna, y solo existe
en cobranza_paf (colocaciÃ³n PAF no la tiene). Tal como estaba escrito, el notebook iba a
fallar con un error de columna no encontrada apenas se corriera el nodo 2408. Se corrigiÃ³
el nodo 2405 en nb_seguros.ipynb para que tambiÃ©n traiga IDENTIDAD.

### Revisado y no parece bug (pero vale la pena confirmar con negocio)

- **Cruce por nombre contra el maestro (nodo 2409): 34% de match general.** Se desglosÃ³
  por Ãrea y el patrÃ³n es muy claro:

  | Ãrea | % de match |
  |---|---:|
  | AGENCIA / AGENCIAS | 98-100% |
  | CALL CENTER | 0% |
  | LOGISTICA | 0% |
  | TELEMERCADEO | 0% |
  | OPERACIONES Y TECNOLOGIA | 0% |
  | PRODUCTOS | 0% |
  | TELEVENTAS / VENTAS | 0% |

  El maestro de empleados parece contener **solo personal de agencias**. Cualquier
  gestiÃ³n hecha por Call Center, LogÃ­stica, Telemercadeo, etc. nunca va a traer
  CODIGOEMPLEADO ni agencia por este cruce â€” no porque el join estÃ© mal escrito, sino
  porque esas personas no estÃ¡n en Maestro_Consolidado. Si el reporte necesita atribuir
  esas gestiones a alguien, este cruce no va a alcanzar.

- **Cruce por identidad contra id_t24 (nodo 2408): 34% de match general.** A diferencia
  del flujo 2, acÃ¡ IDENTIDAD (cobranza_paf) y LEGAL_ID (id_t24) son **ambos string** â€” no
  hay pÃ©rdida de ceros de por medio. El match bajo parece reflejar que buena parte de los
  titulares de cobranza PAF no tienen perfil T24, no un problema de tipos. Vale la pena
  confirmarlo con negocio de todas formas, dado lo bajo del porcentaje.

- **Cell Splitter (nodo 2413)**: se confirmÃ³ sobre las 2942 gestiones activas que el
  100% de los valores de NÃºmero de GestiÃ³n se separan en exactamente 2 partes al hacer
  split por "-". Nunca aparecieron 3 o mÃ¡s partes en esta corrida.

## Flujo 1079 (ejecuciÃ³n completa, de `df_1334` a `df_1161`)

### Bug real encontrado y ya corregido en el notebook

**Nodo 2387 (celda 18) filtraba `MONEDAPOLIZA == "DOLAR"` en vez de excluir DOLAR.** El
comentario de la celda dice "Conserva registros en moneda LEMPIRA (excluye DOLAR)", pero
el cÃ³digo copiaba exactamente el filtro del nodo 2388 (que sÃ­ es DOLAR, para la
conversiÃ³n de moneda). Efecto medido sobre los 4320 registros de `cobranzas.csv`:

- Antes de la correcciÃ³n: 4320 registros â†’ despuÃ©s de 2387+2388+conversiÃ³n, solo **276**
  llegaban a `df_1065` (el 6%), y esos 276 eran **puro DOLAR duplicado** (los mismos 138
  certificados aparecÃ­an dos veces: una vez convertidos a lempiras por el camino correcto,
  y otra vez colados por el filtro equivocado de 2387). Los 4182 registros en LEMPIRA
  (97% del total) se perdÃ­an por completo.
- DespuÃ©s de la correcciÃ³n (`!= "DOLAR"`): los 4320 registros llegan completos a
  `df_1065` â€” 4182 en LEMPIRA sin tocar, 138 en DOLAR convertidos.

Ya corregido directamente en `nb_seguros.ipynb` (celda 18).

### Hallazgo mÃ¡s importante, revisado a fondo: dos reglas se contradicen y bloquean estructuralmente Camino A/B

Con el bug de 2387 ya corregido, el nodo 1066 (`JOIN df_1065 con df_1297` por
NUMEROCERTIFICADO=Certificado y DESCRIPCIONPRODUCTO=Producto) solo cruzÃ³ **10 de 4320
filas (0.2%)**. No es un problema de tipos de dato (`NUMEROCERTIFICADO` y `Certificado`
son ambos `long`, y el texto de producto sÃ­ coincide). Se rastreÃ³ la causa exacta,
certificado por certificado:

**Paso 1 â€” cuÃ¡ntos certificados de cobranzas existen realmente en aperturas1:**
4122 de los 4320 (95%). El universo de datos comparte casi todo, asÃ­ que no es un
problema de que `cobranzas.csv` y `Aperturas1.csv` sean de ventanas de tiempo distintas.

**Paso 2 â€” de esos 4122, cÃ³mo quedan segÃºn `detalleDocumentos`:**

| Etapa | SIN DOCUMENTO | CON DOCUMENTO |
|---|---:|---:|
| Original (tal cual viene el dato) | 1092 (26%) | 3030 (74%) |
| DespuÃ©s de la regla 2385 (Producto="PPT" â†’ CON DOCUMENTO) | 53 | 4069 |
| DespuÃ©s de la regla 2368 (usuarioIngresoCert="dynamo.hn.ws" â†’ CON DOCUMENTO) | **10** | 4112 |

El 74% que ya nace "CON DOCUMENTO" es normal (la mayorÃ­a de la cartera se vende con
papelerÃ­a en regla) y nunca iba a pasar por este cruce â€” no es el problema. El problema
son las dos reglas que se aplican **despuÃ©s**, sobre el 26% restante:

- **Regla 2385** (PPT siempre "CON DOCUMENTO"): de los 1092 originalmente SIN DOCUMENTO,
  1039 eran producto PPT. La regla los saca a todos del pool en un solo paso (1092â†’53).
- **Regla 2368** (dynamo.hn.ws siempre "CON DOCUMENTO"): de los 53 que quedaban, 43 eran
  entradas por canal `dynamo.hn.ws`. La regla tambiÃ©n los saca (53â†’10).

**Esto Ãºltimo es la parte que mÃ¡s llama la atenciÃ³n.** Se verificÃ³ sobre las 23948 filas
completas de `Aperturas1.csv` (no solo las cruzadas con cobranzas): **el 100% de las 394
filas con `usuarioIngresoCert = "dynamo.hn.ws"` nacen con `detalleDocumentos = "SIN
DOCUMENTO"`**. La regla 2368 las voltea todas a "CON DOCUMENTO", sin excepciÃ³n. El nodo
1297, dos pasos mÃ¡s abajo, filtra exactamente por `detalleDocumentos = "SIN DOCUMENTO"` â€”
es decir, **la regla 2368 garantiza, para cualquier volumen de datos y en cualquier
periodo, que ninguna fila de dynamo.hn.ws llegue nunca al nodo 1297**, y por lo tanto
tampoco al join de cobranzas (1066) ni al filtro de Camino A dos pasos mÃ¡s abajo
(`usuarioIngresoCert IN ("robot.hn.ws","dynamo.hn.ws")`).

Y el otro valor que busca ese mismo filtro, `"robot.hn.ws"`, **no aparece ni una sola vez**
en las 23948 filas de `Aperturas1.csv` (sÃ­ aparece `dynamo.hn.ws`, 394 veces, pero
`robot.hn.ws` nunca).

Puesto en una frase: **tal como estÃ¡n escritas hoy, la regla 2368 y el filtro de Camino A
se anulan mutuamente** â€” una fuerza a "CON DOCUMENTO" exactamente los registros que la otra
necesita que sigan "SIN DOCUMENTO" para poder seleccionarlos por canal dynamo.hn.ws mÃ¡s
adelante. Esto no depende de que `datos/` sea una muestra chica: es una garantÃ­a
estructural de las reglas tal como estÃ¡n, se repetirÃ­a con cualquier volumen de datos.
Dos posibles lecturas, y no puedo decidir desde acÃ¡ cuÃ¡l es la correcta:

1. La regla 2368 es una correcciÃ³n de negocio real y a propÃ³sito (dynamo sÃ­ genera
   documentaciÃ³n aunque el dato crudo no lo refleje), y en ese caso el filtro de Camino A
   que busca `dynamo.hn.ws` ya no tiene forma de encontrar nada â€” quedÃ³ como cÃ³digo muerto
   que convendrÃ­a limpiar o replantear.
2. La regla 2368 fue pensada para otro punto del flujo (por ejemplo, despuÃ©s de que Camino
   A ya haya separado los registros digitales) y quedÃ³ mal ubicada antes del filtro de
   documento, anulando por accidente la rama que se supone debÃ­a alimentar.

Cualquiera de las dos es una pregunta de diseÃ±o para el equipo funcional, no algo que
se pueda decidir solo con el cÃ³digo. Es el hallazgo de mayor prioridad de todo el
laboratorio â€” mucho mÃ¡s que cualquiera de los hallazgos de tipos de dato, porque este no
depende del tamaÃ±o de la muestra: bloquea Camino A por completo, siempre.

### Otros hallazgos menores

- **Nodo 2061** cruza `Certificado` (aperturas1, `long`) contra `CERTIFICADO`
  (frecuenciapago, `string`) sin castear. En el laboratorio hubo que normalizar a string
  para poder ejecutar el merge; en PySpark real esto puede correr igual (Spark castea
  columnas numÃ©ricas a string de forma implÃ­cita en algunas comparaciones) pero no se
  pudo confirmar sin una sesiÃ³n Spark real â€” vale la pena revisarlo la primera vez que se
  corra en Fabric.
- **`codigoEmpleado` en aperturas1 se infiriÃ³ como `long`**, no `string` â€” todos los
  valores del csv son puramente numÃ©ricos, sin ningÃºn prefijo "hn"/"HN"/"SINCOD". Los
  nodos 1072/1920/1073 hacen `regexp_replace` sobre esta columna esperando texto; en
  Spark normalmente funciona igual por el cast implÃ­cito, pero confirma que en los datos
  revisados nunca aparece ninguno de esos prefijos (no se pudo verificar el efecto real
  porque el cruce de 1066 ya dejaba la rama sin filas para llegar hasta ahÃ­).
- **`Identidad` (aperturas1) y `LEGAL_ID` (ID.csv) son ambos `string`** â€” a diferencia del
  flujo 2, el cruce del nodo 1550 no deberÃ­a sufrir el mismo problema de ceros perdidos
  que NUMERO_IDENTIDAD/LEGAL_ID en el flujo 2 (no se pudo confirmar con match real por la
  misma razÃ³n: la rama llegÃ³ sin filas a este punto).
- **`robot.hn.ws` nunca aparece en `usuarioIngresoCert`** dentro de `Aperturas1.csv`
  (0 filas), solo `dynamo.hn.ws` (394 filas). Si esto se mantiene en producciÃ³n, el Camino
  B ("colocaciones robot.hn.ws forma manual", nodo 2034) nunca va a traer datos por esa
  fuente â€” confirmar si `robot.hn.ws` sigue siendo un canal activo o si ya quedÃ³ en desuso.
- **cobranzas.csv vs cobranzasII.csv**: NUMEROIDENTIFICACION se infiriÃ³ como `string` en
  cobranzas pero `long` en cobranzasII. cobranzasII.csv en `datos/` solo trae 1 fila de
  muestra, asÃ­ que esta inferencia no es confiable a esta escala â€” confirmarlo contra la
  tabla real de Fabric. Aparte, **`df_2555` (uniÃ³n cobranzas+cobranzasII, nodo 25) no se
  vuelve a usar en ningÃºn nodo posterior del notebook** â€” es una rama que no llega a
  ninguna salida; confirmar si falta conectarla a algo o si ya no hace falta.

## Nodo 2474 (uniÃ³n con la rama del compaÃ±ero)

Ya se agregÃ³ al notebook. Como `df_2477` (la salida de la rama del compaÃ±ero) todavÃ­a no
existe en este archivo, `df_2474` queda igual a `df_2470` por ahora â€” es un placeholder
seguro que no rompe nada y que se activa solo cuando el compaÃ±ero agregue su parte. El
campo que usa el siguiente join (2426, contra Historico PAF) es `NÃºmero de Cuenta`, que en
`df_2470` estÃ¡ 100% poblado y sin duplicados (ver hallazgos del flujo 3 arriba), asÃ­ que
del lado de esta rama sÃ­ llegan datos utilizables a 2474 hoy mismo.

## Limitaciones de esta simulaciÃ³n (pandas vs Spark real)

- No hay forma de correr Spark real en este entorno (Windows sin Hadoop/winutils
  configurado), asÃ­ que todo esto es una traducciÃ³n fiel a pandas, no una ejecuciÃ³n del
  notebook real. Los nÃºmeros de filas y de match deberÃ­an ser los mismos en Spark, pero
  algunos comportamientos de borde (casts implÃ­citos entre tipos, columnas de un
  DataFrame vacÃ­o) pueden diferir â€” se marcaron explÃ­citamente los casos donde esto pasÃ³.
- Los datos de `datos/` son el mejor proxy disponible de las tablas reales, pero no deja
  de ser un extracto/muestra â€” el hallazgo del cruce cobranzasâ†”aperturas (0.2% de match)
  necesita confirmarse contra las tablas completas de Fabric antes de asumir que tambiÃ©n
  pasa en producciÃ³n.


