# BANCA MAS — qué cambiar en `nb_banca_mas.ipynb`

Comparación nodo por nodo de las dos ramas del workflow, sacada de
`CARGA_LOGROS_BI_meta_nodo_236 (1).knwf`.

| | AGENCIAS | BANCA MAS |
|---|---|---|
| Nodos del lienzo | 153 | 157 |
| Nodos compartidos | \-\- | **0** — el lienzo está duplicado entero |
| Emparejados 1:1 por configuración | \-\- | **145** |
| Diferencias reales | \-\- | **5** |

Las dos ramas se unen en el `Concatenate` **#457**, que escribe el Excel en **#230**.

---

## Lo que NO cambia

**Las 9 fuentes son los mismos archivos.** Comparando las rutas de los readers:

| Archivo | AGENCIAS | BANCA MAS | Tabla |
|---------|----------|-----------|-------|
| `Base de productividad Leydi.csv` | `#1` | `#306` | `base_productividad` |
| `PRD - Export - Product2.csv` | `#28` | `#367` | `product_sf` |
| `Salesforce - Para Carga de Logros.csv` | `#61` | `#287` | `carga_de_logros` |
| `familia de productos.xlsx` | `#107` | `#338` | `familia_productos` |
| `Salesforce - SC - ENTREGAS TC.csv` | `#139` | `#285` | `sc_entregas_tc` |
| `PRD - Export - User.csv` | `#226` | `#446` | `user_sf` |
| `Salesforce - PAF Originación AGN.csv` | `#385` | `#392` | `paf_originacion_agn` |
| `MAESTRO CONSOLIDADO.xlsx` | `#426` | `#436` | `maestro_consolidado` |
| `MAESTRO CONSOLIDADO.xlsx` (hoja PESO PUESTO) | `#427` | `#438` | `peso_puesto` |

**`nb_ingesta_fuentes` no se toca.** Las mismas 9 tablas alimentan las dos ramas.

**El metanodo de fechas `#341` es idéntico a `#106`.** Comparé las 25 claves de configuración de
sus 21 nodos internos: cero diferencias. La celda del metanodo de fechas se queda tal cual.

**La cola es el mismo patrón 1:1:**

```
AGENCIAS   #222 → #227 → #377 → #416 → #417 → #418 → #455 → #457
BANCA MAS  #321 → #340 → #376 → #445 → #444 → #443 → #456 → #457
```

**Los 8 puertos del Concatenate mantienen el mismo orden de familias:**
Seguros, Pensiones, Préstamos, Financiamientos, Familia de Productos, Rama A, Rama H, Pasivos.

---

## Las 5 diferencias reales

### 1. El metanodo `#304` invierte un flag — es lo que separa las dos ramas

`Filtros Temp #304` tiene los mismos tres filtros que `#236`, pero `##233` cambia de sentido:

| Nodo | Regla | AGENCIAS `#236` | BANCA MAS `#304` |
|------|-------|-----------------|------------------|
| `##233` | `$PUESTO$ IN ("EJECUTIVO DE NEGOCIO BANCA MAS ATENCION A COLABORADORES", "EJECUTIVO DE NEGOCIOS BANCA MAS") => TRUE` | `include = false` — los descarta | **`include = true` — se queda solo con ellos** |
| `##234` | `MISSING $COD_EMPLEADO$ => TRUE` | `include = false` | `include = false` |
| `##235` | `$PRODUCTO$ IN ("Cliente Digital","Cliente Nuevo Bca +","Cuenta Referida") => TRUE` | `include = false` | `include = false` |

En el notebook, la primera línea del filtro de la fase 3 pasa de:

```python
.filter(~F.col("PUESTO").isin(PUESTOS_BANCA_MAS) | F.col("PUESTO").isNull())
```

a:

```python
.filter(F.col("PUESTO").isin(PUESTOS_BANCA_MAS))
```

Sin el `| isNull()`: con `include = true` una celda MISSING no hace match con `IN`, así que la
fila **se descarta**. Es al revés que en AGENCIAS.

### 2. `#322` afloja el filtro de la rama Pasivos

| | Regla |
|---|---|
| AGENCIAS `#189` | `$Validacion Minimo Requerido$="Cumple Minimo Requerido" AND $Valor_Considerar_VCP$ > "" => TRUE` |
| BANCA MAS `#322` | `$Validacion Minimo Requerido$="Cumple Minimo Requerido" => TRUE` |

BANCA MAS **no exige** que `Valor_Considerar_VCP` tenga valor:

```python
df_322 = df_320.filter(
    F.col("Validacion_Minimo_Requerido") == F.lit("Cumple Minimo Requerido"))
```

### 3. `#404` — nuevo, en la rama Pasivos

```
NOT $TARGET$ IN (13,14) => ""
TRUE                    => $MONTO_LOGRO_PARCIAL__C$
```

`append-column = false`, reemplaza `MONTO_LOGRO_PARCIAL__C`. Va entre `#322` y `#329`:

```python
df_404 = df_322.withColumn(
    "MONTO_LOGRO_PARCIAL__C",
    F.when(~F.col("TARGET").isin(13, 14), F.lit(""))
     .otherwise(F.col("MONTO_LOGRO_PARCIAL__C")))
```

### 4. `#405` — nuevo, en la rama A (Tarjetas de Crédito)

```
NOT $TARGET$ IN (7,13,14) => ""
TRUE                      => $ATTAINMENT_QUANTITY_PARTIAL__C$
```

Va entre el Joiner `#258` y `#282`:

```python
df_405 = df_258.withColumn(
    "ATTAINMENT_QUANTITY_PARTIAL__C",
    F.when(~F.col("TARGET").isin(7, 13, 14), F.lit(""))
     .otherwise(F.col("ATTAINMENT_QUANTITY_PARTIAL__C")))
```

### 5. `#406` y `#407` — nuevos, justo antes del Concatenate

Son la contraparte de los dos anteriores: como `#404` y `#405` escriben la cadena vacía, las
columnas quedan como texto y hay que devolverlas a numérico antes de unir.

| Nodo | Columna | Tipo | Entra de | Puerto del `#321` |
|------|---------|------|----------|-------------------|
| `#406` | `MONTO_LOGRO_PARCIAL__C` | `Double` | `#289` (Pasivos) | 8 |
| `#407` | `ATTAINMENT_QUANTITY_PARTIAL__C` | `Int` | `#265` (Rama A) | 6 |

Los dos con `fail_on_error = false`: lo que no parsea queda nulo — que es justo el caso de la
cadena vacía que metieron `#404` y `#405`.

```python
df_406 = df_289.withColumn("MONTO_LOGRO_PARCIAL__C",
                           F.col("MONTO_LOGRO_PARCIAL__C").cast("double"))
df_407 = df_265.withColumn("ATTAINMENT_QUANTITY_PARTIAL__C",
                           F.col("ATTAINMENT_QUANTITY_PARTIAL__C").cast("int"))
```

---

## Dos cambios de orden que no afectan el resultado

**Etapa de gestión.** AGENCIAS crea `EG` y después `Etapa de Gestión`; BANCA MAS al revés.

```
AGENCIAS   #387 → #389 (crea EG) → #410 (crea Etapa de Gestión) → #390 → #391
BANCA MAS  #393 → #411 (crea Etapa de Gestión) → #395 (crea EG) → #396 → #397
```

Son columnas independientes y `#390`/`#396` usa las dos, así que da lo mismo.

**Conversiones del maestro.** AGENCIAS convierte primero `CODIGOEMPLEADO`, BANCA MAS primero
`CODIGODELJEFEINMEDIATO`.

```
AGENCIAS   #426 → #458 (CODIGOEMPLEADO → texto) → #459 (CODIGODELJEFEINMEDIATO → int) → #431
BANCA MAS  #436 → #460 (CODIGODELJEFEINMEDIATO → int) → #461 (CODIGOEMPLEADO → texto) → #433
```

Distintas columnas, mismo resultado.

---

## Tabla de equivalencias por fase

| Fase | AGENCIAS | BANCA MAS |
|------|----------|-----------|
| 1 — base y fechas | `#1`, `#106`, `#385`, `#386`, `#387`, `#389`, `#410`, `#390`, `#391`, `#398`, `#86`, `#87`, `#84`, `#108`, `#110`, `#146`, `#147`, `#382`, `#148`, `#149`, `#150`, `#241`, `#408`, `#412`, `#61`, `#60`, `#65` | `#306`, `#341`, `#392`, `#394`, `#393`, `#395`, `#411`, `#396`, `#397`, `#399`, `#316`, `#317`, `#315`, `#346`, `#342`, `#279`, `#278`, `#383`, `#281`, `#280`, `#271`, `#290`, `#409`, `#413`, `#287`, `#286`, `#288` |
| 2 — maestro y jefe | `#426`, `#458`, `#459`, `#431`, `#432`, `#427`, `#428`, `#429`, `#430`, `#96`, `#97`, `#95` | `#436`, `#461`, `#460`, `#433`, `#435`, `#438`, `#437`, `#441`, `#434`, `#439`, `#440`, `#344` |
| 3 — filtros y familia | `#236`, `#19`, `#20`, `#21`, `#107`, `#109`, `#16`, `#17`, `#18`, `#6`, `#111`, `#238`, `#237`, `#112` | `#304`, `#336`, `#335`, `#334`, `#338`, `#293`, `#373`, `#372`, `#337`, `#312`, `#300`, `#314`, `#303`, `#298` |
| 4 — tronco de productos | `#28`, `#39`, `#38` | `#367`, `#260`, `#259` |
| 5 — cabeceras | `#215`, `#202`, `#198`, `#185`, `#172`, `#68`, `#23`, `#154`, `#139` | `#358`, `#250`, `#295`, `#332`, `#361`, `#284`, `#365`, `#264`, `#285` |
| 6 — las 8 ramas | ver abajo | ver abajo |
| 7 — Concatenate | `#222` | `#321` |
| 8 — cola y salida | `#227`, `#377`, `#226`, `#452`, `#416`, `#417`, `#418`, `#455` | `#340`, `#376`, `#446`, `#454`, `#445`, `#444`, `#443`, `#456` |

### Fase 6 — las 8 ramas

Cadenas verificadas recorriendo el grafo del `.knwf`, no por parecido de configuración.
En **negrita** los nodos que no existen en AGENCIAS.

| Rama | Familia | Puerto | AGENCIAS | BANCA MAS |
|------|---------|--------|----------|-----------|
| G | Seguros | 1 | `#215`, `#243`, `#219`, `#232`, `#400`, `#401`, `#216`, `#217`, `#214`, `#213`, `#218`, `#220` | `#358`, `#291`, `#370`, `#299`, `#402`, `#403`, `#369`, `#368`, `#359`, `#355`, `#371`, `#318` |
| F | Pensiones | 2 | `#202`, `#208`, `#224`, `#212`, `#203`, `#210`, `#211`, `#205`, `#209` | `#250`, `#262`, `#324`, `#356`, `#253`, `#353`, `#351`, `#261`, `#263` |
| D | Préstamos | 3 | `#198`, `#200`, `#201`, `#190`, `#191`, `#195`, `#197`, `#193`, `#196`, `#199`, `#194` | `#295`, `#246`, `#252`, `#305`, `#307`, `#311`, `#296`, `#309`, `#310`, `#301`, `#308` |
| B | Financiamientos | 4 | `#172`, `#173`, `#174`, `#229`, `#176`, `#178`, `#177`, `#179`, `#175` | `#361`, `#364`, `#363`, `#345`, `#349`, `#352`, `#354`, `#357`, `#350` |
| C | Familia Productos | 5 | `#68`, `#170`, `#171`, `#167`, `#169`, `#166`, `#168`, `#165` | `#284`, `#360`, `#362`, `#247`, `#249`, `#248`, `#251`, `#244` |
| A | Tarjetas de Crédito | 6 | `#23`, `#24`, `#36`, `#141`, `#225`, `#144`, `#151`, `#145`, `#152`, `#153` | `#365`, `#366`, `#258`, **`#405`**, `#282`, `#327`, `#277`, `#273`, `#276`, `#272`, `#265`, **`#407`** |
| H | TC Adicional | 7 | `#154`, `#164`, `#156`, `#159`, `#161`, `#239`, `#240`, `#160`, `#163`, `#158`, `#162`, `#155` | `#264`, `#245`, `#266`, `#270`, `#254`, `#313`, `#292`, `#255`, `#256`, `#268`, `#257`, `#267` |
| E | Pasivos | 8 | `#185`, `#187`, `#186`, `#189`, `#180`, `#182`, `#188`, `#183`, `#184`, `#181`, `#242` | `#332`, `#319`, `#320`, `#322`, **`#404`**, `#329`, `#331`, `#323`, `#330`, `#333`, `#328`, `#289`, **`#406`** |

---

## Verificación del mapeo

El mapeo de los 153 nodos no se hizo por parecido de nombres: se recorrió el grafo desde las 9
fuentes emparejadas por archivo, propagando por configuración idéntica y posición.

Después se comprobó arista por arista:

| | |
|---|---|
| Aristas de AGENCIAS | 168 |
| Aristas de BANCA MAS | 172 |
| **Aristas que se conservan con los números nuevos** | **158 de 168** |
| Aristas que no cuadran | 10 |

Las 10 que no cuadran son **exactamente** las 5 diferencias de arriba:

| Arista de AGENCIAS | En BANCA MAS |
|--------------------|--------------|
| `#36 → #141` | `#258 → ` **`#405`** ` → #282` |
| `#153 → #222` | `#265 → ` **`#407`** ` → #321` |
| `#189 → #180` | `#322 → ` **`#404`** ` → #329` |
| `#242 → #222` | `#289 → ` **`#406`** ` → #321` |
| `#387 → #389 → #410 → #390` | `#393 → #411 → #395 → #396` (orden invertido) |
| `#426 → #458 → #459 → #431` | `#436 → #460 → #461 → #433` (orden invertido) |

No queda ninguna arista sin explicar.

---

## Orden de trabajo sugerido

1. Cabecera: título, tablas de fases, metanodos y tablas de salida (`salida_banca_mas`).
2. Fase 3: el flag de `##233` — sin esto el notebook no procesa una sola fila de Banca Más.
3. Fase 6 rama E: `#322` (regla más floja) y `#404`.
4. Fase 6 rama A: `#405`.
5. Fase 7: `#406` y `#407` antes del `unionByName`.
6. Renumerar los `df_NNN` al lienzo de BANCA MAS.
7. Nombres de las tablas de escritura.

Los pasos 2 a 5 son los que cambian el resultado. El 6 es cosmético pero necesario para que la
trazabilidad contra el KNIME siga sirviendo.

---

## Pendiente de resolver

**`TARGET` no está en la ingesta.** Las reglas `#404` y `#405` filtran por `$TARGET$ IN (13,14)`
y `(7,13,14)`. `TARGET` es una columna de `base_productividad` que la rama AGENCIAS no usa, así
que `nb_ingesta_fuentes` no la carga hoy. **Hay que agregarla** antes de correr BANCA MAS.

Es el único cambio que sí toca el notebook de ingesta.

**Qué significan esos códigos de `TARGET`** — 7, 13 y 14 — es pregunta para el equipo funcional.
Ver [preguntasfuncionales.md](preguntasfuncionales.md).
