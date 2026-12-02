# Pendientes tÃ©cnicos

## Flujo 2 - salida 1080

## ~~Persistencia de la salida~~ (implementada, esquema confirmado por el usuario)

Se agregÃ³ upsert (`MERGE` sobre tabla Delta) para las 3 salidas del notebook, mismo patrÃ³n
que ya usa `nb_movimientos_banca_mas.ipynb` (celda 46: `whenMatchedUpdateAll` +
`whenNotMatchedInsertAll`, con `dropDuplicates` por llave antes del merge):

| Salida | Tabla | Llave |
|---|---|---|
| AUTO (`df_1080`) | `lh_canales_productividadAgencia_gold.RE_VPLUS_THU_T.salida_seguros_auto` | `POLIZA` |
| PAF (`df_2414`) | `lh_canales_productividadAgencia_gold.RE_VPLUS_THU_T.salida_seguros_paf` | `Numero_de_Gestion` |
| SEGUROS_INXU (`df_1079`) | `lh_canales_productividadAgencia_gold.RE_VPLUS_THU_T.salida_seguros_inxu` | `Numero_Certificado` + `Cliente` (compuesta) |
| Historico PAF (lectura y escritura) | `lh_canales_productividadAgencia_gold.RE_VPLUS_THU_T.historico_paf` | `Numero_de_Gestion` |

**RESUELTO (2026-09-17):** el usuario confirmÃ³ el esquema de destino para las 3 salidas y
para `historico_paf` (antes en `silver.ARCHIVOS_KNIME.*` y `silver.RE_NAP_THU_G.historico_paf`
respectivamente) -- todas se movieron a `gold.RE_VPLUS_THU_T` (mismos nombres de tabla). Se
actualizaron las 5 referencias en el notebook (3 escrituras de salida + lectura y escritura
de `historico_paf`) y se revalidÃ³ que no quedara ninguna referencia vieja a `silver` para
estas 4 tablas.

**RESUELTO (2026-09-18): `POLIZA` sÃ­ es segura como llave por sÃ­ sola.** ValidaciÃ³n
contra `datos/fabric/BASE_SEGURO_POLIZA_AUTO.csv` real (1037 filas, 636 pÃ³lizas Ãºnicas):
728 filas tienen `POLIZA` repetida, pero de los 328 grupos duplicados, **327 son filas
100% idÃ©nticas byte por byte** (probable artefacto del proceso de extracciÃ³n/refresco de
la fuente, no un problema del notebook). El Ãºnico grupo con una diferencia real
(`AU01-1100740`) difiere solo en el campo `PAGO` por ruido de precisiÃ³n de punto flotante
(`28350.010000000002` vs `28350.01` -- el mismo valor). El `dropDuplicates(['POLIZA'])` que
ya usa el notebook es seguro: no hay ningÃºn caso real donde dos filas de la misma pÃ³liza
representen informaciÃ³n de negocio distinta. No hace falta llave compuesta. (`df_2574`, la
uniÃ³n con Rezago Seguro Auto, ya se confirmÃ³ arriba que no se usa en el camino real -- no
aplica a este anÃ¡lisis.)

## ~~Validar formato real de INICIO_ENDOSO~~ (cerrado, validaciÃ³n parcial)

El nodo 2397 usa `coalesce(to_date(..., "yyyy-MM-dd"), to_date(..., "M/d/yyyy"))`.
ValidaciÃ³n 2026-09-18 contra `Node 2397.csv` (salida real de KNIME, 21 filas de
`Insumos_Seguros.xlsx`): el `coalesce` coincide exacto en las 21 filas -- ninguna quedÃ³ en
`null` por formato no reconocido. **Nota:** son 21 filas de muestra, no el volumen
completo de producciÃ³n; si en el futuro aparece un formato de fecha distinto en
`INICIO_ENDOSO`, la fila caerÃ­a en `null` en silencio -- vale la pena una revisiÃ³n
periÃ³dica si el volumen de datos crece mucho.

## ~~Confirmar tipo de CODIGOEMPLEADO en maestro_consolidado~~ (cerrado)

Confirmado: instrucciones.md declara explÃ­citamente CODIGOEMPLEADO como `IntCell` en el
spec del XLS Reader del Maestro Empleados (nodo 2587) â€” coincide con lo que ya se habÃ­a
verificado empÃ­ricamente (`long`). El cast a IntegerType en el nodo 2393 es compatible.

## ~~Corregir tipado de NUMERO_IDENTIDAD en la ingesta~~ (cerrado, hallazgo estaba obsoleto)

El `bigint` reportado en `esquemas.md`/`esquema_tablas.md` (archivos de julio) era sobre
las tablas VIEJAS de staging -- `ARCHIVOS_KNIME.colocacion_auto` y
`ARCHIVOS_KNIME.rezago_seguro_auto` -- que ya no se usan desde el cambio de fuente del
2026-09-16 (ahora se lee `HN_ACS_THU_F.BASE_SEGURO_POLIZA_AUTO` y
`Listas_SP_THU_F.rezago_seguro_auto`). ValidaciÃ³n 2026-09-18 contra el csv real de la
tabla ACTUAL (`datos/fabric/BASE_SEGURO_POLIZA_AUTO.csv`, 1037 filas): la columna `RTN`
(fuente de `NUMERO_IDENTIDAD`) trae longitudes variables (8, 13 y 14 dÃ­gitos) con ceros a
la izquierda preservados en 998 de 1037 filas -- esto es incompatible con un `bigint` (que
no puede representar un cero a la izquierda). El problema de tipado era real, pero para
una tabla que el notebook ya no lee; en la tabla actual no se reproduce.

## ~~Nodo 2574: sin fuente textual de reglas~~ (cerrado)

instrucciones.md no tenÃ­a una ficha para el nodo 2574. ValidaciÃ³n 2026-09-18 contra
`Node 2397.csv`: se confirmÃ³ que la Ãºnica fila de Rezago Seguro Auto de la muestra
(`AU01-1103366`) **no aparece** en la salida real -- es decir, `df_2574` (la uniÃ³n con
Rezago) genuinamente no se usa en el camino real hacia la salida AUTO, tal como ya hace
el notebook (que usa `df_colocacion_auto` directo, sin pasar por `df_2574`). No hace
falta ninguna regla de deduplicaciÃ³n adicional -- `df_2574` es una celda sin efecto,
consistente con el comportamiento real de KNIME.

## ~~Filtro de periodo en la uniÃ³n 2574~~ (cerrado, ya no aplica)

Quedaba moot por lo mismo que el punto anterior: si `df_2574` no se usa en el camino real
hacia la salida, no hay periodo que acotar ahÃ­.

## Celdas vacÃ­as sobrantes

Antes de cerrar el desarrollo de este flujo, revisar que no queden celdas de cÃ³digo
vacÃ­as sin usar en el notebook (se limpiaron las del tramo de la salida 1080, pero vale
la pena repasar el resto del notebook).

## ~~Nodos 2394/2395/2393/2396: se perdia el valor original de USUARIO~~ (cerrado)

Auditoria 2026-09-17 contra `Seguros.knwf`: el nodo 2394 (String Manipulation) tiene
`append_column=false` con `replaced_column="new column"` -- el mismo patron ya visto en
los nodos 2389/2390 (Math Formula + Rule Engine de la conversion de moneda), donde KNIME
deja el campo "replace column" del dialogo con el valor por defecto sin elegir uno real,
y el resultado es una columna **nueva** llamada literalmente "new column", no un
reemplazo de la columna existente. Eso significa que en KNIME `USUARIO` queda intacto
todo el recorrido (2394->2395->2393->2396), y la columna nueva ("new column") es la que
se limpia, se convierte a numero, se usa para el cruce con el Maestro Empleados, y al
final el nodo 2396 la renombra a `COD_EMPLEADO` -- la salida real de KNIME tiene
**ambas** columnas: `USUARIO` (cruda, ej. "HN26147") y `COD_EMPLEADO` (numerica,
derivada).

El notebook sobrescribia `USUARIO` en el mismo lugar en vez de crear una columna nueva,
asi que el valor original nunca llegaba a la salida AUTO. Corregido: ahora los nodos
2394/2395 crean `COD_EMPLEADO` como columna separada (sin tocar `USUARIO`), el join del
nodo 2393 cruza por `COD_EMPLEADO`, y el nodo 2396 ya no necesita renombrar nada (la
columna ya nace con el nombre final). `USUARIO` sobrevive intacto hasta `df_1080`, igual
que en KNIME.

## Flujo 3 - ColocaciÃ³n PAF + Cobranza PAF (nodo 2470)

## ~~Persistencia de la salida~~ (aclarado)

`df_2470` es un dataframe intermedio (todavÃ­a le falta unirse con la rama del compaÃ±ero y
la cadena 2426-2414), no es la salida final de este flujo â€” nunca debÃ­a persistirse por sÃ­
solo. La salida real del flujo 3 es `df_2414`, que ya tiene upsert implementado (ver la
secciÃ³n de arriba, "Persistencia de la salida" del flujo 2, con la tabla de las 3 salidas).

## ~~Validar formato real de Fecha_Completado~~ (cerrado, cobertura 100% confirmada)

ValidaciÃ³n 2026-09-18 contra las 3021 filas reales de la hoja "Colocacion PAF" de
`Insumos_Seguros.xlsx`: se encontrÃ³ que faltaba el patrÃ³n `yyyy-MM-dd HH:mm:ss` (una
gestiÃ³n real, 33426308, traÃ­a ese formato exacto y no calzaba con ninguno de los 3
patrones que ya existÃ­an). Se agregÃ³ ese patrÃ³n al nodo #2476 y se re-confirmÃ³ contra las
3021 filas completas: **el 100% de los valores reales ahora calzan con alguno de los 4
patrones soportados** (`yyyy-MM-dd HH:mm:ss`, `M/d/yyyy H:mm`, `yyyy-MM-dd`, `d/M/yyyy`).

## ~~Verificar tipos de columnas antes de correr~~ (cerrado)

Confirmado con el esquema real de Fabric (`esquemas.md`): `NUMCUENTA` e
`Info_Cuenta_Numero_de_Cuenta_2` son `bigint` en ambos lados (cruce sano, sin pÃ©rdida de
ceros â€” ver flujo 3 en laboratorio_seguros.md), `IDENTIDAD` es `string`. El cast a string
en los nodos 2405/2408 sigue siendo vÃ¡lido.

**Se encontrÃ³ y corrigiÃ³ un bug real de nombre de columna**: la columna real en
`colocacion_paf` es `Info_Cuenta_Numero_de_Cuenta_2` (CON guion bajo antes del 2), no
`Info_Cuenta_Numero_de_Cuenta2` como se habÃ­a simulado a partir de `codigodecarga.py`
contra el csv. Los nodos 2405 y 2470 en `nb_seguros.ipynb` usaban el nombre sin guion bajo
â€” ya corregidos. La simulaciÃ³n de la limpieza de columnas no reprodujo exactamente el
comportamiento real de ingesta en este caso puntual; vale la pena tenerlo presente para
cualquier otro nombre de columna que se haya derivado solo por simulaciÃ³n y no se haya
confirmado todavÃ­a contra `esquemas.md`.

## ~~Nodo 2404: entrada documentada distinto a la real~~ (cerrado)

Con instrucciones.md completo esto ya no es una duda: el nodo 2403 (File Reader
"Colocacion PAF", secciÃ³n 4.14) alimenta directo al 2404 â€” coincide exactamente con
`df_colocacion_paf` en el notebook. El comentario "fuente de nodos 2414" que se agregÃ³ en
el notebook estaba mal etiquetado (el nodo correcto es 2403, no 2414); no afecta el
cÃ³digo, solo el nombre del comentario.

## ~~Nodo 2404 ("Activa"): filtro deshabilitado temporalmente para poder probar~~ (RESUELTO)

Al correr el notebook en Fabric, el filtro `col("Activa") == 1` fallÃ³ con
`AnalysisException: UNRESOLVED_COLUMN` -- confirma en producciÃ³n el bloqueante que ya
estaba anotado en el cÃ³digo y en `Mapeo_Seguros_por_Tabla.xlsx` (hoja "Colocacion PAF"):
`Activa` no existia en `REG_GESTIONES_COMPLETAS`. Se revisÃ³ el csv real (1000 filas):
ninguna fila era de flujo PAF, asÃ­ que no habÃ­a forma de inferir el campo correcto con la
muestra local en ese momento. Se deshabilitÃ³ el filtro temporalmente (`df_2404 =
df_colocacion_paf` sin filtrar) para poder seguir probando el resto del notebook.

**RESUELTO (2026-09-17):** el usuario actualizÃ³ el csv real con el esquema nuevo de la
tabla -- ahora tiene 125 columnas (antes 115) e incluye `Activa__c` (valores `0`/`1`/vacÃ­o
en la muestra, 946 vacÃ­os, 32 con `0`, 22 con `1`; sigue sin haber filas de flujo PAF en
la muestra para confirmar el patrÃ³n al 100%, pero el nombre seguÃ­a la misma convenciÃ³n
`__c` de Salesforce que el resto de campos de negocio de esta tabla). AdemÃ¡s cambiÃ³ el
esquema de la tabla: `RE_NAP_THU_F.REG_GESTIONES_COMPLETAS` -> `RE_STA_THU_F.REG_GESTIONES_COMPLETAS`
(mismo nombre de tabla). Corregido en `df_colocacion_paf` (nuevo esquema + rename
`Activa__c` -> `Activa`) y en `df_2458`/Base OriginaciÃ³n (mismo cambio de esquema, esa
lectura no necesitaba `Activa`). Se reactivÃ³ el filtro del Nodo #2404
(`col("Activa") == 1`). Se validaron las demÃ¡s columnas usadas en ambas lecturas
(`Nombre_Gestion`, `Fecha_Completado__c`, `Gestion_Nombre_del_propietario`,
`Numero_Cuenta`, `INCIDENT`, `Seguro_Existente__c`, `Tiene_seguro_de_deuda__c`) contra el
csv nuevo -- todas siguen presentes, ningÃºn otro rename se rompiÃ³ con el cambio de
esquema.

## ~~Colocacion PAF y Base OriginaciÃ³n: tablas dedicadas (ya no comparten REG_GESTIONES_COMPLETAS)~~ (cerrado, 2026-09-18)

El usuario creÃ³ tablas dedicadas para cada fuente, separÃ¡ndolas de la tabla genÃ©rica de
Gestiones que compartÃ­an:
- Colocacion PAF: `lh_canales_productividadAgencia_gold.RE_NAP_THU_G.colocacion_paf`
- Base OriginaciÃ³n: `lh_canales_productividadAgencia_gold.RE_NAP_THU_G.base_originacion_paf`

Se validÃ³ contra los csv reales nuevos (`datos/fabric/colocacion_paf.csv` y
`base_originacion_paf.csv`, 1000 filas cada uno): **ambas tablas nuevas conservan los
mismos nombres de campo crudos** que ya usaba el notebook (`Nombre_Gestion`,
`Fecha_Completado__c`, `Gestion_Nombre_del_propietario`, `Numero_Cuenta`, `Activa__c` para
Colocacion PAF; `Nombre_Gestion`, `INCIDENT`, `Seguro_Existente__c`,
`Tiene_seguro_de_deuda__c` para Base OriginaciÃ³n) -- solo cambiÃ³ el nombre/esquema de la
tabla, ningÃºn rename tuvo que tocarse. Se actualizaron ambas lecturas (`df_colocacion_paf`
en el Nodo del mismo nombre, `df_2458` en Base OriginaciÃ³n).

**Bonus de esta actualizaciÃ³n:** como `colocacion_paf.csv` ahora es una tabla dedicada a
PAF (un solo `Flujo__c`, a diferencia de la tabla genÃ©rica compartida donde PAF era una
minorÃ­a), `Activa__c` trae una distribuciÃ³n real y balanceada (968 filas con `1`, 32 con
`0`) -- confirma que el filtro `Activa == 1` del Nodo #2404 es un flag real de negocio, no
un campo vacÃ­o. `Seguro_Existente__c` en `base_originacion_paf.csv` viene `1` en las 1000
filas de la muestra (no se pudo probar el caso `0`, pero no contradice nada).

## ~~ValidaciÃ³n end-to-end contra Node 2412 real (Insumos_Seguros.xlsx)~~ (2026-09-18)

Se reconstruyÃ³ la cadena PAF en pandas (rama compaÃ±ero: Base OriginaciÃ³n + ColocaciÃ³n TC +
Tipo PAF + Cobranza PAF + Maestro + ID T24; rama propia: ColocaciÃ³n PAF) y se comparÃ³
contra las 37 filas reales de la hoja "Node 2412". De 37 gestiones, 36 vienen de la rama
del compaÃ±ero y 1 de la rama propia -- ambas coinciden con lo ya implementado. De los
casos donde el join con maestro/ID T24 sÃ­ tuvo cobertura local (9 de 37, el resto se pierde
por la misma limitaciÃ³n de muestra incompleta de siempre), **toda la lÃ³gica de negocio
coincidiÃ³** (filtro Seguro_Existente, joins, anti-duplicado contra Historico PAF, GroupBy
con Mean/Mean date, regla de Genero). Se encontrÃ³ y corrigiÃ³ 1 bug real (ver mÃ¡s abajo).
Diferencias puntuales en agencia/nombre de agencia para un mismo empleado se explican por
que la copia local de `maestro_consolidado` es una foto de otro momento (el empleado
cambiÃ³ de agencia entre esa foto y los datos reales) -- no es un bug de cÃ³digo.

## ~~Nodos #2476 y #2477: Fecha_Completado_time no deberia existir (bug en 2 nodos)~~ (cerrado)

Igual que el bug ya corregido en el nodo #2397 del flujo AUTO: ambos nodos tienen
`replace-time-column: true` en el `.knwf` (confirmado en settings.xml), por lo que deben
reemplazar `Fecha_Completado` en el mismo lugar, no crear una columna `_time` aparte. La
salida real (`Node 2412`) solo tiene `Fecha Completado`, sin ninguna columna `_time`.
AdemÃ¡s, comparando un valor real (gestiÃ³n 33426308: dato crudo con hora `13:51:00`, salida
real con hora `00:00:00`), se confirmÃ³ que hay que usar `to_date` (no `to_timestamp`) --
la hora se descarta. Esto contradice un fix de sesiÃ³n anterior que cambiÃ³ el nodo #2477
para que TAMBIEN creara la columna `_time` (pensando que asÃ­ igualaba al nodo #2476) --
en realidad los dos nodos estaban mal, no solo uno. Corregido en 4 celdas: nodo #2476,
nodo #2477, el `GroupBy` del nodo #2475 (el chequeo de "Mean date" ahora es sobre
`Fecha_Completado` directamente), y el bloque de escritura a histÃ³rico PAF (ya no hace
falta el `.drop("Fecha_Completado_time")` que se habÃ­a agregado antes).

## Rama inferior del compaÃ±ero (2458â†’2477) integrada â€” 3 bugs de filtro corregidos

El compaÃ±ero entregÃ³ `nb_seguros_hn_parte2.ipynb` con la rama que arma `df_2477`
(Base OriginaciÃ³n + ColocaciÃ³n Tableau + Tipo PAF). Se integrÃ³ completa en
`nb_seguros.ipynb` justo antes del nodo 2474, con estas correcciones:

- **Nodos 2463, 2466 y 2473** estÃ¡n documentados como `Rule-based Row Filter` en
  instrucciones.md, pero la implementaciÃ³n original solo agregaba una columna nueva
  (`when(...)`) sin llamar a `.filter()` â€” no eliminaban ninguna fila. Corregido en los
  tres: ahora sÃ­ filtran (`Seguro_Existente == 1`, `MONTO_LPS` no nulo, `CODIGOAGENCIAT24`
  no nulo respectivamente). ~~El de 2473 quedÃ³ resuelto contra el XML porque la ficha no
  especifica Include/Exclude~~ (cerrado 2026-09-17: el `settings.xml` real SÃ trae el flag
  `include=false` explÃ­cito -- ver la secciÃ³n del flujo 1079 mÃ¡s abajo -- el criterio
  implementado es el correcto, confirmado).
- **Nodo 2469** tenÃ­a un typo (`"B.GENDER"` con B mayÃºscula) â€” corregido a `"b.GENDER"`.
  Probablemente no rompÃ­a nada (Spark resuelve alias sin distinguir mayÃºsculas por
  default), pero quedaba inconsistente.
- ~~**Nodo 2477 debe crear `Fecha_Completado_time` como columna nueva**~~ -- **CORRECCION
  (2026-09-18): esta nota quedÃ³ obsoleta.** La decisiÃ³n de esta sesiÃ³n vieja era incorrecta:
  se confirmÃ³ contra `Node 2412` real y el `settings.xml` (`replace-time-column=true` en
  AMBOS nodos 2476 y 2477) que ninguno de los dos debe crear una columna `_time` -- deben
  reemplazar `Fecha_Completado` en el mismo lugar. Ver la entrada "Nodos #2476 y #2477"
  mÃ¡s arriba para el fix real aplicado.
- ~~**Mismatch de nombre de columna entre las dos ramas (NOMBRE_AGENCIA)**~~ -- **CORRECCION
  (2026-09-17): esta nota tambiÃ©n quedÃ³ obsoleta.** Se confirmÃ³ despuÃ©s (error real de
  Fabric, UNRESOLVED_COLUMN) que `maestro_consolidado` conserva el espacio
  (`"NOMBRE AGENCIA"`), no el guion bajo. El nodo 2409 usa `"NOMBRE AGENCIA"` (con espacio)
  directo, alineado con el resto del notebook.
- ~~**Sin muestra local para confirmar el formato de fecha del nodo 2477**~~ (cerrado
  2026-09-18): ya se validÃ³ contra la hoja "Colocacion" real de `Insumos_Seguros.xlsx` --
  ver la validaciÃ³n end-to-end contra `Node 2412` mÃ¡s arriba.

Con esto, `df_2474` (uniÃ³n de ambas ramas PAF) ya corre de punta a punta dentro del
notebook â€” antes quedaba como un placeholder que dependÃ­a de que `df_2477` existiera.

## ~~Falta la cadena 2474 â†’ 2414 para la hoja PAF, y el cierre del flujo 1079~~ (desarrollo cerrado, validaciÃ³n pendiente)

Ya se construyÃ³ la cadena completa `2426 â†’ 2427 â†’ 2428 â†’ 2475 â†’ 2410 â†’ 2411 â†’ 2412 â†’
2414` (hoja PAF) y el nodo de salida del flujo 1079 (`df_1079`, hoja SEGUROS_INXU). Los
tres flujos y las tres hojas documentadas en instrucciones.md tienen ahora desarrollo
completo de punta a punta en `nb_seguros.ipynb`. Queda pendiente validar con datos reales
(no se pudo correr Spark real en este entorno) y resolver lo siguiente:

- ~~**Nodo 2425 (Historico PAF) sin confirmar**~~ (cerrado): el nombre de tabla y esquema
  asumidos originalmente quedaron obsoletos por dos correcciones posteriores -- primero se
  confirmÃ³ el esquema real contra `historico_paf.csv` (columnas y nombres 1:1 con el
  cÃ³digo), y despuÃ©s (2026-09-17) el usuario cambiÃ³ el esquema de destino/origen de esta
  tabla a `lh_canales_productividadAgencia_gold.RE_VPLUS_THU_T.historico_paf` (antes
  `silver.RE_NAP_THU_G.historico_paf`). Ambos puntos ya estÃ¡n reflejados en el notebook.

- ~~**MERGE de cierre de mes hubiera fallado: 5 columnas de historico_paf no coincidian**~~
  (cerrado, 2026-09-17, ultima pasada de validaciÃ³n): el lado de LECTURA de historico_paf
  (Nodo #2426, chequeo anti-duplicado) sÃ­ se habÃ­a validado antes, pero el lado de
  ESCRITURA (el `MERGE` de cierre de mes) nunca se comparÃ³ contra el esquema real de la
  tabla. Se reconstruyeron las columnas reales de `df_persistir_2414` y se compararon
  contra `historico_paf.csv`: **la llave del MERGE (`Numero_de_Gestion`) no existia en la
  tabla real** (se llamaba `Numero_de_Gestion_Arr1`), y otras 4 columnas tambien diferian
  (`Numero_de_Cuenta`<->`Info_Cuenta_Numero_de_Cuenta_2`, `Propietario_del_caso`<->
  `Propietario_Nombre_completo`, `SubProducto`<->`SubProducto_Cargo_Recurrente_Valor`,
  `NOMBRE AGENCIA`<->`NOMBRE_AGENCIA` -- esta ultima introducida por el fix de
  `NOMBRE_AGENCIA` de mas temprano el mismo dia, que corrigiÃ³ maestro_consolidado pero no
  tocÃ³ historico_paf, que resultÃ³ tener su propia convenciÃ³n independiente). El `MERGE`
  hubiera fallado con el mismo tipo de `AnalysisException` (columna no encontrada) que ya
  se vio con `Activa`.

  **SoluciÃ³n aplicada (a pedido del usuario):** en vez de renombrar columnas en el
  notebook antes de cada merge, se renombraron las 5 columnas directamente en
  `datos/fabric/historico_paf.csv` para que coincidan con los nombres que ya produce el
  pipeline, y hay que **volver a montar esa tabla en Fabric con el csv renombrado**
  (`lh_canales_productividadAgencia_gold.RE_VPLUS_THU_T.historico_paf`) antes de correr el
  notebook en productivo. Se actualizÃ³ el Nodo #2426 (lado de lectura) para usar
  `Numero_de_Cuenta` en vez de `Info_Cuenta_Numero_de_Cuenta_2`. (NOTA: el
  `.drop("Fecha_Completado_time")` que se agregÃ³ aquÃ­ ese dÃ­a ya no existe -- se quitÃ³
  el 2026-09-18 al corregir los nodos #2476/#2477, que ya no producen esa columna.)
- ~~**Nodo 2410**: mismo tipo de ambigÃ¼edad Include/Exclude que el nodo 2473~~ (cerrado,
  auditorÃ­a 2026-09-17): el `settings.xml` de ambos nodos SÃ trae el flag `include`
  explÃ­cito (`include=false` en los dos), asÃ­ que no hace falta esperar respuesta de
  funcional para esto -- la ficha renderizada en instrucciones.md simplemente no lo
  mostraba. El criterio ya implementado (conservar los que sÃ­ tienen agencia resuelta)
  es el correcto, confirmado directo contra el XML.
- ~~**Nodo 2411**: la ficha del nodo no muestra la clÃ¡usula `TRUE => "No Aplica"`~~
  (cerrado, auditorÃ­a de Rule Engine 2026-09-17): confirmado directo contra el
  `settings.xml` real del nodo 2411 -- efectivamente NO tiene una tercera regla `TRUE =>`,
  solo `GENDER=1=>Masculino` y `GENDER=2=>Femenino`. El cÃ³digo (sin `.otherwise()`, cae en
  `NULL` para cualquier otro valor) ya coincide exacto con la ficha real. SÃ­ es una
  diferencia real de negocio frente a su gemelo 2398 (que sÃ­ tiene `TRUE=>"No Aplica"`),
  pero no es un error de implementaciÃ³n -- el notebook refleja fielmente el KNWF.
- ~~**Persistencia de `df_2414` y `df_1079`**~~: implementada (upsert), ver la tabla de
  las 3 salidas al inicio de este documento. Nombre de tabla y llave sin confirmar con
  funcional.

## ~~Nodo 2475 (GroupBy): faltaban las agregaciones Mean/Mean date~~ (cerrado)

AuditorÃ­a 2026-09-17 contra `Seguros.knwf`: el nodo 2475 (GroupBy por Numero_de_Gestion)
usa `aggregationMethod = First` para casi todas las columnas, pero especifica `Mean`
(promedio numÃ©rico) para `MONTO_LPS` y `Mean date` (promedio de fecha/hora) para
`Fecha Completado`. El notebook usaba `first(..., ignorenulls=True)` de forma uniforme
para todas las columnas, sin excepciÃ³n. Corregido: `MONTO_LPS` ahora usa `avg()`, y
`Fecha_Completado_time` (la versiÃ³n ya convertida a timestamp; `Fecha_Completado` cruda
sigue con `First`) usa un promedio de instante (`avg` sobre `unix_timestamp`,
reconvertido con `to_timestamp`). Afecta el reporte PAF cuando una misma gestiÃ³n tiene
mÃºltiples filas duplicadas con montos o fechas distintos.

## ~~Nodo 2412 (Column Filter): posible exclusiÃ³n incompleta~~ (validado, sin cambios)

AuditorÃ­a 2026-09-17: el `settings.xml` del nodo 2412 excluye 12 columnas, pero el
notebook solo excluye 3 (`ESTADO, CARTERA, GENDER`). Se rastreÃ³ la cadena completa de
columnas hasta `df_2411` y se confirmÃ³ que las otras 9 (`Numero de Gestion, Nombre de
Gestion, Creado por: Nombre completo, Area, Info_Cuenta: Numero de Cuenta, Producto
Cargo Recurrente: Valor, Tipo: Valor, Activa, Numero de Gestion_Arr[0]`) ya no existen en
ese punto -- se eliminan antes, rÃ­o arriba, en el nodo 2471 (mi rama) y en el nodo 2464
(rama del compaÃ±ero, que reduce a solo 5 columnas), ambos antes de la uniÃ³n del nodo
2474. El cÃ³digo actual es correcto tal cual estÃ¡ -- no se modificÃ³.

## Flujo 1079

## ~~ValidaciÃ³n end-to-end contra Node 1161 real (Insumos_Seguros.xlsx)~~ (2026-09-18)

Se reconstruyÃ³ toda la cadena SEGUROS_INXU en pandas (Cobranzas + Aperturas + Camino A/B +
GroupBy + Metanode 1078 + join ID T24 + reglas finales) y se comparÃ³ contra las 37 filas
reales de la hoja "Node 1161" de `Insumos_Seguros.xlsx`. **El join del Metanode 1078 con
Inxu (Nodo 8, el que se arreglÃ³ por el bug de `df_n5`) coincide exacto en las 37 filas** --
confirma que ese fix fue correcto. El `GroupBy` de deduplicaciÃ³n (Nodo #2522, con `Mean
date` para `Fecha`) tambiÃ©n coincide exacto. Se encontraron y corrigieron 2 bugs reales
adicionales (ver mÃ¡s abajo). Diferencias en `CODIGOEMPLEADO`/`Perfil`/`Target` se explican
por la misma limitaciÃ³n de siempre (muestra local de `maestro_consolidado`/`ID T24`
incompleta, no cubre el 100% de empleados/clientes) -- no son bugs.

## ~~Nodo #1067: formato de FECHAPRIMERPAGO incorrecto~~ (cerrado)

El cÃ³digo usaba `to_date(..., "M/d/yyyy")`, pero la ficha real del `.knwf` especifica
`date-format: yyyyy-MM-dd`, y el dato real de producciÃ³n (`Node 1161` real) trae
`"2026-05-01 00:00:00"` (formato ISO con hora). Con el formato viejo, las 37 filas reales
hubieran quedado con `Fecha` nula. Corregido con un `coalesce` (mismo patrÃ³n que el fix de
`INICIO_ENDOSO` en el flujo AUTO): primero intenta `yyyy-MM-dd HH:mm:ss` (el formato real
confirmado), y mantiene `M/d/yyyy` como respaldo.

## ~~Nodo #1161: "Tipo_de_Cuenta" sin alias de vuelta al nombre real~~ (cerrado)

La fuente real de Fabric (`APERTURAS_BANCA_SEGUROS`) SÃ es `Tipo_Cuenta` (el rename previo
estaba bien), pero el `select` final de `df_1161` tomaba la columna con `col("Tipo_de_Cuenta")`
sin alias, dejando el nombre de trabajo interno (`Tipo_de_Cuenta`, con guion bajo) en la
salida en vez del nombre real de negocio (`Tipo de Cuenta`, con espacio) que trae
`Node 1161` real. Corregido agregando `.alias("Tipo de Cuenta")`.

## ~~Camino A "estructuralmente bloqueado" por la regla 2368~~ (cerrado -- el analisis previo estaba mal)

**CORRECCION (2026-09-18):** este hallazgo (heredado de una sesiÃ³n anterior) decia que la
regla 2368 y el filtro del nodo 1297 se anulaban mutuamente, dejando a Camino A sin
ninguna fuente de datos posible. Al re-trazar el camino completo con los datos reales de
`Insumos_Seguros.xlsx` (23948 filas de Aperturas1, 4320 de Cobranzas) se encontrÃ³ que la
lÃ³gica del hallazgo original estaba invertida: la regla 2368 hace que las filas
`dynamo.hn.ws` **sobrevivan** el filtro 1297 (no que las excluya), porque corre antes y
las convierte a "CON DOCUMENTO" (el filtro 1297 excluye "SIN DOCUMENTO", no "CON
DOCUMENTO"). Con los datos reales, **43 de las 394 filas `dynamo.hn.ws` sÃ­ llegan al
filtro de Camino A** (el cuello de botella real es el cruce con Cobranzas, que exige
PRIMA PAGADA para el mismo certificado). Ver el detalle completo en pregunta funcional 11.
No hace falta mover ni replantear la regla 2368 -- Camino A funciona como estÃ¡.

## ~~Revisar cast implÃ­cito long/string en el nodo 2061~~ (cerrado)

Confirmado con el esquema real: `Certificado` (aperturas1) es `int`, `CERTIFICADO`
(frecuenciapago) es `string` â€” el mismatch era real, no solo una sospecha del laboratorio.
Se agregÃ³ el cast explÃ­cito a string en el nodo 2061 en `nb_seguros.ipynb`.

## df_2555 es una rama sin salida (con un mismatch de tipos real si algÃºn dÃ­a se conecta)

El nodo 2555 (celda 25, uniÃ³n de cobranzas + cobranzasII) no vuelve a usarse en ningÃºn
nodo posterior del notebook. Confirmar si falta conectarlo a algo del flujo o si ya no
hace falta y se puede quitar. De paso, el esquema real muestra que si se llega a conectar,
`NUMEROIDENTIFICACION` es `string` en cobranzas pero `bigint` en cobranzasii, y
`NUMEROCUENTA` es `double` en cobranzas pero `bigint` en cobranzasii â€” otro mismatch de
tipos entre las dos fuentes que unionByName no resuelve solo. Ya quedÃ³ anotado como
comentario en la celda 25.

## Confirmar si "robot.hn.ws" sigue activo

En `Aperturas1.csv` nunca aparece `usuarioIngresoCert = "robot.hn.ws"` (0 filas), solo
`dynamo.hn.ws` (394 filas). El Camino B del flujo 1079 (nodo 2034) depende exclusivamente
de ese valor. Confirmar si ese canal sigue en uso o si el nodo quedÃ³ obsoleto.

## ~~Nodos 2394/2395: limpieza de COD_EMPLEADO no coincidia con KNIME real~~ (cerrado)

ValidaciÃ³n 2026-09-18 contra `Node 2397.csv` (salida real de KNIME para el flujo AUTO,
extraÃ­da de `datos/fabric/pruebasvalidacion/Insumos_Seguros.xlsx`): se reconstruyÃ³ toda la
cadena AUTO en pandas y se comparÃ³ columna por columna. Las 3 filas con `USUARIO` sucio en
la muestra real (`HN.26147`, `HN35620` con un espacio non-breaking al final, `HN.35620`)
traen `COD_EMPLEADO` **nulo** en la salida real. El notebook (nodos 2394/2395) tenÃ­a un
`trim()` + dos `regexp_replace` agregados en una sesiÃ³n anterior para "arreglar" estos
casos (con el comentario "vale la pena confirmarlo con el equipo funcional") -- se confirmÃ³
que esa limpieza **no es lo que hace KNIME real**: el nodo real es solo `substr(USUARIO, 2)`
+ cast numÃ©rico estricto (falla a nulo si no es 100% dÃ­gitos, sin tolerar puntos, espacios
u otros caracteres). Corregido: se quitÃ³ el `trim()` y los dos `regexp_replace`, dejando
solo el `substr` + el cast que ya existÃ­a en el nodo 2395.

## ~~Nodo 2397: FECHA_APERTURA_time no deberia existir~~ (cerrado)

Mismo ejercicio de validaciÃ³n (2026-09-18): la salida real (`Node 2397.csv`) solo tiene
`FECHA_APERTURA` ya convertida a fecha, sin ninguna columna `_time` aparte. El KNWF real
tiene `replace-time-column=true` en este nodo, es decir reemplaza la columna en el mismo
lugar. El notebook creaba `FECHA_APERTURA_time` como columna nueva (dejando
`FECHA_APERTURA` sin convertir) -- corregido para que reemplace `FECHA_APERTURA` en el
mismo `withColumn`, igual que confirma la salida real.

## ~~Nodo 2389: tasa de cambio quemada en 26.5631~~ (cerrado)

A pedido del usuario (2026-09-17): la conversion de Prima Mensual de dolares a lempiras
usaba una tasa fija (`26.5631`) en vez de consultarla. Corregido: ahora se toma la tasa
USD mas reciente disponible de `RE_T24_THU_F.TASA_CAMBIO_COMPRA` (`orderBy(DATE_TIME
desc).first()`), equivalente en PySpark a la consulta SQL de referencia contra
`YSERA.HNBNK_T24.TASA_CAMBIO_COMPRA` que uso el usuario como base. Se eligio "la mas
reciente disponible" en vez de "la fecha exacta de ayer" (que usa el SQL original) porque
esta ultima devolveria `NULL` si un dia no hay fila (fin de semana, feriado, tabla sin
actualizar) -- confirmado con el usuario. Nueva dependencia a tener presente: si algun
dia esa tabla no tiene ninguna fila con `MONEDA = "USD"`, `.first()` devuelve `None` y la
conversion completa quedaria en `null` sin error visible.

## ~~NameError: df_2388 no estaba definido~~ (cerrado)

Bug real encontrado al ejecutar el notebook de punta a punta (no de lÃ³gica, sino de
orden de celdas): la celda que define `df_2388` (nodo 2388, rama Cobranzas en DÃ³lares)
estaba ubicada varias celdas despuÃ©s de la celda que ya lo usaba (`df_2389 = df_2388.
withColumn(...)`, nodo 2389, conversiÃ³n a Lempiras). Corregido moviendo la definiciÃ³n de
`df_2388` justo despuÃ©s de `df_2387` (su mismo origen -- ambos parten de `df_1334` y son
mutuamente excluyentes por `MONEDAPOLIZA`). Se agregÃ³ ademÃ¡s un chequeo estÃ¡tico
(uso-antes-de-definiciÃ³n) sobre todo el notebook para descartar que hubiera otro caso
similar en cualquier otra celda -- no se encontrÃ³ ninguno mÃ¡s.

## ~~Nodo 2522 (GroupBy): faltaba la agregaciÃ³n Mean date~~ (cerrado)

AuditorÃ­a 2026-09-17 contra `Seguros.knwf`: el nodo 2522 (GroupBy por Numero Certificado
+ Cliente, dedup del flujo SEGUROS_INXU) usa `aggregationMethod = First` para todas las
columnas **excepto** `Fecha`, que especifica `Mean date` (promedio de fechas del grupo).
El notebook usaba `first(..., ignorenulls=True)` de forma uniforme para todas las
columnas, incluida `Fecha`. Corregido: `Fecha` ahora usa un promedio de instante (`avg`
sobre `unix_timestamp`, reconvertido con `to_date`), igual que especifica KNIME. Afecta
el campo `Fecha` del reporte SEGUROS_INXU cuando un mismo certificado+cliente tiene
mÃºltiples filas duplicadas con fechas distintas.




## ~~`salida_seguros_paf` daba 0 filas -- esquema equivocado en `COBRANZA_PAF`~~ (resuelto 2026-09-23)

Al correr en Fabric, `salida_seguros_paf` (nodo 2414) salia vacia. Se rastreo nodo por nodo hasta
confirmar que el codigo era correcto: los nodos #2407 y #2466 (`Rule_based Row Filter`, regla real
`MISSING $MONTO_LPS$ => TRUE`, `include=false`) equivalen exactamente a
`filter(col("MONTO_LPS").isNotNull())`, tal como estaba implementado. El problema no era de
logica, era que `df_cobranza_paf` leia de
`lh_canales_productividadAgencia_silver.RE_STA_THU_F.COBRANZA_PAF`, y esa tabla resulto ser
distinta de la real: 0 cuentas en comun con `colocacion_paf`/`base_originacion_paf` incluso
comparando las tablas completas (no solo una muestra) por SQL directo en Fabric, mismo formato de
19 digitos en ambos lados (no era un problema de tipo/padding). Ademas `IDENTIDAD` en esa tabla
traia valores tipo `DEV_IDE_435289`, que parecian datos sinteticos de un ambiente de prueba.

El usuario confirmo el esquema real: `lh_canales_productividadAgencia_gold.RE_NAP_THU_G.COBRANZA_PAF`
(mismo esquema gold que ya usan `colocacion_paf`, `base_originacion_paf` y `colocacion_tc`, no
silver). Se corrigio `df_cobranza_paf` en el notebook para leer de ahi. Como esto afecta el LEFT
JOIN + filtro de MONTO_LPS de las dos ramas que alimentan `df_2474`/`df_2426`, corrige tanto la
salida PAF (Colocacion) como la rama del companero (Base Originacion) al mismo tiempo -- ambas
dependian del mismo `df_cobranza_paf`.

Pendiente de confirmar en la proxima corrida real en Fabric: que con el esquema corregido
`salida_seguros_paf` efectivamente traiga filas (no se pudo re-ejecutar Spark real desde aca para
confirmarlo de punta a punta).


## ~~Persistencia de las 3 salidas activas: se cambio de MERGE a overwrite~~ (2026-09-28)

Salida_seguros_auto (1080), salida_seguros_paf (2414) y salida_seguros_inxu (1079) se
cambiaron de MERGE (upsert) a overwrite puro, a pedido del usuario, mismo criterio que ya se
aplico en Refinanciamiento y Movimientos Banca Mas. Cada corrida reemplaza toda la tabla en
vez de actualizar/insertar de forma incremental.

historico_paf **no se toco** y sigue con MERGE a proposito: su regla de negocio (confirmada
con Augusto Carcamo, 2026-09-16) es acumular los meses ya cerrados, nunca sobrescribir todo
el historico. Pasarlo a overwrite borraria los meses anteriores acumulados en cada corrida,
dejando solo el mes que se acaba de cerrar -- seria un bug real, no una simplificacion.
