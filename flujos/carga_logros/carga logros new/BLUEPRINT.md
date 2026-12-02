# Blueprint — Migración CARGA_LOGROS_BI (KNIME → Fabric/PySpark)

Documento de contexto del flujo **CARGA_LOGROS_BI**: qué es, cómo se parte en notebooks, qué
reglas implementa cada uno y cómo se conectan. Fecha del documento: 2026-10-22. Basado en la
lectura de los 3 notebooks, el `.knwf` extraído y el `BLUEPRINT.md` general de `SETI\flujos`.

Este flujo **no está** en el `BLUEPRINT.md` general (`SETI\flujos\BLUEPRINT.md`, que cubre
Seguros, Referidos, Refinanciamiento, Banca Más y Declinaciones DAU). Sigue sus mismas
convenciones de archivos, pero tiene sus propios patrones (ver sección 5).

## 1. Qué hace el flujo

Toma la base de productividad de agencias y banca más, la cruza con maestros (empleados,
productos Salesforce, catálogo de familias, entregas de tarjeta) y genera el archivo de **logros
por producto** que se carga a **Salesforce** (objeto `Product2 achievement`). Salida: 16 columnas
con el esquema de Salesforce.

Resultado de la última corrida KNIME (referencia de validación): AGENCIAS 3.830 filas +
BANCA MAS 244 filas = **4.074 filas × 16 columnas**.

## 2. Arquitectura: 4 notebooks, 3 en esta carpeta

```
nb_ingesta_fuentes   (no está en la carpeta — ver sección 7)
        │   carga CSV/Excel de origen → ARCHIVOS_CARGA_LOGROS.*
        ├──→ nb_carga_logros_agencias_hn    → salida_agencias   ─┐
        ├──→ nb_carga_logros_banca_mas_hn   → salida_banca_mas  ─┼→ nb_carga_logros_union_data_hn
        │                                                         │        → salida_carga_logros (+ CSV)
```

`agencias` y `banca_mas` no dependen entre sí y pueden correr en paralelo. `union_data` corre al
final.

| Archivo | Rol | Nodo KNIME equivalente |
|---|---|---|
| `CARGA_LOGROS_BI (1).knwf` / `.svg` | Workflow original (zip) y su export visual. Fuente de verdad de las reglas. Carpeta extraída: `CARGA_LOGROS_BI/`. Tiene 314 nodos en el lienzo raíz y 347 conexiones; última edición 2025-05-08. | — |
| `nb_carga_logros_agencias_hn.ipynb` | Rama AGENCIAS | Nodos `#1`…`#455`, Concatenate `#222` |
| `nb_carga_logros_banca_mas_hn.ipynb` | Rama BANCA MAS (gemela de agencias) | Nodos `#306`…`#456`, Concatenate `#321` |
| `nb_carga_logros_union_data_hn.ipynb` | Une las dos ramas | Concatenate `#457` + Excel Writer `#230` |

Versión 1.0 de los tres: 2026-08-21, autores Jose Julián Sanabria y Juan de Dios Camacho (SETI SAS).

## 3. Tablas (todas en el esquema `ARCHIVOS_CARGA_LOGROS`, salvo indicación)

### Fuentes (cargadas por `nb_ingesta_fuentes`)
| Tabla | Contenido | Origen KNIME |
|---|---|---|
| `base_productividad` | Base del flujo (productividad por empleado/producto) | Reader `#1` / `#306` |
| `paf_originacion_agn` | Etapa de gestión de PAF | `#385` / `#392` |
| `carga_de_logros` | Gestiones (alimenta Financiamientos y Débitos Automáticos) | `#61` / `#287` |
| `peso_puesto` | Jerarquía de puestos (hoja `PESO PUESTO`) | Excel `MAESTRO CONSOLIDADO.xlsx` |
| `familia_productos` | Catálogo Family / Tipo | Excel `familia de productos.xlsx`, `Hoja1` |
| `SAFC_PRODUCT` | Productos Salesforce | CSV `PRD - Export - Product2.csv` |
| `SAFC_USER` | Usuarios Salesforce | `#226` / `#446` |
| `sc_entregas_tc` | Entregas de tarjeta | CSV `Salesforce - SC - ENTREGAS TC.csv` |
| `ARCHIVOS_KNIME.maestro_consolidado` | Maestro de empleados (hoja `MAESTRO`). **Otro esquema**, ya cargado por otro proceso. | Excel `MAESTRO CONSOLIDADO.xlsx` |

Las dos ramas leen exactamente las mismas 9 fuentes (verificado por los autores contra los
readers del `.knwf`).

### Intermedias (staging, puntos de control; ningún proceso posterior las consume)
`stg_agn_fase1`, `stg_agn_carga_logros`, `stg_agn_fase2`, `stg_agn_fase3` y las equivalentes
`stg_bm_*`. Se escriben con overwrite.

### Salidas
| Tabla | Escribe | Persistencia |
|---|---|---|
| `salida_agencias` | nb agencias | overwrite + `overwriteSchema` |
| `salida_banca_mas` | nb banca_mas | overwrite + `overwriteSchema` |
| `salida_carga_logros` | nb union_data | overwrite + `overwriteSchema` |
| CSV `Files/ARCHIVOS_CARGA_LOGROS/salida_carga_logros_<yyyymmdd>.csv` | nb union_data | utf-8-sig, separador `,`; reemplaza la hoja `TODO` del Excel de KNIME |

## 4. Reglas de negocio por fase (idénticas en agencias y banca más salvo lo marcado)

Los dos notebooks tienen la misma estructura de 8 fases; solo cambia la numeración de nodos.

1. **Fase 1 — Base y fechas.**
   - Metanodo `FECHAS` (`#106` agencias / `#341` banca más) + `Mes Anterior` (`#32`): agrega
     `FECHA_FIN`, `FECHA_CORTE`, `FECHA_INICIO`. `FECHA_CORTE` = hoy; `FECHA_INICIO` = día 1 del
     mes de hoy; `FECHA_FIN` = día 31 del mes de (hoy − 9 días). Formato `yyyy-MM-dd 00:00:00`.
   - LEFT JOIN con `paf_originacion_agn` (quita prefijo `GESTION-`) para traer la etapa de
     gestión; solo aplica a `SUBPRODUCTO = PAF`, que además fuerza `SUBPRODUCTO2 = "PAF"`.
   - Limpieza de importes (11 columnas): quita `-` y `,`, vacío → NULL, cast a double.
   - `MONEDA` normalizada (USD/EUR/HNL), pero `CURRENCYISOCODE` se fija siempre en `HNL`.
   - Filtro: descarta filas sin `FECHA_APERTURA`.
   - `ATTAINMENT_QUANTITY(_PARTIAL)__C = 1` si PRODUCTO ∈ {Tarjeta Adicional, Tarjeta de Crédito,
     Debito Automatico}.
   - `ATTAINMENT_AMOUNT__C` = `MONTO_LOGRO_PARCIAL__C` = `Valor_Considerar_VCP` si PRODUCTO ∈
     {CDs / Plazos Fijos, Cuentas Cheques / Corriente, Extrafinanciamiento, Pensiones, Pil Turbo,
     Préstamos, Prestamos Emprendedor, SEGUROS, Penalizacion Seguros}.
   - `Numero_cuenta` se antepone con `00000` (queda texto).
   - Excluye `Estrategia_TC = RRVAL` (normalizando 2 caracteres invisibles que trae la ingesta).
   - Renombra `FECHA_*` → `START_DATE__C`, `END_DATE__C`, `LAST_REPORT_DATE__C`.
2. **Fase 2 — Jefe de agencia.** Del `maestro_consolidado` descarta `COMENTARIO` que contenga
   "Vacaciones" (distingue mayúsculas; hoy no descarta a nadie). INNER JOIN con `peso_puesto`, y
   por `CODIGOAGENCIAT24` se toma el empleado de **menor `PESO`** → `CODIGO_JEFE_AGN`. Desempate
   por `CODIGOEMPLEADO` (KNIME no lo define; allá gana el orden del archivo). LEFT JOIN a la base
   por `COD_AGENCIA`.
3. **Fase 3 — Filtros de rama y familia.** Metanodo `Filtros Temp` (`#236` / `#304`) con 3 filtros
   en cadena. **Es lo que separa las dos ramas:**

   | Filtro | AGENCIAS | BANCA MAS |
   |---|---|---|
   | `PUESTO` ∈ {EJECUTIVO DE NEGOCIO BANCA MAS ATENCION A COLABORADORES, EJECUTIVO DE NEGOCIOS BANCA MAS} | **Descarta** (conserva nulos) | **Conserva solo estos** (nulo se cae) |
   | `COD_EMPLEADO` nulo | descarta | descarta |
   | `PRODUCTO` ∈ {Cliente Digital, Cliente Nuevo Bca +, Cuenta Referida} | descarta | descarta |

   Luego `upper`+`trim` en PRODUCTO/SUBPRODUCTO/SUBPRODUCTO2 de ambos lados, LEFT JOIN con
   `familia_productos` para traer `Family` y `Tipo`, y relleno de `Family`/`Tipo` para
   TARJETA DE CRÉDITO (→ Tarjetas de Crédito / Cantidad) y SEGUROS (→ Seguros / Monto).
4. **Fase 4 — Tronco común.** `SAFC_PRODUCT` filtrado `IsActive = "true"` (`df_39`/`df_260`,
   cacheado); `df_38`/`df_259` = lo mismo sin el texto `TAD` en `ExternalId` (solo rama H).
5. **Fase 5 — Cabeceras.** Cada sub-rama filtra por `Family`; algunas hacen un join previo
   (Financiamientos: INNER con `carga_de_logros`; Débitos Automáticos: LEFT) o derivan `LOGO` (3
   primeros caracteres de `Grupo_Afinidad`). Entregas de tarjeta: `ALTA NUEVA` alimenta la rama A;
   `ALTA ADICIONAL` (deduplicado por 15 columnas) alimenta la rama H.
6. **Fase 6 — 8 sub-ramas**, una función `build_rama_*()` cada una:

   | Rama | Familia | Puerto | Particularidad |
   |---|---|---|---|
   | G | Seguros | 1 | `PENALIZACION SEGUROS` reasigna `Family`; `COD_PRODUCTO` toma la etapa de gestión (sin `EG-`) si existe |
   | F | Pensiones | 2 | Join por `Description`; `Name` = coalesce(Name, SUBPRODUCTO2) |
   | D | Préstamos | 3 | Join por segundo elemento de `COD_PRODUCTO` (split `-`) = `ExternalId` |
   | B | Financiamientos | 4 | Regla `#229` reclasifica `Nombre_de_Gestion` (Extrafinanciamiento / Intrafinanciamiento / PIL Turbo) |
   | C | Familia de Productos (Débitos Automáticos) | 5 | INNER JOIN por `SUBPRODUCTO2 = Name` |
   | A | Tarjetas de Crédito | 6 | Join por `LOGO = ProductCode` + join con entregas `ALTA NUEVA` |
   | H | Tarjetas de Crédito Adicional | 7 | Parte de `df_38`; dos joins; antepone `00000` a cuenta; sale con 13 columnas |
   | E | Pasivos | 8 | Filtro `Cumple Minimo Requerido`; descarta filas con ambos montos nulos |

   Reglas repetidas, como helpers: `add_rollup_to_c()` (`ROLLUP_TO__C` = jefe inmediato si
   `COD_AGENCIA = COD_AGENCIA_MAESTRO`, si no `CODIGO_JEFE_AGN`), `add_request_number_blank()`,
   `select_existentes()` (Column Filter que ignora columnas inexistentes) y `finalize_branch()`
   (Column Resorter + Filter a las 16 columnas de `FINAL_SCHEMA_ORDER`).
7. **Fase 7 — Concatenate** (`#222` / `#321`): `unionByName(allowMissingColumns=True)` en el
   orden de puertos 1→8 (Seguros, Pensiones, Préstamos, Financiamientos, Familia, A, H, Pasivos).
8. **Fase 8 — Cola.** Cast de `BRANCH_UNIT_BUSINESS_MEMBER__C` a texto → descarta sin
   `ACCOUNT_NUMBER__C` → LEFT JOIN a `SAFC_USER` activos por `Codigo_Empleado_c` para traer
   `Username` → descarta sin `Username` → descarta sin monto **y** sin cantidad → quita la
   subcadena `.0` de `ROLLUP_TO__C`.

### Diferencias de BANCA MAS respecto a AGENCIAS (las únicas)
| Dónde | AGENCIAS | BANCA MAS |
|---|---|---|
| Filtro de puestos (Fase 3) | descarta los 2 puestos | conserva solo esos 2 |
| Rama A (Tarjetas) | — | nodo `#405`: `ATTAINMENT_QUANTITY_PARTIAL__C` queda vacío si `TARGET` ∉ (7,13,14) (nulo ⇒ vacío); luego `#407` lo devuelve a int |
| Rama E (Pasivos) | exige `Cumple Minimo Requerido` **y** `Valor_Considerar_VCP` no nulo | solo `Cumple Minimo Requerido`; nodo `#404`: `MONTO_LOGRO_PARCIAL__C` vacío si `TARGET` ∉ (13,14); `#406` lo devuelve a double |
| Tabla de salida | `salida_agencias` | `salida_banca_mas` |

## 5. Convenciones de este flujo (distintas al BLUEPRINT general)

- **Sin `fechaProceso_p`.** La fecha de corte es `date.today()` (equivale a
  `use_default_exec_time = true` del nodo KNIME). No hay parámetro de pipeline ni `ancla`.
- **Sin columna `Fecha_Proceso`** en las salidas (el general la exige para sus 4 flujos).
- Parámetros solo `ESQUEMA` y `ESQUEMA_KNIME` en la primera celda.
- `spark.sql.caseSensitive = true`: `PRODUCTO` y `Producto` son columnas distintas en el workflow.
- Variables nombradas por número de nodo KNIME (`df_95`, `v_23`…) y celdas con `[KNIME: N x M]`
  para comparar conteos contra la corrida de referencia.
- Persistencia siempre overwrite (patrón "overwrite puro" del general).
- Cada notebook abre con 3 celdas markdown (descripción, control de cambios) — igual que la
  convención 2.6 del general.

## 6. Validación pendiente de cierre

Los conteos de referencia del KNIME están en los `print` (AGENCIAS 3830, BANCA MAS 244, total
4074, base 9409 filas tras fase 1, 112 agencias con jefe, etc.). Los propios notebooks anotan que
el extracto actual en Fabric difiere del de KNIME (p. ej. `#412`: 13.203 vs 9.409 filas), así que
no se debe esperar coincidencia exacta con 4074 sin un extracto de la misma corrida.

## 7. Observaciones al leer el código (no verificadas contra datos; para decidir)

1. **Fecha inválida en `FECHA_FIN`.** `v_27 = (hoy − 9 días)[0:8] + "31"` arma un día 31 para
   cualquier mes. Con meses de 30 días (o febrero) `strptime` lanza `ValueError`. Ej.: hoy =
   2026-10-05 → 2026-09-26 → `"2026-09-31"`. Confirmar cómo lo resuelve KNIME y si el notebook
   falla en esos días.
2. **Celda de reparación en agencias.** La celda 115 de `nb_carga_logros_agencias_hn` hace
   `DROP TABLE` y borra la carpeta de `salida_agencias` en el lakehouse `…_silver` (solución a un
   `_delta_log` corrupto). Si corre en el pipeline, destruye la salida en cada ejecución; debería
   quedar fuera del flujo normal. Banca más no la tiene.
3. **Mensaje de ruta incorrecto** en `union_data` (celda 18): escribe en
   `Files/ARCHIVOS_CARGA_LOGROS` pero imprime `Files/SALIDAS/`. Además usa `toPandas()` sobre
   toda la tabla.
4. **Destino final sin definir.** `union_data` indica que el destino definitivo (en KNIME, un
   Excel local en el escritorio) está pendiente — referencia el "punto 7 de
   `pendientestecnicos.md`", archivo que **no existe en esta carpeta**.
5. **`nb_ingesta_fuentes` no está en la carpeta**, aunque los 3 notebooks dependen de él.
   Los orígenes de las 4 fuentes que antes no encontré están en los `File Reader` del `.knwf`:
   `base_productividad` = `Base de productividad Leydi.csv` (75 columnas, nodos `#1`/`#306`),
   `paf_originacion_agn` = `Salesforce - PAF Originación AGN.csv` (`#385`/`#392`),
   `carga_de_logros` = `Salesforce - Para Carga de Logros.csv` (`#61`/`#287`) y
   `SAFC_USER` = `PRD - Export - User.csv` (189 columnas, `#226`/`#446`). Las columnas completas de
   cada fuente están en `Diccionario_Datos_Carga_Logros.xlsx`. Ojo: los nombres del archivo
   (`MONTO LPS`, `Gestión: Número de Gestión`, `Codigo_Empleado__c`) difieren de los del lakehouse
   que usan los notebooks (`MONTO_LPS`, `Gestion_Numero_de_Gestion`, `Codigo_Empleado_c`).
6. **Rutas del KNIME apuntan a escritorios personales** (`C:\Users\HN17842\Desktop\Salesforce
   Greenfield\Entradas\…`). Las fuentes de Fabric deben reemplazar esas rutas y hoy dependen de
   que ingesta replique esos archivos.
7. **Tabla fuera del esquema.** `maestro_consolidado` se lee de `ARCHIVOS_KNIME`, no de
   `ARCHIVOS_CARGA_LOGROS`. Si esa tabla cambia de dueño o esquema, rompe ambas ramas.
8. **Desempate no determinista en KNIME.** El notebook agrega `CODIGOEMPLEADO` como desempate de
   jefe de agencia; si el resultado difiere del KNIME en alguna agencia, esa es la causa más
   probable.
9. **Rama A y rama de entregas:** el comentario del propio código pide confirmar con funcional el
   nombre de negocio de "Grupo Afinidad" como clasificador.
10. **Carpetas de otros proyectos adjuntas a la sesión** (`JOIN\Arquitectura\joinflower-api`:
    `sql`, `models`, `schemas`, `routers`) no tienen relación visible con este flujo y no se
    incluyeron en este documento. Si se conectan con CARGA_LOGROS, indícalo para documentarlas.

## 8. Qué hacer al retomar

1. Leer este documento y, para una regla puntual, ir al `.knwf` (zip; cada nodo es
   `Nombre (#id)/settings.xml`; el orden real está en `workflow.knime`).
2. Cualquier cambio de regla se hace **en los dos notebooks** (agencias y banca más) salvo que sea
   una de las diferencias de la sección 4; si no, se desalinean.
3. Tras editar: hacer backup del `.ipynb`, validar JSON, `ast.parse()` por celda y verificar uso
   antes de definición (método 2.7 del BLUEPRINT general).
4. No asumir mapeos ni reglas: validar con datos reales o preguntar (principio 2.11 del general).
