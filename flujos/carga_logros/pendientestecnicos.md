# Pendientes técnicos — CARGA_LOGROS_BI / rama AGENCIAS

**Alcance: rama AGENCIAS.** Los nodos citados son los de esa rama.

Dudas de infraestructura, ingesta y despliegue. **No se resuelven sobre la marcha**: se llevan a
sesión con el equipo técnico / de plataforma.

---

## 🔴 Bloqueantes para automatizar la carga

### 1. Origen real de cada fuente

Hoy los 9 lectores del KNIME apuntan a rutas de escritorio de un usuario:
`C:\Users\HN17842\Desktop\Salesforce Greenfield\Entradas\...` (con `HN17842` y `hn17842` mezclados
según el nodo).

**Preguntas.**
- ¿De qué sistema sale cada archivo y quién lo genera?
- ¿Con qué frecuencia se refresca cada uno?
- ¿Se pueden conectar directo (base de datos, API de Salesforce) o van a seguir llegando como
  archivos?

De las 9 fuentes, 4 son exports de Salesforce (`product_sf`, `user_sf`, `carga_de_logros`,
`sc_entregas_tc`), 2 salen de una planilla manual (`maestro_consolidado`, `peso_puesto`, misma
planilla en hojas distintas), 1 es un catálogo manual (`familia_productos`) y 2 vienen de otro
proceso (`base_productividad`, `paf_originacion_agn`).

---

### 2. Ruta de las fuentes en el lakehouse

`nb_ingesta_fuentes.ipynb` tiene `RUTA_FUENTES = "Files/carga_logros/fuentes"` como **placeholder**.

**Pregunta.** ¿Cuál es la ruta real? ¿Los archivos se depositan en `Files/` del lakehouse, en un
storage account, en un shortcut?

---

### 3. `maestro_consolidado`: reutilizar o duplicar

> **Nodos:** lectura **#426** (*Gerente de Agencias*, hoja MAESTRO) y **#427** (*Peso Puestos*, hoja PESO PUESTO)

Ya existe como **`ARCHIVOS_KNIME.maestro_consolidado`** y la leen `nb_seguros` y
`nb_movimientos_banca_mas`. Este flujo la necesita en `ARCHIVOS_CARGA_LOGROS`.

**RESUELTO.** Se reutiliza la tabla existente en `ARCHIVOS_KNIME`. El notebook la lee con
`ESQUEMA_KNIME = "ARCHIVOS_KNIME"`, separado del esquema propio del flujo.

Queda como observación de seguimiento: la tabla tenía **1.477 filas** en la corrida del KNIME y
el CSV de `fuentes/` trae **1.566**. Como ahora se lee la del esquema compartido, el flujo depende
de la versión que mantengan los otros procesos.

---

### 4. Encoding y delimitador por archivo

No son homogéneos y hay que parametrizarlos en la ingesta:

| Encoding | Archivos |
|---|---|
| CP1252 (sin BOM) | `Carga_de_Logros`, `PAF_Originacion_AGN`, `SC_ENTREGAS_TC` |
| UTF-8 con BOM | los otros 6 |

| Delimitador | Archivos |
|---|---|
| `;` | `Maestro_Consolidado`, `Peso_Puesto`, `familia_productos` |
| `,` | los otros 6 |

**Pregunta.** ¿El proceso automatizado va a normalizar todo a UTF-8 y coma en el origen, o el
notebook tiene que seguir contemplando ambos casos? Si se normaliza, el notebook se simplifica;
si no, hay que mantener la parametrización por archivo.

**Nota.** El notebook actual ya valida la cabecera y falla si cambia, así que un cambio de formato
se detecta en la carga y no corrompe datos en silencio.

---

## 🟠 Decisiones de modelado

### 5. Los extractos no están alineados con la corrida de referencia

De las 9 fuentes, **6 tienen contenido distinto** al de la corrida guardada en el `.knwf`:

| Fuente | `.knwf` | CSV actual |
|---|---|---|
| carga_de_logros | 657.085 | 663.068 |
| paf_originacion_agn | 3.743 | 3.958 |
| maestro_consolidado | 1.477 | 1.566 |
| sc_entregas_tc | 9.071 | 10.468 |
| user_sf | 2.079 | 2.083 |
| familia_productos | 149 | 155 |

Eso impide comparar el resultado de la migración contra el del KNIME fila por fila.

**Pregunta.** ¿Se puede **ejecutar el KNIME una vez sobre los CSV actuales** y guardar la salida?
Con eso tendríamos un diff campo a campo real, que es la única validación fuerte de la migración.
Sin eso, la validación se apoya en conteos y en revisión manual.

---

### 6. Parametrización de `FECHA_CORTE`

> **Nodos:** `FECHAS` **#106** (en el SVG: *Cambiar fecha medicion*) → `Mes Anterior #32` → `##23`

Es el único parámetro del flujo. En el KNIME por defecto toma la fecha de ejecución.

**Preguntas.** Para la ejecución programada: ¿siempre es la fecha de corrida, o debe poder
pasarse por parámetro para reprocesar un período? ¿Qué día del mes se ejecuta? (esto se cruza con
la pregunta funcional del día `31` y del desfase de −9 días).

---

### 7. Destino y modo de escritura de la salida

> **Nodos:** cierre de AGENCIAS `#455` → `Concatenate` **#457** → `Excel Writer` **#230**

El KNIME escribe a
`C:\Users\hn17842\Desktop\Salesforce Greenfield\Salidas\Salesforce Grreenfield.xlsx`
(sí, con doble `r` en "Grreenfield").

**Preguntas.**
- ¿La salida va a una tabla del lakehouse, a un archivo, o directo a Salesforce por API?
- ¿Modo `overwrite` o `append` con histórico por fecha de corte?
- ¿Hay que conservar el nombre del archivo tal cual para no romper un proceso aguas abajo, o se
  corrige el typo?

---

### 8. Proyección de columnas en la ingesta

De **352 columnas** en las 9 fuentes, el flujo solo usa **60**:

| Tabla | Cols | Necesarias |
|---|---|---|
| user_sf | 189 | **4** |
| product_sf | 32 | 6 |
| base_productividad | 75 | 18 |
| sc_entregas_tc | 20 | 14 |
| maestro_consolidado | 20 | 6 |
| resto | 16 | 12 |

**Pregunta.** ¿Se cargan las tablas completas (fidelidad al origen, útil si mañana se necesita otra
columna) o solo lo necesario (menos almacenamiento y lecturas más rápidas)?

Caso extremo: `Carga_de_Logros.csv` son **71 MB y 663.068 filas para 5 columnas**, y solo se usa
en dos joins. `user_sf` trae 189 columnas de las que se usan `Codigo_Empleado__c`, `IsActive` y
`Username`.

---

### 9. Nombres de columna con `+`

Tres columnas pierden el `+` al normalizar:

| Origen | Quedaría como |
|---|---|
| `No_Cuentas_D+` | `No_Cuentas_D` |
| `Total_Cuenta_D+_Referida` | `Total_Cuenta_D_Referida` |
| `Fecha Alta V+` | `Fecha_Alta_V` |

Si "D+" y "V+" son nombres de producto, `No_Cuentas_D` queda ambiguo.

**Pregunta.** ¿Se acepta la pérdida o se usa un sufijo explícito tipo `_plus`?

---

### 10. `brand_unit_bussines_member` tiene un typo

Dice **"bussines"** en vez de "business". Si se ingesta tal cual, el error queda escrito en el
lakehouse.

**Pregunta.** ¿Se corrige antes de crear la tabla?

---

### 16. Dos nombres para la misma tabla de productos

> **Nodos:** **#28** (*SF - Product2*)

**RESUELTO.** Queda `product_sf`, la que crea `nb_ingesta_fuentes`. El notebook unificado ya la
lee así y no hay rutas de lakehouse escritas a mano en el código.

---

## 🟡 Alcance y limpieza

### 11. Tres archivos en `fuentes/` que el KNIME no usa

| Archivo | Filas | Contenido |
|---|---|---|
| `brand_unit.csv` | 206 | Branch units de Salesforce |
| `brand_unit_bussines_member.csv` | 2.770 | Miembros por branch unit |
| `productos_cuentas_pensiones.csv` | 99.610 | `CUEID` + nombre/descripción de producto |

Este último sale de `Insumos/Cuentas Pensiones - Producto.sql`, un join contra
`YSERA.HN_SYD_CR_PEN_F`.

**Pregunta.** ¿Están ahí para **reemplazar** lógica del KNIME (por ejemplo resolver
`BRANCH_UNIT_CODE__C` o el `ROLLUP_TO__C` contra Salesforce en vez de contra el maestro), o
sobran? Cambia el alcance de las fases 2 y 8.

---

### 12. Nodos `GroupBy` terminales

> **Nodos:** **#231**

`#231` cuenta `FECHA_APERTURA` agrupando por `Family` y **no
alimenta la salida**: es un nodo de control que alguien mira a mano.

**Pregunta.** ¿Se replican como celda de validación en el notebook o se descartan?

---

### 13. `Cell Splitter` genera 6 columnas y solo se usa una

> **Nodos:** **#200** → `#201`, sub-rama de Préstamos (en el SVG: *Préstamos*)

En la sub-rama de Préstamos, `COD_PRODUCTO` se parte por `-` en 6 columnas, se usa `[1]`, se
descartan `[0]` y `[2]` explícitamente, y `[3]`–`[5]` quedan sin referencia.

**Pregunta.** ¿Cuál es el formato real de `COD_PRODUCTO`? Si siempre tiene 3 partes, el split
puede fijarse en 3 y quedar más claro.

---

### 14. Tipos en las llaves de join

Ya verificado, se documenta para que no se pierda:

| Join | Llaves | Tipos | Estado |
|---|---|---|---|
| **#95** | `COD_AGENCIA` = `CODIGOAGENCIAT24` | Long = Long | ✅ alinean |
| **#416** | `COD_EMPLEADO` = `Codigo_Empleado__c` | **Integer = String** | ⚠ el KNIME castea con `Number to String` **#227**; **en Spark hay que castear a string antes del join** |

---

### 15. Las 11 columnas de importe se ingestan como texto

> **Nodos:** `String Cleaner` **#86** → `String to Number` **#87**

No es un descuido: el flujo las limpia con `String Cleaner` (#86) quitando `-` y `,` y recién
después las convierte (#87). El `-` es el marcador de "sin valor" del origen, no un signo
negativo.

**Confirmar.** Que el proceso de ingesta automatizado **no** las tipe como numéricas, o se pierde
ese paso y cambian los resultados.

---

### 17. Dos nodos del metanodo FECHAS están deprecados

> **Nodos:** `Date&Time Shift` **##29** y **##34**, y los tres `Constant Value Column`
> **##99**, **##100**, **##101** (dentro de #106)

Los SVG del metanodo los muestran como *(deprecated)*. Hoy funcionan, pero en una versión futura
de KNIME el metanodo puede dejar de abrir.

**Sin acción para la migración** (en Spark son tres literales), pero conviene saberlo si alguien
necesita ejecutar el KNIME original para generar una salida de referencia.

Ver [Metanodo_FECHAS.md](Metanodo_FECHAS.md).

---

### 18. El desempate del jefe de agencia no está definido en el KNIME

> **Nodos:** `Sorter` **#429** → `GroupBy` **#430**

`#429` ordena por `PESO` ascendente y `CODIGOAGENCIAT24` ascendente, y `#430` toma el `First` de
cada grupo. No hay un tercer criterio: cuando dos empleados de la misma agencia comparten el
`PESO` más bajo, KNIME se queda con el que venía primero en el archivo, que es un orden que Spark
no puede reproducir.

El notebook usa `CODIGOEMPLEADO` ascendente como desempate para que el resultado sea
reproducible. **No es una regla del workflow.**

**Confirmar** con el equipo funcional cuál debería ser el criterio real, o si el `PESO` es único
por agencia y el caso no se da nunca.

---

### 19. `Valor Prima` se convierte a número en el KNIME pero no se ingesta

> **Nodos:** `String Cleaner` **#86** (11 columnas) y `String to Number` **#87** (12 columnas)

`#87` incluye `Valor Prima`, que `#86` no limpia. La columna no la usa ningún nodo posterior de
AGENCIAS, así que `nb_ingesta_fuentes` no la carga y el notebook no la convierte.

**Sin acción**, pero queda registrado por si BANCA MAS sí la necesita.

---

### 20. Dos nodos del lienzo no tienen equivalente en el notebook

| Nodo | Qué hace | Por qué no está |
|------|----------|-----------------|
| `Column Filter` **#201** | Descarta `COD_PRODUCTO_Arr[0]` y `COD_PRODUCTO_Arr[2]` del Cell Splitter `#200` | El notebook solo materializa `Arr[1]`, que es la única que usa el join `#191`. Las otras nunca se crean. |
| `GroupBy` **#231** | `Count(FECHA_APERTURA)` agrupado por `Family`, colgado de `#112` | Es un nodo terminal: no tiene salida hacia ningún otro nodo. Sirve de control visual en el lienzo. |

**Sin acción.**

---

### 21. Los paneles de columnas del `#227` y del `#407` traen dos entradas obsoletas

> **Nodos:** `Number to String` **#227** (y su gemelo **#340**) y `String to Number` **#407**

Cruzando los dos paneles se obtiene una partición limpia de las 16 columnas de salida — el del
`#227` solo lista numéricas y el del `#407` solo texto, y entre los dos cubren las 16 sin
solaparse (salvo `ATTAINMENT_QUANTITY_PARTIAL__C`, que en BANCA MAS pasa por texto en el `#405`
y vuelve a entero en el `#407`).

Pero dos entradas contradicen a los nodos que las alimentan:

| Columna | Dice el panel | Dice el nodo que la alimenta |
|---------|---------------|------------------------------|
| `ROLLUP_TO__C` | numérica | El `#458` deja `CODIGOEMPLEADO` en **texto**, y de ahí sale `CODIGO_JEFE_AGN` |
| `BRANCH_UNIT_CODE__C` | texto | `COD_AGENCIA` está declarada **`long`** en el File Reader `#1` |

Es el mismo comportamiento ya documentado en los Column Filter, que siguen listando `FECHA_FIN`,
`FECHA_CORTE` y `FECHA_INICIO` mucho después de que el `#412` las renombró: **KNIME arrastra las
listas del diálogo sin refrescarlas**.

**Decisión tomada:** las dos se entregan como **texto**, porque es lo que necesita el consumidor.
El SP cruza `BRANCH_UNIT_CODE__C` contra `SAFC_BRANCH_UNIT.Branch_Unit_Code__c` y
`ROLLUP_TO__C` contra `SAFC_USER.CODIGO_EMPLEADO__C`, los dos campos de texto en Salesforce, y
además el `#458` es explícito en dejar el código de empleado como texto.

Queda fijado en la celda **Contrato de tipos con el SP** de
[nb_union_carga_logros.ipynb](nb_union_carga_logros.ipynb): 5 columnas numéricas y 11 de texto.

**Confirmar** con quien reconstruya el SP que puede prescindir de los `TRY_CONVERT(FLOAT, ...)`
sobre las cuatro medidas y del `CAST(CAST(ACCOUNT_NUMBER__C AS BIGINT) AS NVARCHAR(20))`, que
existen solo porque hoy el dato entra desde un Excel.

---

### 22. El `#463` / `#462` — RESUELTO

> **Nodos:** `String Manipulation` **#463** (AGENCIAS) y **#462** (BANCA MAS), agregados en el
> `.knwf` del 25/08/2026. Van entre el filtro final (`#455` / `#456`) y el Concatenate `#457`.

```
replaceChars($ROLLUP_TO__C$, ".0", "")
```

Quita el sufijo `.0` que arrastra el código de empleado. **Confirmado con el equipo funcional:
el nodo devuelve `10203` para una entrada `10203.0`** — o sea reemplaza la subcadena `".0"`, no
carácter por carácter.

**El error estuvo en la primera implementación del notebook**, que lo tradujo como
`regexp_replace(col, "[.0]", "")`. Esa expresión borra cada `.` y cada `0` por separado y dejó
4.322 de 13.479 filas con el código alterado: `10203` quedaba en `123`. Corregido a:

```python
F.regexp_replace(F.col("ROLLUP_TO__C"), r"\.0", "")
```

**De dónde viene el `.0`**, verificado contra los archivos de `fuentes/`:

| Archivo | Columna | Terminan en `.0` |
|---------|---------|-----------------:|
| `MAESTRO CONSOLIDADO.xlsx` | `CODIGOEMPLEADO` | 0 de 1.477 |
| `MAESTRO CONSOLIDADO.xlsx` | `CODIGODELJEFEINMEDIATO` | 0 de 1.453 |
| **`Base_productividad.csv`** | **`CODIGODELJEFEINMEDIATO`** | **30.439 de 30.447 (99,97%)** |

El sufijo no viene del maestro sino del CSV de la base, donde el código del jefe está escrito
como decimal (`5511.0`, `28158.0`). El `#463` lo limpia al final del flujo.

**Sugerencia para el equipo funcional:** convendría tipar bien esa columna en el origen en vez de
parchearla al cierre. Hoy la ingesta la carga como `int`, lo que ya resolvería el `.0`, pero el
`#463` se implementa igual por fidelidad al workflow.

### 23. `PERFIL` cambió de entero a texto en el File Reader

> **Nodo:** `File Reader` **#1**, en el `.knwf` del 25/08/2026

`PERFIL` pasó de `java.lang.Integer` a `java.lang.String`. Es la columna que el `#177` renombra
a `ACCOUNT_NUMBER__C`, o sea una de las 16 de salida.

Aplicado en `nb_ingesta_fuentes` (`COLS_base_productividad`) y en el contrato de tipos de
`nb_union_carga_logros`, que pasa de 5 numéricas y 11 de texto a **4 y 12**.

Hay que **recargar `base_productividad`** para que el cambio tenga efecto.

En el mismo nodo, `Porcentaje a Penalizar` pasó de `Double` a `Integer`. Esa columna no la usa
ningún nodo del flujo y no se ingesta, así que no se hizo nada.

---

### 24. `Estrategia_TC` trae caracteres invisibles en el origen

> **Nodos:** `Rule-based Row Filter` **#408** (AGENCIAS) y **#409** (BANCA MAS)

La regla es `$Estrategia_TC$="RRVAL"` con `include = false`: descarta esas filas.

En `base_productividad` esa columna está nula en 46.997 filas y tiene valor en **5**. Las 5 dicen
`RRVAL`, pero **miden 7 caracteres, no 5**: traen dos caracteres invisibles.

```sql
SELECT `Estrategia_TC`, LENGTH(`Estrategia_TC`) AS largo, COUNT(*) AS filas
FROM `ARCHIVOS_CARGA_LOGROS`.`base_productividad`
GROUP BY `Estrategia_TC`, LENGTH(`Estrategia_TC`)
```

| `Estrategia_TC` | largo | filas |
|-----------------|------:|------:|
| NULL | | 46997 |
| `RRVAL` | 7 | 5 |

El File Reader de KNIME los recorta al leer, así que allá `="RRVAL"` sí coincide y las descarta.
Nuestra ingesta no recorta, la comparación fallaba y las 5 filas se colaban hasta la salida.

Se resolvió normalizando en la comparación, no en la ingesta, porque es la única columna afectada
—las otras 15 de salida cuadran al 100% contra la corrida de referencia:

```python
~(F.regexp_replace(F.col("Estrategia_TC"), r"\s+", "") == "RRVAL")
| F.col("Estrategia_TC").isNull()
```

**Vigilar.** Si aparecen más columnas con este problema, conviene recortar en `crear_tabla` al
ingestar en vez de parchear nodo por nodo.
