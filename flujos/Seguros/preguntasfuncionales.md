# Preguntas funcionales

Preguntas para resolver en la sesiÃ³n con el equipo funcional. Ordenadas de mayor a menor
impacto dentro de cada flujo.

## Flujo 2 - salida 1080

## ~~1. Destino real de la salida 1080~~ (RESUELTO)

El nodo 1080 (XLS Sheet Appender) en KNIME escribÃ­a directo a:

```
C:\Users\lflores\Desktop\Rutas2020\Salidas\Seguros_Varios_(3).xlsx  (hoja AUTO)
```

Esa ruta es del equipo de una persona, no existe en Fabric.

**RESUELTO (2026-09-17):** el usuario confirmÃ³ el destino como tabla Delta:
`lh_canales_productividadAgencia_gold.RE_VPLUS_THU_T.salida_seguros_auto` (llave `POLIZA`,
upsert via `MERGE`). Misma resoluciÃ³n aplica a las salidas de PAF y SEGUROS_INXU y a
`historico_paf` -- ver pregunta 13 y `pendientestecnicos.md`.

## 2. UniÃ³n ColocaciÃ³n Auto + Rezago Seguro Auto (nodo 2574)

El diagrama (seguros.svg) muestra el nodo 2574 como el nodo que alimenta directamente
toda la cadena 2416 â†’ ... â†’ 1080, uniendo colocaciÃ³n auto y rezago seguro auto. No hay
ficha de reglas para este nodo en instrucciones.md mÃ¡s allÃ¡ de lo que se ve en el dibujo.

- Â¿Es una uniÃ³n simple (mismo esquema, sin deduplicar), o falta alguna regla adicional?
- ColocaciÃ³n y rezago quedan indistinguibles en el resultado final una vez unidas.
  Â¿Se necesita una columna de origen (ej. "Colocacion" / "Rezago") en la salida, o no importa
  para este reporte?

## 3. Cruce por identidad (nodo 2071, NUMERO_IDENTIDAD = LEGAL_ID)

Este es el hallazgo mÃ¡s delicado a nivel de datos.

- En el `Seguros.knwf`, los File Reader #2067 (`Colocacion Auto`) y #2573 (`Rezago Seguro Auto`) tipan `NUMERO_IDENTIDAD` como **StringCell**.
- `LEGAL_ID` en id_t24 tambiÃ©n estÃ¡ tipado como **string** y conserva ceros a la izquierda.
- Si las tablas Fabric `colocacion_auto` / `rezago_seguro_auto` muestran `NUMERO_IDENTIDAD` como `long`, la pÃ©rdida de ceros ocurre en la ingesta previa al notebook.

ConclusiÃ³n: no se debe rellenar con ceros ni castear a nÃºmero; hay que conservar `NUMERO_IDENTIDAD` como texto desde la fuente para que el nodo 2071 cruce `trim(NUMERO_IDENTIDAD) = trim(LEGAL_ID)`.

El mismo cruce (identidad contra LEGAL_ID de id_t24) se repite en el flujo 3, nodo 2408
(IDENTIDAD de cobranza_paf), asÃ­ que la respuesta aplica para los dos flujos.

Nota: se releyÃ³ instrucciones.md completo (creciÃ³ a 1370 lÃ­neas) buscando especÃ­ficamente
el tipo de columna de LEGAL_ID, sin resultado â€” los File Reader de "ID"/"ID T24" (nodos
1340 y 2068, ambos apuntando al mismo archivo ID.csv segÃºn la ficha, otra cosa rara para
confirmar) solo listan nombres de columna, no tipos. El Ãºnico nodo con tipos explÃ­citos es
el XLS Reader de Maestro Empleados. Esta pregunta sigue sin poder resolverse solo con la
documentaciÃ³n disponible.

## 4. Regla de GÃ©nero (nodo 2398) y valor "?"

La regla documentada es:

```
GENDER = 1 -> Masculino
GENDER = 2 -> Femenino
TRUE       -> No Aplica
```

En los datos reales de id_t24, GENDER no solo trae 1 y 2: tambiÃ©n aparece "?" (dato
faltante/no informado). Con la regla tal cual, "?" tambiÃ©n cae en "No Aplica", igual que
cualquier otro valor no reconocido. Â¿Es el comportamiento esperado, o un GENDER "?"
deberÃ­a tratarse distinto (excluir el registro, dejarlo en blanco, marcarlo aparte)?

## 5. Limpieza de VENDEDOR en rezago_seguro_auto

ColocaciÃ³n auto ya traÃ­a nombres de vendedor con espacios no separables y acentos rotos
(ej. "CHRISTIAN ALEXANDER PEREIRA NUÃ‘EZ" con caracteres raros entre palabras), y el
notebook ya tenÃ­a una limpieza para eso. Rezago seguro auto comparte exactamente el
mismo campo y termina en la misma columna de salida (NOMBRE_COLABORADOR), asÃ­ que se le
aplicÃ³ la misma limpieza para que ambas fuentes salgan parejas.

Â¿Se confirma que este criterio de limpieza (quitar cualquier carÃ¡cter que no sea letra,
nÃºmero, espacio o vocal acentuada) es el correcto para VENDEDOR en ambas fuentes?

## 6. USUARIO con formato irregular

En colocaciÃ³n auto aparecen valores como `HN.26147` en vez de `HN26147` (con un punto de
por medio). El notebook ya limpia esto dejando solo dÃ­gitos antes de cruzar contra
CODIGOEMPLEADO, asÃ­ que el cruce igual funciona. La pregunta es si estos registros con
formato irregular deberÃ­an quedar marcados o reportados aparte para revisiÃ³n, en vez de
limpiarse en silencio.

## 7. Formato de fecha de INICIO_ENDOSO / FECHA_APERTURA (nodo 2397)

La ficha del nodo 2397 dice que la fecha viene en formato `yyyy-MM-dd`. Revisando el csv
real de colocaciÃ³n auto, INICIO_ENDOSO llega como `M/d/yyyy` (ej. "5/1/2026"), el mismo
formato que ya se habÃ­a confirmado para otro campo de fecha en el flujo 1079. El
notebook por ahora usa `M/d/yyyy` porque es lo que se ve en los datos, pero esto no
quedÃ³ confirmado formalmente contra la ficha del nodo â€” si el formato real varÃ­a entre
registros, la conversiÃ³n va a dejar nulas las fechas que no calcen.

## Flujo 3 - ColocaciÃ³n PAF + Cobranza PAF (nodo 2470)

## 8. Formato de fecha de Fecha_Completado (nodo 2476)

Mismo tipo de problema que la pregunta 7, en otro flujo. La ficha del nodo 2476 indica
formato `dd/MM/yyyy`, pero el dato real de colocaciÃ³n PAF trae fecha y hora juntas (ej.
"4/1/2026 8:50"), y todo el resto de fechas de este origen vienen en `M/d/yyyy`. El
notebook usa `M/d/yyyy H:mm` por ser el patrÃ³n observado. Confirmar el formato real antes
de correr en productivo â€” con `dd/MM/yyyy` el 4/1/2026 se leerÃ­a como 4 de enero en vez
de 1 de abril.

## 9. DefiniciÃ³n de "gestiÃ³n activa" (nodo 2404)

El filtro de entrada del flujo solo conserva registros con `Activa = 1`. Â¿Ese campo
refleja el estado real que le interesa al reporte (gestiones vigentes), o hay otros
estados de la gestiÃ³n que tambiÃ©n deberÃ­an incluirse (por ejemplo, cerradas pero
cobradas)?

## 10. Formato de NÃºmero de GestiÃ³n (nodo 2413)

Se revisÃ³ una muestra de ~2000 valores de "NÃºmero de GestiÃ³n" en colocaciÃ³n PAF y todos
siguen el patrÃ³n `GESTION-NNNNNNNN` (un solo guion, dos partes). El nodo de KNIME reserva
espacio para separar hasta 6 partes, lo que sugiere que en algÃºn momento existieron
valores con mÃ¡s segmentos. Â¿Se confirma que hoy en dÃ­a el campo siempre trae exactamente
dos partes, o hay variantes que no aparecieron en la muestra revisada?

## Flujo 1079

## ~~11. La regla 2368 y el filtro de Camino A se anulan mutuamente~~ (CERRADO -- el analisis anterior estaba mal)

**CORRECCION (2026-09-18):** el hallazgo original decia que la regla 2368 volteaba a
`dynamo.hn.ws` a "CON DOCUMENTO" **antes** del filtro 1297, y por eso quedaban excluidas
del pool que sigue hacia Camino A. Es al revÃ©s: el filtro 1297 EXCLUYE
`detalleDocumentos = "SIN DOCUMENTO"` y CONSERVA lo demÃ¡s (incluido "CON DOCUMENTO"). Como
la regla 2368 corre antes y vuelve "CON DOCUMENTO" a las 394 filas `dynamo.hn.ws`, esas
filas **sobreviven** el filtro 1297 en vez de ser excluidas -- el bloqueo que se
describia nunca existiÃ³.

Se rastreÃ³ el camino completo con los datos reales de `Insumos_Seguros.xlsx`
(23948 filas de Aperturas1, 4320 de Cobranzas):

| Paso | Filas `dynamo.hn.ws` que sobreviven |
|---|---|
| Aperturas1 (nacen "SIN DOCUMENTO") | 394 |
| Tras regla 2368 (pasan a "CON DOCUMENTO") | 394 |
| Tras filtro 1297 (ya no son "SIN DOCUMENTO") | 394 |
| Tras join 1066 con Cobranzas (requiere mismo Certificado+Producto con PRIMA PAGADA) | 43 |
| Llegan al filtro de Camino A (nodo 2035) | **43** |

Camino A **sÃ­ recibe datos reales** (43 filas en este dataset) -- el verdadero filtro que
reduce el volumen es el cruce con Cobranzas (requiere que el mismo certificado tambiÃ©n
tenga registro de cobranza con prima pagada), no un choque entre la regla 2368 y el
filtro 1297. No hace falta mover ni replantear la regla 2368.

## 12. Â¿Sigue activo el canal "robot.hn.ws"?

En `Aperturas1.csv` nunca aparece `usuarioIngresoCert = "robot.hn.ws"` (0 filas de 23948),
solo `dynamo.hn.ws` (394 filas). El Camino B del flujo 1079 (nodo 2034, "colocaciones
robot.hn.ws forma manual") depende exclusivamente de ese valor exacto. Â¿Ese canal sigue
activo, o ya no se usa y el nodo quedÃ³ obsoleto?

## ~~13. Tres hojas de salida, no una~~ (destino RESUELTO; desarrollo ya completo de punta a punta)

instrucciones.md confirma que la salida final del workflow original tenÃ­a tres hojas en
el mismo Excel: SEGUROS_INXU (nodo 1079, desde `df_1161`), AUTO (nodo 1080) y PAF (nodo
2414). Las tres estÃ¡n desarrolladas de punta a punta en `nb_seguros.ipynb` (incluida la
cadena completa `2474 â†’ 2426 â†’ 2427 â†’ 2428 â†’ 2475 â†’ 2410 â†’ 2411 â†’ 2412 â†’ 2414` para PAF).

**RESUELTO (2026-09-17):** cada flujo queda en su propia tabla Delta en Fabric, no en un
Ãºnico Excel: `lh_canales_productividadAgencia_gold.RE_VPLUS_THU_T.salida_seguros_auto` /
`salida_seguros_paf` / `salida_seguros_inxu` (mÃ¡s `historico_paf` en el mismo esquema para
el flujo 3). Ver la tabla completa en `pendientestecnicos.md`.

## 14. Nodo 2473 (rama del compaÃ±ero): Â¿conservar los que cruzan o los que no cruzan?

La ficha dice `MISSING $CODIGOAGENCIAT24$ => TRUE` sin indicar si el filtro estÃ¡ en modo
Include o Exclude. Se implementÃ³ conservando los registros que **sÃ­** tienen
`CODIGOAGENCIAT24` (es decir, sÃ­ cruzaron con el maestro de empleados en el nodo 2468),
siguiendo el mismo patrÃ³n que los nodos 2407/2466 de este mismo documento (que usan la
misma frase "MISSING X => TRUE" para quedarse con los que sÃ­ cruzaron). Â¿Se confirma esa
lectura, o la intenciÃ³n original era quedarse justo con los que **no** cruzaron (para
reprocesarlos por otro lado, como pasa en el par 2043/2044 del flujo 1079)?

## 15. Formato de fecha de Fecha_Completado en la fuente "ColocaciÃ³n" (Tableau, nodo 2477)

Mismo tipo de problema que las preguntas 7 y 8, ahora en la rama del compaÃ±ero. No hay
csv de referencia local de `Base Colocacion TC Tableau` para confirmar el formato real de
`Fecha_Completado` en esa fuente puntual (viene de Salesforce/Tableau, no de KNIME). El
nodo 2477 quedÃ³ implementado con `to_date()` sin formato explÃ­cito (asume ISO
`yyyy-MM-dd`) â€” confirmar contra datos reales antes de correr en productivo, porque si el
formato real es distinto la conversiÃ³n va a devolver todas las fechas en null sin avisar.

