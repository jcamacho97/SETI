# BLUEPRINT — Linaje de tablas Offload (Andromeda → SQLPool)

> Documento de contexto para retomar el trabajo en cualquier sesión.
> Contexto inicial a **2026-10-20**. Autor del trabajo: Juan de Dios Camacho Rocha (con Claude). Última sesión documentada: **2026-10-27**, reconstrucción candidata de SWITCH con Codex (sección 14).
> Carpeta raíz: `C:\Users\CAA4746\Documents\SETI\Offload`

---

## 1. Propósito

Hay que **migrar y refactorizar los insumos de Offload** desde el servidor Andromeda hacia Fabric. **Aclaración del usuario (2026-10-20):** los archivos de mapeo dicen "SQLPool", pero el **destino final es el Lakehouse de Fabric**. **Estado real de la migración:** hasta ahora solo están migradas `ft_billpay` y `FT_RETIROS_FICOHSA` (BITENGO/Tengo); todas las demás siguen sin migrar, aunque tengan destino en el mapeo. Para saber qué migrar se construye el **linaje completo** de cada tabla: de qué tablas se alimenta, y de cuáles esas, hasta llegar a la **fuente cruda**.

Regla de Daniel: una tabla de **Andromeda (YSERA)** ya es fuente cruda y ahí se detiene el análisis. Una tabla del **servidor de BI** (BI, BI_BANCO, BITENGO, HNBN1BIPRDBD…) se construye con un script, así que hay que **bajar de nivel** hasta llegar a Andromeda.

## 2. Personas y roles

| Persona | Rol en el tema |
|---|---|
| Juan de Dios Camacho Rocha | Usuario. Mapea el linaje; trabajó las queries base y el Excel. |
| Daniel Alexander Ramirez Gomez | Define la metodología y el flujo. Valida la migración en el Fabric de migración de datos. Sube el drawio a la carpeta Offload. |
| Jose Jonnathan Morales Contreras | Mapea junto con Juan. Dice que hará doble chequeo de todo. Reportó que no le aparece el workspace. |
| Claudia | Dueña de las queries base de Offload ("los queries que trabaja Claudia"). |
| Kurt (en la transcripción aparece como "Kurt", "Cort" y "CURP") | A quien se le piden los scripts de construcción de tablas del servidor de BI. |

> La transcripción es automática y tiene errores. Se asume que "CURP", "Cort" y "Kurt" son la misma persona.

## 3. Reunión con Daniel (16-oct-2026, 13 min)

Fuente: `sesiones\mapeo tablas.docx` (transcripción, sin tablas ni comentarios).

**Metodología acordada**
1. **Nivel 1**: sacar los `FROM`/`JOIN` de las queries base y documentarlos.
2. **Nivel 2**: para cada tabla del servidor de BI, ver cómo se construye. Si no tenemos el script, **se le pide a Kurt**.
3. Repetir nivel 3, 4… hasta llegar a la fuente cruda (Andromeda).
4. Dibujar el linaje en draw.io y **colorear** (como se hizo en el proyecto de Productividad, pero allá era por pipeline y acá es **por tabla**).
5. En el Excel, **pintar de verde** las tablas ya mapeadas para ir depurando.

**Prioridad.** Empezar por lo más difícil: **`MOVIMIENTOS_TXNS_CAJA_2018`** y **`BASE_APERTURAS_26`**. Daniel dice que son lo "más grueso y delicado" del proyecto y que al mapearlas se colorea casi todo el Excel. Las demás tablas son directas (ya tienen equivalente en el pool); solo hay que hacer doble check de si se usan o no. Sugirió repartirse: uno aperturas y el otro transacciones caja.

**Otras notas**
- Las tablas **en gris** del Excel probablemente están en un nivel 3 o 4 del linaje. Daniel cree que son de un nivel muy bajo, salvo que se usen para otro proyecto (**usuario digital**).
- Daniel hizo el análisis solo hasta el nivel 1 y no lo documentó gráficamente porque el proyecto se suspendió.
- Sobre la tabla de transacciones caja dijo que se construye con "esos 89 scripts". Es dudoso (puede ser "8 o 9"): la carpeta tiene **14** archivos .sql.
- Mencionó la **extracción de Tengo** y el framework ("para que vayan trabajando con el framework") y que cargaría el drawio a la carpeta Offload.
- Juan confirmó que las queries 01 a 05 de TxnsCaja se alimentan una a otra y que desde la 06 se alimenta `TXNS_CAJA_2018`. Daniel lo reconfirmó.

**Diagrama de Daniel (ejemplo ilustrativo, los nombres son genéricos)**

```
SQL1..SQLN (scripts que construyen la tabla)
TRX_CAJA_2018 ─┬─ TBLANDROM1   (fuente cruda)
               ├─ TBLANDROM1   (fuente cruda)
               ├─ TBLANDROMN   (fuente cruda)
               ├─ TBL_BI1 ─┬─ TBLANDROM4
               │           └─ TBL_BI2 ─┬─ TBLANDROM5
               │                       └─ TBL_BI3 ── TBLANDROM5
               └─ TBL_BI2 (hoja)
```

## 4. Capa 1: queries base (carpeta raíz)

Son 8 archivos .sql y representan el **nivel 1** del linaje.

| # | Archivo | Qué hace | Tablas que lee |
|---|---|---|---|
| 1 | `1- TRX PAGO TC v2 JUN17 -Dashboard Offload (V+).sql` | Pagos de tarjeta de crédito (Vision Plus) | `BI.[ALCANCE\caerazo].TASAS_HN_2`, `YSERA.HNBNK_FIDATA.VPSATPT`, `…VPSATGT`, `BI.VISION_PLUS_HN.CAT_TRANSACCIONES`. Comentada: `YSERA.DWHOUSE.FUNDS_TRANSFER` |
| 2 | `2- QUERY TRANSACCIONES POR AGENCIA (OFFLOAD).sql` | Transacciones por agencia | `BI_BANCO.MIS_BI.MOVIMIENTOS_TXNS_CAJA_2018`, `YSERA.HNBNK_T24.DEPT_ACCT_OFFICER`, `…CUSTOMER_LEGAL_ID_MV`, `BI_BANCO.DBO.BASE_APERTURAS_26`, y consultas sueltas a `YSERA.EROS.USERS` y `RAGNAROS.EROS.TRANSACCIONES`. Comentada: `BASE_APERTURAS_24` |
| 3 | `3- QUERY ATM.sql` | Transacciones ATM (switch) | `YSERA.HNBNK_T24.ITXN_SWITCH`, `YSERA.SWITCH.SWITCH`, `BI.VISA_TRIMESTRAL.CAT_PROCESSING_CODE`, `CAT_CODIGO_RESPUESTA`, `CAT_RED_EMISOR` (dos veces, alias RA y RE) |
| 4 | `4- Corresponsal_TENGO-KC 1.sql` | Corresponsal Tengo | `BITENGO.ASTRADTS.dbo.ft_billpay`, `FT_RETIROS_FICOHSA`. Comentado: `INSERT INTO BI.DBO.BASE_CORRESPONSAL_FICOHSA_TENGO` |
| 5 | `5- QUERY REMESAS - GutoFF 1.sql` | Remesas por canal | `BI_BANCO.MIS_BI.DASHBOARDREMESAS` |
| – | `BCO_Dashboard Omnicanal - v4 PAIS.sql` | Dashboard Omnicanal (Interbanca) | 22 tablas de la BD `HN_Ficohsa_ICBanking_WP4` (la query fija la BD con `USE`; `AuditLog` y `BrowserUserAgents` son de `…_WP4_Logging`; "Interbanca" es el nombre del Excel de mapeo, no de la query): Users, Sites, Subsidiaries, SiteTypes, UserStatus, AuditLog, BackendLog, Channels, TermsAndConditions, Actions, TaskBatches, TaskStatus, Features, MigrationBinnacle, BackOffice.Agencies/Officers/AuditLog, SelfRegistrations, UserSecurityDevicesByChannel, SecurityDevices, PushNotificationsTokens, BrowserUserAgents |
| – | `Transacciones BackendLog PagosMultipleRecaudo1.sql` | Montos por operación desde el log (XML en `REQUEST`/`Response`) | `HN_Ficohsa_ICBanking_Log_2026.dbo.BackendLog_05` (mayo 2026, `BackendLogStatusId = 0`) |
| – | `Transacciones BackendLog PagosMultipleRecaudo2.sql` | Igual, solo servicio `PayTaxesBulletins` | `HN_Ficohsa_ICBanking_Log_2026.dbo.BackendLog_05` |

Otros archivos de la raíz:
- `TablasAMigrarAndromeda.xlsx`: lista oficial de tablas a migrar. Hoja `Andromeda`, columnas: tabla Andromeda, tabla SQLPool, notas.
- `TablasInterbancaMapeo.xlsx`: mapeo Interbanca → SQLPool con proyecto que la usa (Productividad agencias, Offload, usuario digital, Tableros portales).
- `0- CAT_SARA_SkillsNew_Daniel.xlsx`: catálogo de skills/funcionalidades (SARA) y su nombre en DB Offload y DB Canales. No es de tablas, es de apoyo.
- `CanalesReportes.drawio`: diagrama de Canales. No se verificó su relación con el flujo de Daniel.

## 5. Nivel 2: cómo se construye `MOVIMIENTOS_TXNS_CAJA_2018`

Carpeta `TxnsCaja\TxnsCaja` (14 archivos). Todas las salidas intermedias van a `MIS_BI.MIS_BI.*` en Andromeda.

```
FUENTES CRUDAS (YSERA.DWHOUSE / STAGE1.HNBNK_T24)
 TELLER, TELLER_LOCAL_REF, TELLER_FINANCIAL_SERVICES_LOCAL_REF, TELLER_TRANSACTION_DESC_MV_V01,
 FT_TXN_TYPE_CONDITION_DESCRIPTION_MV_V01, LATAM_AG_CONTRACT_DESCRIPTION_MV, PCM03ABM_A, PCM10ABM_A
                        │
 [01] ──► MOVIMIENTOS_AGN00 ──► MOVIMIENTOS_AGN01  (ventanilla)
                                      │  [03] UPDATE: agencia (TBL_AGENCIAS_2018M9), FLAG_TXNS, cliente (BD_CLIENTE_SS)
FUENTES: FUNDS_TRANSFER, FUNDS_TRANSFER_LOCAL_REF, TFS_LOCAL_REF, ACCOUNT_MASTER_HIS, TEMPO_CTAS_PRE
 [02] ──► AGN03 → AGN04 → AGN05 → AGN05_1 → AGN05_2 → AGN06 ──► MOVIMIENTOS_AGN07
                                                                    │ [04] (crea AGN08 desde AGN07: comentado)
                                                                    ▼       UPDATE como en 03
                                                              MOVIMIENTOS_AGN08
 [05] copia AGN01 y AGN08  ANDROMEDA_BUENO.MIS_BI.MIS_BI  ──►  BI_BANCO.MIS_BI   (filtro ANIO 2026, MES 3)
 [06] INSERT AGN01 ─┐
 [07] INSERT AGN08 ─┴──► BI_BANCO.MIS_BI.MOVIMIENTOS_TXNS_CAJA_2018  ◄── [08] y [P4] UPDATE (agencias / FLAG_TXNS)
```

| Archivo | Qué hace |
|---|---|
| `SQLQ-01-TXNS_CAJA_MES_VDWH_P1.sql` | Hace DROP de AGN00, AGN01, AGN06, AGN07, AGN08, AGN_COD, AGN_COD1. Crea AGN00 (Teller, fechas 20260301–20261231) y AGN01 (con descripciones, cobranzas y cliente por tarjeta). |
| `SQLQ-02-TXNS_CAJA_MES_VDWH_P2.sql` | Funds Transfer: AGN03 → AGN04 → AGN05 → AGN06 → AGN07. Borra de AGN03 los `CAL_INPUTTER` de canales automáticos (ATM, remesas…). Crea `AGN_COD` y `AGN_COD1` como auxiliares permanentes. |
| `SQLQ-03-ANDRO-ARREGLANDO_P1TNXSAGN.sql` | UPDATE sobre AGN01: agencia, FLAG_TXNS (reglas por `TRANSACTION_CODE`), CLASIFICACION_CLIENTE. |
| `SQLQ-04-ANDRO-ARREGLANDO_P2TNXSAGN.sql` | Igual sobre AGN08. El `SELECT INTO AGN08 FROM AGN07` y el `ALTER TABLE` están **comentados**. Al final borra filas con `CAL_INPUTTER` nulo. |
| `SQLQ-ANDRO-ARREGLANDO_P2TNXSAGN.sql` | Versión anterior de la 04 (solo se confirmó que usa `TBL_AGENCIAS_2018M9`; no se leyó completa). |
| `SQLQ-05-Tableau-copiando tablas de andromeda a tableau.sql` | Copia AGN01 y AGN08 de Andromeda a BI_BANCO (DROP + SELECT INTO). |
| `…_conteo.sql` | Conteos por día de AGN01 y AGN08 para validar. |
| `SQLQ-06-…001.sql` / `SQLQ-07-…002.sql` | INSERT en `MOVIMIENTOS_TXNS_CAJA_2018` desde AGN01 / AGN08 de BI_BANCO, con `Pre_Post` (corte 2018-09-26). |
| `SQLQ-08-…003.sql` | ~90 UPDATE manuales con nombre, zona, latitud y longitud de agencias por `CODIGO_AGENCIA`; UPDATE de zona desde `BI_BANCO.dbo.TBL_ZONA_AGENCIAS`; UPDATE de nombre y clasificación desde `BI_BANCO.dbo.BASE_IDENTIFICICAR_AGENCIAS_AD` (línea 334). |
| `SQLQ-TXNS_ARREGLANDO_CONSOLIDADO P4.sql` | UPDATE de `FLAG_TXNS` a `TXNS_REL_GIROSB`. Consulta `BI_BANCO.dbo.TXNS_AGENCIAR2`. |
| `SQLQ-01…05` en general | No hay SQL dinámico. Fechas fijas a 2026. |

Las 06, 07, 08, P4 y la copia 04 solo se revisaron por búsqueda de las tablas de la lista, no línea por línea.

## 6. Resultado del cruce contra `TablasAMigrarAndromeda`

Archivo de trabajo actual: **`TablasAMigrarAndromeda_con_uso.xlsx`** (hoja `Andromeda`, 89 filas de datos, filas 2 a 90).
Columnas: A tabla Andromeda, B tabla SQLPool, C notas, **D** query(s) donde se usa, **E** qué hace, **F** tipo de uso.

**Tablas de la lista que se usan en TxnsCaja (14 filas)**

| Tabla | Queries | Uso |
|---|---|---|
| TELLER, TELLER_LOCAL_REF | 01 | Lectura |
| TELLER_TRANSACTION_DESC_MV_V01 | 01 | Lectura |
| TELLER_FINANCIAL_SERVICES_LOCAL_REF | 01, 02 | Lectura |
| FT_TXN_TYPE_CONDITION_DESCRIPTION_MV_V01 | 01 (se carga y no se usa), 02 | Lectura |
| LATAM_AG_CONTRACT_DESCRIPTION_MV | 01, 02 | Lectura |
| FUNDS_TRANSFER, FUNDS_TRANSFER_LOCAL_REF | 02 | Lectura |
| ACCOUNT_MASTER_HIS (2 filas: 22 y 58) | 02 | Lectura |
| TBL_AGENCIAS_2018M9 | 03, 04, ANDRO-P2 | Lectura (para UPDATE) |
| MOVIMIENTOS_TXNS_CAJA_2018 (fila 83) | 06, 07, 08, P4 | **Escritura** (destino final) |
| DEPT_ACCT_OFFICER (filas 15 y 57) | 08 | Solo comentada |

**Queries base 1–5 contra la lista (tras las filas que agregó el usuario)**

| Query | Tablas en la lista con SQLPool | En la lista **sin** destino SQLPool |
|---|---|---|
| 1 | VPSATPT, VPSATGT | TASAS_HN_2, CAT_TRANSACCIONES |
| 2 | DEPT_ACCT_OFFICER, CUSTOMER_LEGAL_ID_MV | MOVIMIENTOS_TXNS_CAJA_2018 y BASE_APERTURAS_26 (dicen "Query"), EROS.USERS, RAGNAROS.EROS.TRANSACCIONES |
| 3 | SWITCH → `RE_ARC_HO_OIT_F.SWITCH` | ITXN_SWITCH, CAT_PROCESSING_CODE, CAT_CODIGO_RESPUESTA, CAT_RED_EMISOR |
| 4 | – | ft_billpay, FT_RETIROS_FICOHSA |
| 5 | – | DASHBOARDREMESAS |

## 7. Hallazgos y pendientes

1. **Filas en gris del Excel** (sin SQLPool, "no encontramos cómo se carga" o "servidor de BI"): `TBL_AGENCIAS_2018M9` (fila 10), las 8 de `HNBN1BIPRDBD.BD_BANCO` (46 a 53), `EROS.USERS` (59) y `ITXN_SWITCH` (61). Son las que hay que bajar de nivel pidiéndole el script a Kurt.
2. **Faltan en la lista** `PCM03ABM_A` y `PCM10ABM_A` (YSERA.DWHOUSE), usadas por 01 y 02. En la 01 aportan `COD_UNICO`, que entra al `CLIENT_ID` de AGN01.
3. **Tablas locales sin origen conocido**, leídas pero no generadas aquí: `MIS_BI.TEMPO_CTAS_PRE`, `MIS_BI.BD_CLIENTE_SS`, `BI_BANCO.dbo.TBL_ZONA_AGENCIAS`, `BI_BANCO.dbo.BASE_IDENTIFICICAR_AGENCIAS_AD`. (`BI_BANCO.dbo.TXNS_AGENCIAR2` solo aparece en un `SELECT TOP 10` exploratorio, no es insumo.)
4. **AGN08 no se crea** en ningún script activo; su creación (04) está comentada y la 01 la borra al inicio. Hay que aclarar el orden real de ejecución.
5. **`BASE_APERTURAS_26`** (prioridad 2 de Daniel): no hay script en la carpeta; la query 2 solo la lee. Falta pedirlo a Kurt y desglosarla.
6. **Omnicanal**: 10 de sus 22 tablas están en el Excel de Andromeda (filas 71 a 80); el resto está en `TablasInterbancaMapeo.xlsx`. `BackOffice.AuditLog` no aparece en ninguno de los dos. `BackendLog` de Omnicanal es `WP4.dbo.BackendLog` (bajo `USE`), distinta de `BackendLog_05` (Log_2026) del mapeo, y no está en el mapeo. "Origen cerrado" para estas tablas es un supuesto propio, no una regla dicha por Daniel; `MigrationBinnacle` figura en el mapeo con la columna SQLPool vacía (18 registros). Las 5 marcadas "(sin SQLPool)" en el diagrama: `AuditLog` (de `…_WP4_Logging`), `PushNotificationsTokens` y `MigrationBinnacle` están en el mapeo con la columna SQLPool **vacía**; `BackendLog` y `BackOffice.AuditLog` **no están** en el mapeo. `TaskStatus` sí tiene destino (`HN_INT_CR_DWH_F.TaskStatus`). Ver preguntas abiertas en la sección 11.
7. **Duplicados en la lista**: `BASE_APERTURAS_26` (filas 68 y 84), `TASAS_HN_2`, `CAT_TRANSACCIONES`, `ACCOUNT_MASTER_HIS`, `CUSTOMER`, `DEPT_ACCT_OFFICER` y `TASA_CAMBIO_COMPRA`, con distinto prefijo de servidor.
8. **Próximos pasos de la reunión**: repartirse `BASE_APERTURAS_26` y `TXNS_CAJA_2018`; pedir scripts a Kurt por nivel; dibujar el linaje en draw.io; pintar de verde en el Excel; Daniel sube su drawio y revisa el workspace de Jose.

## 8. Qué se hizo en las sesiones con Claude (cronológico)

1. Extraer tablas de las queries 1–4 de la raíz → `Tablas_Queries_1-4_vs_Migracion.xlsx`.
2. Extraer, por cada query 01–05 de TxnsCaja, las tablas de origen y las que genera → `TxnsCaja\TxnsCaja\Tablas_Queries_01-05_TxnsCaja.xlsx` (hojas Resumen y Detalle).
3. Responder si esas queries alimentan o tocan tablas de la lista: leen muchas, **no escriben** en ninguna; la cadena llega a `MOVIMIENTOS_TXNS_CAJA_2018` por 05, 06 y 07.
4. Agregar a la lista las columnas D, E y F (copia `…_con_uso.xlsx`), cubriendo los 14 .sql de TxnsCaja.
5. El usuario agregó filas 69 a 90; se recalcularon todas.
6. Leer la transcripción de la reunión con Daniel, revisar todas las queries base y escribir este blueprint.
7. **Tarea acordada con Daniel**: Excel de linaje nivel por nivel, partiendo de las queries base de la raíz hasta el último insumo (`Linaje_por_niveles_Offload.xlsx`, ver sección 9). El usuario hará el diagrama de flujo a partir de ese Excel.
8. A petición del usuario, Claude también generó un **diagrama del linaje** (`.drawio` y `.png`): una franja por query base, una columna por nivel, flechas con el script y colores por estado. La cadena de `TXNS_CAJA_2018` (Q2) llega al nivel 11. Se explicó por qué `MOVIMIENTOS_AGN01`/`AGN08` aparecen dos veces: son **dos copias en servidores distintos** (la de BI_BANCO, nivel 2, y la de Andromeda `MIS_BI.MIS_BI`, nivel 3), unidas por el script 05.
9. El usuario pidió el diagrama en **Visio (.vsdx)**. La primera versión se armó desde cero y Visio la rechazó; la segunda se reconstruyó sobre un paquete real de Visio (ver sección 9).
10. El usuario notó que Q6 (Omnicanal) salía como un solo cuadro "22 tablas": se **desplegaron las 22 tablas** (86 cuadros y 80 flechas en total) y se marcaron las 5 sin SQLPool.
11. El usuario preguntó por qué `MigrationBinnacle` figuraba "sin SQLPool", por qué no se mencionaba `TaskStatus` y por qué se decía "Interbanca". Al revisar el código se corrigieron errores propios (siguiente subsección) y se explicó la situación en lenguaje simple (sección 11).
12. **Cambio de criterio de colores y rutas** (a petición del usuario): el verde "Fuente cruda / Interbanca (cerrado)" se sustituyó por el **estado de migración**. Una primera versión usó seis colores y el usuario aclaró que quería **solo tres estados**. Quedó así: verde = **Migrada**, rojo = **No migrada** y gris = **Comentada o sin uso** (no aplica); las queries base van en azul (en esa versión "Migrada" significaba "tiene destino en el mapeo"; ver la corrección más abajo). "Pendiente: pedir script a Kurt" y "Validar: sin destino en el mapeo" **no son colores**: son el texto de la tercera línea de algunos cuadros rojos. (Hubo también una etiqueta "Sigue: hay script, bajar de nivel" para las tablas intermedias; **el usuario pidió quitarla** y ahora esas tablas van sin texto.) Cada cuadro muestra la ruta completa, el nombre de la tabla y, si corresponde, el texto del estado. Las tablas de Andromeda llevan ahora la **ruta completa `ANDROMEDA_BUENO.<base>.<esquema>.<tabla>`** (antes decía "(Andromeda)" o se omitía el servidor). Se asume que `ANDROMEDA_BUENO` es el nombre del servidor de Andromeda visto desde BI (así lo escribe el script 05 y la lista de migración) y que los scripts 01 a 04, que usan `[MIS_BI].[MIS_BI]` o `[YSERA]` sin servidor, se ejecutan en Andromeda. El Excel de linaje ganó la columna **Estado de migración** con tres valores: Migrada / No migrada / Comentada o sin uso.
    - Efecto: las fuentes cerradas **sin destino** pasan a rojo ("Validar: sin destino en el mapeo"): las 5 de Omnicanal (`AuditLog`, `BackendLog`, `MigrationBinnacle`, `PushNotificationsTokens`, `BackOffice.AuditLog`), `BackendLog_05` (Q7 y Q8) y `PCM03ABM_A`/`PCM10ABM_A`. Las tablas intermedias que se reconstruyen con scripts (AGN00 a AGN08, etc.) también salen en rojo, sin texto, porque no están en la lista de migración (decisión mía para respetar los tres estados).
    - **Corrección posterior (el criterio de "Migrada" estaba mal):** yo había marcado "Migrada" a toda tabla con destino en el mapeo (33 relaciones). El usuario aclaró que **solo están migradas `ft_billpay` y `FT_RETIROS_FICOHSA`** y que el destino final es el Lakehouse de Fabric. Desde entonces "Migrada" = ya migrada (solo esas dos, quedan en verde con el texto "Migrada: ya migrada a Fabric"); las 33 con destino en el mapeo pasan a rojo. Primero llevaban la etiqueta "Por migrar: tiene destino en el mapeo"; **el usuario pidió quitarla**, así que esas tablas salen en rojo **sin texto** (en el diagrama, solo llevan texto las rojas sin destino, pendientes de script o derivadas que siguen).
    - La palabra "SQLPool" se reemplazó por **"destino en el mapeo"** en textos del Excel y del diagrama; la columna del Excel se llama "Destino según el mapeo (dice SQLPool; destino final: Lakehouse de Fabric)". El nombre de cada tabla en el Lakehouse todavía no está documentado.
    - Resultado actual en el Excel (81 relaciones): **2 migradas** (las de Tengo), **74 no migradas** (33 por migrar con destino en el mapeo, 17 en la lista sin destino, 9 que no están ni en la lista ni en el mapeo y 15 derivadas que siguen) y **5 comentadas o sin uso**. El diagrama las pinta en tres colores: verde, rojo y gris.
13. **Ajustes de etiquetas:** (a) se quitó la etiqueta "Sigue: hay script, bajar de nivel" de las tablas intermedias; (b) el usuario mostró que las etiquetas de script de las flechas (`script 06`, `07`, `08`…) quedaban en la mitad del recorrido, sobre el tronco vertical, y no junto a su flecha, así que se movieron a pocas unidades antes de la punta de cada flecha en el `.drawio`, el `.png` y el `.vsdx`.

**Aclaración de roles (confirmada por Daniel y por el usuario).** Las queries de la **carpeta raíz** son las **queries base** (nivel 1). Los scripts de **`TxnsCaja\TxnsCaja`** son los que **construyen `MOVIMIENTOS_TXNS_CAJA_2018`**, es decir, son el "cómo se construye" de una tabla que la query 2 consume. No son queries base.

**Errores míos corregidos**
- El primer cruce no reconocía filas de la lista con texto extra (`-- MAPEADO…`) ni sin esquema. Se marcó "No" por error a `TBL_AGENCIAS_2018M9`, `MOVIMIENTOS_TXNS_CAJA_2018`, `BASE_APERTURAS_26`, los `CAT_*`, `TASAS_HN_2` y `CAT_TRANSACCIONES`. Se regeneraron ambos Excel.
- Tras insertar filas, la fila 68 conservaba datos de otra tabla. Se recalcularon todas las filas.
- `BackOffice.AuditLog` salía "en lista" por coincidir solo con el nombre `AuditLog` (otra tabla). Se corrigió la coincidencia.
- **Omnicanal (Q6):** se había escrito que la base de datos de sus tablas "no está indicada en la query". Es falso: la query fija la BD con `USE HN_Ficohsa_ICBanking_WP4` (y `…_WP4_Logging` para `AuditLog` y `BrowserUserAgents`).
- El prefijo `Interbanca.<tabla>` usado en Excel y diagrama era una etiqueta inventada; se reemplazó por la ruta real `HN_Ficohsa_ICBanking_WP4.dbo.<tabla>`.
- `BackendLog` de Omnicanal se había emparejado sin base con `BackendLog_05` (Log_2026) del mapeo. Son tablas distintas; la de Omnicanal queda en `WP4.dbo.BackendLog` y no está en el mapeo.
- La primera versión del `.vsdx` tenía un `FaceName` con atributos no válidos y le faltaban hojas de estilo, `windows.xml` y propiedades del documento; Visio la rechazó.

**Método de cruce.** Se normalizan corchetes y mayúsculas, se ignoran servidor y base de datos, y se compara `esquema.tabla`. Si la lista trae solo el nombre, se compara por nombre. Se descartan notas tras `--`. Para distinguir código activo de comentado se eliminan `--` y `/* */` (anidados). Falsos positivos descartados: `CUSTOMER` (es columna) y `TRANSACCIONES` (aparece en comentarios).

## 9. Índice de archivos generados

| Archivo | Contenido |
|---|---|
| `Offload\Tablas_Queries_1-4_vs_Migracion.xlsx` | Tablas de las queries base 1–4 y si están en la lista |
| `Offload\TxnsCaja\TxnsCaja\Tablas_Queries_01-05_TxnsCaja.xlsx` | Origen y destino de TxnsCaja 01–05, con validación contra la lista |
| `Offload\TablasAMigrarAndromeda_con_uso.xlsx` | Lista de migración con uso en TxnsCaja (columnas D–F) |
| `Offload\Linaje_por_niveles_Offload.xlsx` | **Entregable de la tarea de Daniel.** Hojas: `Linaje por niveles` (81 relaciones padre → insumo desde las 8 queries base, con las columnas `Estado de migración` y `Estado del linaje`), `Pendientes para Kurt` (17 tablas sin script o sin SQLPool), `Fuentes crudas (cerradas)` (39 fuentes y si faltan en la lista) y `Leyenda y método`. |
| `Offload\Diagrama_linaje_Offload.drawio` y `.png` | Diagrama del linaje (columnas = niveles, una franja por query base, tres colores por estado de migración: verde = ya migrada (hoy solo las dos de Tengo), rojo = no migrada, gris = comentada o sin uso; las queries en azul; el título recuerda que el destino final es el Lakehouse de Fabric). Se genera a partir del Excel de linaje; el `.drawio` es editable. Omnicanal (Q6) muestra sus 22 tablas, una por cuadro (86 cuadros y 80 flechas en total); todas en rojo; solo llevan texto ("Validar: sin destino en el mapeo") las que no tienen destino en el mapeo. Cada cuadro tiene tres líneas: ruta completa en gris, tabla en negrita y el estado. |
| `Offload\Diagrama_linaje_Offload.vsdx` | Mismo diagrama para Visio (191 formas, página de 57 x 44 pulgadas). La primera versión (armada desde cero) la rechazó Visio ("formato no válido o dañado", y en escritorio salía en blanco). La segunda se reconstruyó sobre el paquete real de Visio de la plantilla `media.vsdx` de la librería `vsdx`, reemplazando solo las páginas; una librería externa (`vsdx`) la abre y cuenta las formas, pero **aún no está confirmado que Visio la abra**. Alternativa: abrir el `.drawio` en draw.io y usar Archivo > Exportar como > VSDX. |
| `Offload\Procedencia_MOVIMIENTOS_AGN08.drawio` y `.png` | Diagrama aparte con la procedencia de `ANDROMEDA_BUENO.MIS_BI.MIS_BI.MOVIMIENTOS_AGN08` (19 tablas, 8 niveles): cada tabla solo se conecta con sus propios insumos. Se hizo porque en el diagrama principal las flechas de AGN01 y AGN08 comparten el mismo tronco hacia el nivel 4 y AGN08 parece alimentarse de tablas que son de AGN01 (PCM10ABM_A, FT_TXN_TYPE…). Insumos reales de AGN08: `AGN07` (SELECT INTO comentado en SQLQ-04, línea 31), `TBL_AGENCIAS_2018M9` y `BD_CLIENTE_SS`. |
| `Offload\GPS_Bitacora_Offload.xlsx` | **GPS / bitácora semanal de trabajo** (no es parte del linaje). Hojas: `GPS diario` (**una fila por franja**, Mañana y Tarde de 4 h cada una, sin partir las horas), `Resumen por día` (suma automática y aviso si una franja no suma 4 h) y `Cómo usar y supuestos`. Precargado del 15-oct al 20-nov y, desde el 2026-12-01, hasta el 30-nov (sección 19). Lo que no consta en archivos se **dedujo** (reunión del 16, pasos acordados con Daniel) y la columna "Base del dato" lo dice: Registrado, Mixto o Deducido. |
| `Offload\sharepont\Informe_comparacion_SharePoint_vs_CSV.xlsx` | Informe de la comparación de los tres CSV de catálogos contra las listas de SharePoint (sección 15). Hojas: `Resumen`, un `Detalle` por lista, `Diferencias` y `Calidad de datos`. |
| `Offload\sharepont\comparar_sharepoint_vs_csv.py` | Script que generó ese informe (lee SharePoint por Graph, solo lectura). Importa `sp_conexion.py` desde `SETI\flujos\Mapeos-SHAREPOINT`. |
| `Offload\sharepont\Instrucciones_conexion_OFFL_DEV.md` | Instrucciones de conexión al sitio `OFFL_DEV` (sección 15) |
| `Offload\TABLA_SWITCH\` (`queries\`, `csv\`, `codigo\`, `docs\`) | Reconstrucción de la SWITCH y del reporte ATM (secciones 14 y 16). `codigo\nb_switch_minima_ATM.py` construye `CAN_OFF_MOV_ATM.SWITCH_HND`; `codigo\nb_reporte_atm.py` reproduce la segunda consulta de `3- QUERY ATM.sql`; `codigo\nb_tengo.py` reproduce `4- Corresponsal_TENGO-KC 1.sql` (sección 17). |
| `Offload\TXNS_CAJA_01_05\` | Cinco notebooks de Fabric, uno por script de `TxnsCaja\TxnsCaja` (`nb_txns_caja_01.ipynb` a `nb_txns_caja_05.ipynb`) y `test_nb_txns_caja_01_05.py` (prueba local con datos sintéticos; no se lleva a Fabric). Sección 19. |
| `Offload\GPS_Bitacora_Offload.bak_20261130.xlsx` y `BLUEPRINT.bak_20261201.md` | Respaldos previos a la actualización del 2026-11-30 / 2026-12-01 |
| `Offload\BLUEPRINT.md` | Este documento |

Los scripts de Python que generaron los Excel están en la carpeta temporal de la sesión (`C:\Users\CAA4746\AppData\Local\Temp\claude\c--Users-CAA4746-Documents-SETI-Offload\0d512365-7598-496b-95b7-27598e86acbe\scratchpad`) y pueden desaparecer. Si hace falta, se recrean con el método de la sección 8.

## 10. Glosario

- **Andromeda / YSERA**: servidor fuente cruda (T24, Vision Plus, etc.).
- **Servidor de BI**: servidor donde viven BI, BI_BANCO, BITENGO, HNBN1BIPRDBD; sus tablas se construyen con scripts.
- **SQLPool / destino en el mapeo**: nombre que usan las listas (columna B de `TablasAMigrarAndromeda`, mapeo de Interbanca) para la tabla de destino. El destino final real es el **Lakehouse de Fabric**; por eso este documento y el Excel de linaje hablan de "destino en el mapeo".
- **Linaje**: cadena de tablas desde el resultado hasta la fuente cruda.
- **AGN00…AGN08**: tablas `MOVIMIENTOS_AGN##` intermedias de TxnsCaja.
- **TFS**: Teller Financial Services.
- **Interbanca**: nombre que usa `TablasInterbancaMapeo.xlsx` para las tablas de canales digitales (Users, Sites, AuditLog…). En la query de Omnicanal no aparece esa palabra: las tablas están en la BD `HN_Ficohsa_ICBanking_WP4`.
- **Mapeo / "sin SQLPool"**: una fila de `TablasInterbancaMapeo.xlsx` o de `TablasAMigrarAndromeda.xlsx` dice a qué tabla de SQLPool va cada tabla. "Sin SQLPool" significa que esa celda está vacía o que la tabla no figura en la lista; no prueba que no se vaya a migrar.
- **Fuente cerrada (CERRADO)**: tabla donde termina el análisis de linaje. Para Andromeda es regla de Daniel; para las tablas de Omnicanal es un supuesto propio.
- **Migrada / No migrada**: criterio del diagrama. **Migrada = ya fue migrada** (hoy solo `ft_billpay` y `FT_RETIROS_FICOHSA`, verde). **No migrada** = todo lo demás (rojo), y, si falta algo, su texto lo dice: "Pendiente: pedir script a Kurt" o "Validar: sin destino en el mapeo". Las demás rojas (con destino en el mapeo o intermedias que se reconstruyen con scripts) van sin texto. **Comentada o sin uso** = gris. Tener destino en el mapeo no equivale a estar migrada.

## 11. Preguntas abiertas (para Daniel / Kurt)

| # | Para | Pregunta |
|---|---|---|
| 1 | Daniel | `MigrationBinnacle` figura en `TablasInterbancaMapeo` con la columna SQLPool vacía (18 registros) y la query la usa. ¿Se migra? ¿Cuál es su destino? |
| 2 | Daniel / Kurt | `BackendLog` (WP4.dbo, de Omnicanal) y `BackOffice.AuditLog` no están en el mapeo. ¿Se agregan? `AuditLog` y `PushNotificationsTokens` están con SQLPool vacío. |
| 3 | Daniel | En el script 04 el `SELECT INTO AGN08 FROM AGN07` está comentado y la 01 borra AGN08. ¿Cómo se crea AGN08 y en qué orden se ejecutan 01 a 08? |
| 4 | Kurt | Scripts de construcción de: `TBL_AGENCIAS_2018M9`, `BD_CLIENTE_SS`, `TEMPO_CTAS_PRE`, `TBL_ZONA_AGENCIAS`, `BASE_IDENTIFICICAR_AGENCIAS_AD`, `BASE_APERTURAS_26`, `DASHBOARDREMESAS`, `TASAS_HN_2`, `CAT_TRANSACCIONES`, los tres `CAT_*` de VISA y las dos de BITENGO (`ft_billpay`, `FT_RETIROS_FICOHSA`). |
| 5 | Daniel | `PCM03ABM_A` y `PCM10ABM_A` (YSERA.DWHOUSE) se usan en 01 y 02 pero no están en la lista. ¿Deben entrar? |
| 6 | Daniel | `EROS.USERS` e `ITXN_SWITCH` están en la lista sin destino ("No encontramos cómo se carga"). ¿Qué hacer con ellas? |
| 7 | Daniel | En la reunión dijo "89 scripts" para `TXNS_CAJA_2018`; la carpeta TxnsCaja tiene 14. ¿Hay más scripts fuera de esa carpeta? |
| 8 | Daniel | ¿Es correcto tratar las tablas de Omnicanal (BD WP4) como origen cerrado? Es un supuesto propio. |
| 9 | Juan | `RAGNAROS.EROS.TRANSACCIONES` (query 2, otro servidor): ¿se usa o es una consulta exploratoria? |
| 10 | Juan | ¿Abre bien el `.vsdx` en Visio? Si no, exportar el `.drawio` desde draw.io a VSDX. |
| 11 | Daniel | El mapeo dice "SQLPool" pero el destino final es el Lakehouse de Fabric: ¿cómo se llama cada tabla en el Lakehouse? ¿Los nombres del mapeo (`HN_T24_HO_DWH_F.TELLER`, etc.) siguen valiendo? |
| 12 | Juan | Confirmar la fecha y el destino exacto de la migración de `ft_billpay` y `FT_RETIROS_FICOHSA`, y si hay otras tablas ya migradas que falten por marcar en verde. |

## 12. Cómo retomar y notas de colaboración

**Para retomar**
1. Leer este documento y abrir `Linaje_por_niveles_Offload.xlsx` (hoja `Pendientes para Kurt`).
2. Si llegan scripts nuevos de Kurt: agregar filas al nivel siguiente en la hoja `Linaje por niveles` (padre = tabla que se construye, insumo = tablas del script) y cambiar el estado a CERRADO o SIGUE.
3. Si cambia `TablasAMigrarAndromeda_con_uso.xlsx` o el mapeo de Interbanca, repetir el cruce con el método de la sección 8 y regenerar Excel y diagramas.
4. Cuando una tabla quede mapeada, pintarla de verde en la lista (acuerdo con Daniel).

**Notas de colaboración**
- El usuario prefiere explicaciones en **lenguaje simple** y en español; pidió reformular una tabla técnica que no entendió.
- El usuario construye su propio diagrama de flujo con las queries base, pero también pidió uno generado, en draw.io y en Visio.
- Si un Excel está abierto en el equipo del usuario, Windows impide sobrescribirlo (`PermissionError`). Pedir que lo cierre o guardar con otro nombre.
- El `.sql` de Omnicanal no es UTF-8 (parece Windows-1252): al leerlo, los acentos salen como caracteres raros. No se comprobó la codificación de los demás.

## 13. Fabric: metadatos de ingesta de `HN_T24_HO_DWH_F.USER`

*Sesión del 2026-10-26. Es un frente distinto al linaje: aquí se registra una tabla para que el framework de Fabric la ingeste hacia el Lakehouse.*

### Qué se pidió
Armar los `INSERT` de la tabla `HN_T24_HO_DWH_F.USER` (especificada en `Archivo_Control.xlsx`) para las tablas de metadatos de Fabric, una por cada archivo de la carpeta `Tablas Fabric Bitacora` (menos el archivo de control). Esos archivos son `.xlsx` (el usuario los llamó csv) y cada uno es un ejemplo de lo que ya hay en la tabla con ese nombre.

### Reglas dadas por el usuario
- **`Audit_Id` = 2500** para este esquema. Si se agrega otra tabla del esquema, 2501, 2502…
- **`Source_System_Id` = 25** para este esquema (`HN_T24_HO_DWH_F`).
- Se sigue el patrón observado en los registros existentes: `Audit_Id` = `Logic_Id` (2303, 2400, 2401), así que `logic_id` también es 2500.

### Carpeta `Tablas Fabric Bitacora`
| Archivo | Qué es |
|---|---|
| `Archivo_Control.xlsx` | Control del proyecto, 4 hojas: `Andromeda` (la lista de migración con columnas de uso), `BD_CLIENTE_SS` (linaje de esa tabla en 5 niveles), `QuerysTnxCaja` (resumen de los scripts 01 a 05) y `Detalle Tablas Migradas` (tablas ya migradas) |
| `[metadata].[source_system].xlsx` | Ejemplo de la tabla de sistemas fuente (SARA = 23, TENGO = 24) |
| `[metadata].[ingestion_logic].xlsx` | Ejemplo de la lógica de ingesta (2303 SARA, 2400 y 2401 Tengo) |
| `[metadata].[audit_config].xlsx` | Ejemplo de la configuración de auditoría (2303, 2400, 2401) |
| `[metadata].[load_scheduling].xlsx` | Ejemplo de la programación de cargas (Schedule 29 = SARA, 30 = TENGO) |

La hoja `Detalle Tablas Migradas` del archivo de control trae la fila de la tabla nueva: origen `sqlpooldwhandr01`, esquema origen `HN_T24_HO_DWH_F.USER`, motor SQL Server, conexión `cnx_sqlpool_prd_dwh_sqladminuser` (id `733b7877-1a61-44ed-a3a6-5730cc158279`), destino esquema `HN_T24_HO_DWH_F`, tabla `USER`, **fecha de migración FULL 2026-10-26**. *(Corrección posterior: esa fecha es la de registro; la carga de `USER` todavía se estaba depurando por el error de sintaxis y los corchetes en el destino, así que se considera "en migración", no confirmada. Ver el incidente más abajo.)*

### Scripts creados (ejecutar en este orden)
| Orden | Archivo | Inserta en | Valores principales |
|---|---|---|---|
| 1 | `01_insert_source_system.sql` | `[metadata].[source_system]` | `Source_System_Id` 25, `Source_System` `HN_T24_HO_DWH_F`, `Country` `HND`, `Connection_Id` `733b7877-…`, `Engine_Name` `sqlserver` |
| 2 | `02_insert_ingestion_logic.sql` | `[metadata].[ingestion_logic]` | `logic_id` 2500, `source_system_id` 25, `source_schema` `HN_T24_HO_DWH_F`, `source_table` `USER`, `target_schema` `HN_T24_HO_DWH_F`, `load_type` `Full`, `created_by` `juan.camacho@ficohsa.com` |
| 3 | `03_insert_audit_config.sql` | `[metadata].[audit_config]` | `Audit_Id` 2500, `Logic_Id` 2500, `Configuration_Version` 1, `Approval_Status` `PENDING`, `Is_Active` 1, `Is_Reprocess` 0, `Priority` 1 |
| 4 | `04_insert_load_scheduling.sql` | `[metadata].[load_scheduling]` | `Schedule_Id` 31, `Source_System_Id` 25, `Daily`, días `1,2,3,4,5,6,7`, `Exclude_Holidays` 1, ventana 00:00:00 a 23:59:59 |

Cada script declara sus valores al inicio con `DECLARE`, tiene un `IF NOT EXISTS` (se puede ejecutar dos veces sin duplicar) y termina con un `SELECT` de verificación. Se comprobó por código que las columnas de cada `INSERT` coinciden con la cabecera del `.xlsx` correspondiente y que el número de valores es el correcto (5, 21, 11 y 10).

### Supuestos (confirmar antes de ejecutar)
1. **`Source_System` = `HN_T24_HO_DWH_F`**: se deduce de que TENGO usa su esquema destino como nombre.
2. **`target_lakehouse` = `lh_canales_offload_bronze_dev`**: es el que usan 2400 y 2401. SARA usa `…_prd`, y la conexión de esta tabla se llama `…_prd_…`, así que puede que corresponda `prd`. Es un `DECLARE` en `02`.
3. **`Schedule_Id` = 31**: siguiente a 29 y 30. Si la columna es `IDENTITY`, hay que quitarlo del `INSERT` (el script lo indica).
4. **Programación copiada de TENGO** (ventana 00:00 a 23:59:59). SARA usa 02:00 a 03:00.
5. **`Approval_Status` = `PENDING`** y `Approved_By` nulo, como los registros existentes.
6. Los tipos de datos reales de las columnas no se conocen (los `.xlsx` solo traen texto). Los `INSERT` usan literales que SQL Server convierte solos (`1`/`0` para bit, `SYSDATETIME()` para fechas).
7. `business_description` y las columnas de marca de agua, partición, filtro y llaves de merge van en `NULL`, como en las filas de Tengo.

### Cómo agregar otra tabla del mismo esquema
`Logic_Id` y `Audit_Id` = 2501 (luego 2502…), mismo `Source_System_Id` 25 y misma fila de programación. Hay una plantilla al final de `02_insert_ingestion_logic.sql`.

### Dato nuevo para el linaje
La hoja `BD_CLIENTE_SS` de `Archivo_Control.xlsx` ya documenta cómo se construye `MIS_BI.MIS_BI.BD_CLIENTE_SS`: `CUSTOMER_INFO_P04` ← `P03` ← `P02` ← `P01` ← fuentes crudas de `YSERA.HNBNK_T24` (CUSTOMER, CUSTOMER_LOCAL_REF, …), `YSERA.DWHOUSE`, `YSERA.HNBNK_FIDATA` (VPS*), Salesforce, `BI_BANCO` y `BITENGO`, más tres ramas (exclusiones, segmentación, seguros). Esto resuelve uno de los "pendientes de script": `BD_CLIENTE_SS` ya no depende de Kurt. **Falta reflejarlo** en el Excel de linaje y en el diagrama.

### Incidente 2026-10-26: el pipeline falla al leer `HN_T24_HO_DWH_F.USER`
**Error (lado Source del Copy):** `Parse error at line: 2, column: 21: Incorrect syntax near '.'` (`SqlErrorNumber=103010`, error propio del SQL pool de Synapse; el origen es `sqlpooldwhandr01`).

**Causa más probable (hipótesis, por confirmar):** `USER` es **palabra reservada de T-SQL**. El pipeline arma algo como `FROM HN_T24_HO_DWH_F.USER` (sin corchetes): `FROM ` ocupa 5 caracteres y `HN_T24_HO_DWH_F` 15, así que el punto cae en la columna 21, que es la que reporta el error. Las tablas de Tengo funcionan porque sus nombres no son reservados. Los `INSERT` de los scripts 01 a 04 guardan `USER` tal como figura en el archivo de control y no son la causa; faltó advertir de la palabra reservada al crearlos.

**Cómo confirmar:** (1) en el SQL pool, `SELECT TOP 1 * FROM HN_T24_HO_DWH_F.USER;` debería fallar igual; (2) `SELECT TOP 1 * FROM [HN_T24_HO_DWH_F].[USER];` debería funcionar; (3) abrir la actividad Copy fallida en Fabric y leer su Entrada para ver la consulta exacta.

**Opciones de arreglo:**
- **A (recomendada):** que el pipeline escriba el origen como `[esquema].[tabla]`. Es el arreglo de fondo y no afecta a las demás tablas.
- **B:** poner `[USER]` en `source_table` de `[metadata].[ingestion_logic]`. Riesgo: si el pipeline usa `source_table` también para nombrar la tabla destino en el Lakehouse, el nombre quedaría con corchetes. No se generó este `UPDATE`.
- **C:** crear en el SQL pool una vista con un nombre no reservado y apuntar `source_table` a ella; el nombre destino dejaría de ser `USER`.

**Script generado a pedido del usuario:** `05_update_source_table_USER.sql` aplica la opción B sobre `logic_id` 2500. Pone `source_table` = `[USER]` (la consulta del pipeline queda `FROM HN_T24_HO_DWH_F.[USER]`, sintaxis válida); trae una variante comentada que también pone corchetes al esquema, un respaldo previo y un bloque de reversa. **Pendiente:** ejecutarlo, volver a correr el pipeline y revisar que (1) el Source ya no falle y (2) la tabla destino se llame `USER` y no `[USER]`; si queda con corchetes, ejecutar la reversa y aplicar la opción A en el pipeline. Resultado todavía no confirmado.

**Resultado observado tras aplicar el script 05 (JSON de la actividad Copy, 2026-10-26):**
- **El origen quedó arreglado:** `sqlReaderQuery` = `SELECT *\nFROM HN_T24_HO_DWH_F.[USER]`.
- **Se cumplió el riesgo del destino:** los corchetes pasaron al sink. `folderPath` = `tmp/hn_t24_ho_dwh_f/[user]` y `fileNamePrefix` = `[user]_`. El pipeline usa `source_table` para nombrar el destino (en minúsculas) y la ruta de aterrizaje es `Files/tmp/<target_schema>/<tabla>`.
- **Estructura del pipeline (por los JSON):** (1) un Lookup llama a `[metadata].[sp_master_query_ingestion_logic]` con `Source_System` = `HN_T24_HO_DWH_F`, `Is_Reprocess` = false, `Reprocess_Tables` = `all`, `Data_Source` = null; (2) un Copy lee del SQL pool (conexión `733b7877-…`) con columnas extra `ingest_date` e `ingest_type` = `SCHEDULED` y escribe Parquet en `Files/tmp/...` del Lakehouse `lh_canales_offload_bronze_dev`. **El pipeline no crea esquema ni tabla**; la carga a `Tables` la haría un paso posterior (probablemente el notebook `NB_DAT_ING`, no revisado).
- **Lakehouse `lh_canales_offload_bronze_dev`:** tiene esquemas `dbo`, `sar` y `tengo` en `Tables` (en minúsculas), con `ft_billpay` y `ft_retiros_ficohsa` bajo `tengo`. El esquema `hn_t24_ho_dwh_f` todavía no existe.
- **Fallback si el notebook no crea el esquema:** `CREATE SCHEMA IF NOT EXISTS hn_t24_ho_dwh_f` en un notebook del Lakehouse.

**Pendientes:** (a) obtener el texto de `[metadata].[sp_master_query_ingestion_logic]` para poner `QUOTENAME` solo en la consulta del origen y revertir `source_table` a `USER` (así el destino queda `user`); (b) revisar `NB_DAT_ING` para ver si crea el esquema y de dónde saca el nombre de la tabla; (c) borrar la carpeta `Files/tmp/hn_t24_ho_dwh_f/[user]` si se llegó a crear.

### Segundo esquema: `HN_NAP_HO_MISBI_F.SC_VENTAS` (ids 26 y 2600)
*Sesión del 2026-10-26.* Mismo patrón que el esquema 25.

**Datos de la fila en `Archivo_Control.xlsx`, hoja `Detalle Tablas Migradas` (fila 5):** BD origen `sqlpooldwhandr02`, esquema origen `HN_NAP_HO_MISBI_F.SC_VENTAS`, motor SQL Server, conexión `cnx_sqlpool_prd_dwh_sqladminuser` (id `733b7877-…`, **el mismo del esquema 25**), esquema destino `HN_NAP_HO_MISBI_F`, fecha de migración FULL 10/26/2026.

**Scripts (ejecutar en este orden), en `Tablas Fabric Bitacora`:**
| Orden | Archivo | Valores principales |
|---|---|---|
| 1 | `HN_NAP_HO_MISBI_F_01_insert_source_system.sql` | `Source_System_Id` 26, `Source_System` `HN_NAP_HO_MISBI_F`, conexión `733b7877-…`, `sqlserver` |
| 2 | `HN_NAP_HO_MISBI_F_02_insert_ingestion_logic.sql` | `logic_id` 2600, `source_schema` `HN_NAP_HO_MISBI_F`, `source_table` `SC_VENTAS`, `target_schema` `HN_NAP_HO_MISBI_F`, `target_lakehouse` `lh_canales_offload_bronze_dev`, `Full` |
| 3 | `HN_NAP_HO_MISBI_F_03_insert_audit_config.sql` | `Audit_Id` 2600, `Logic_Id` 2600, `PENDING`, activo |
| 4 | `HN_NAP_HO_MISBI_F_04_insert_load_scheduling.sql` | `Source_System_Id` 26, diaria, 00:00 a 23:59:59; `Schedule_Id` calculado como el siguiente libre (MAX+1) |

Se comprobó por código que las columnas de los cuatro `INSERT` coinciden con las cabeceras de los `.xlsx` (5, 21, 11 y 10 valores). La siguiente tabla de este esquema usaría 2601.

**Diferencias con la tabla `USER`:**
- `SC_VENTAS` **no es palabra reservada**: `source_table` va **sin corchetes** y no hace falta el `UPDATE` del script 05.
- `target_lakehouse` ya no es un supuesto: el pipeline escribió en `lh_canales_offload_bronze_dev` con la tabla 2500.
- `Schedule_Id` ya no se fija en 32: se calcula para no chocar con el 31 del esquema 25.

**Observaciones sobre el archivo de control (por corregir o confirmar):**
1. La fila 5 trae `Nombre Tabla Destino` = `HN_NAP_HO_MISBI_F.SC_VENTAS` (con el esquema delante). En la fila de `USER` solo dice `USER`. Probablemente debería ser `SC_VENTAS`.
2. La BD origen es **`sqlpooldwhandr02`** y la de `USER` es `sqlpooldwhandr01`, pero ambas usan el mismo id de conexión. Confirmar que esa conexión llega a la BD 02; el id de conexión es lo único que guarda `[metadata].[source_system]`.
3. `Source_System` = `HN_NAP_HO_MISBI_F` es un supuesto por analogía con el esquema 25 (y con TENGO).

**Por qué importa `SC_VENTAS` para el linaje:** la hoja `Andromeda` del archivo de control (celda D70) documenta ahora la procedencia de `BASE_APERTURAS_26`: `9- QUERY APERTURAS` ← `CARTERAPASIVOS_FEB26` ← `CARTERAPASIVOS_XXX` ← `SC_VENTAS`, `CUSTOMER_LEGAL_ID_MV`, `CUSTOMER`, `DEPT_ACCT_OFFICER`, `ACCOUNT_MASTER_HIS`, `EROS.USERS`, `CAT_ZONAS_AGENCIAS`, `CAT_TIPO_CUENTA_PASIVOS`, `CAT_TARGET_DESCRIPTION` y `CAT_POSTING_DESCRIPTION`. Los nombres de esas dos últimas parecen cruzados con sus fuentes (`POSTING_RESTRICT_DESCRIPTION_MV` y `TARGET_DESCRIPTION_MV`); verificar. Esto responde en parte al pendiente 5 de la sección 7 (`BASE_APERTURAS_26` sin script) y **aún no está reflejado** en el Excel de linaje ni en el diagrama.

### Cambio de nombre del sistema fuente: `SQL_POOL` (2026-10-26)
El usuario pidió que los sistemas fuente 25 y 26 se llamen **`SQL_POOL`** (antes `HN_T24_HO_DWH_F` y `HN_NAP_HO_MISBI_F`; en su primer mensaje escribió `SQLPOOL` y lo corrigió a `SQL_POOL`). Estado visto en el resultado de `[metadata].[source_system]`: 23 SARA, 24 TENGO, 25 `HN_T24_HO_DWH_F`, 26 `HN_NAP_HO_MISBI_F`.

- **Script:** `06_update_source_system_name_SQL_POOL.sql` hace el `UPDATE` sobre los ids 25 y 26, con respaldo previo, verificación y reversa. Los scripts `01_insert_source_system.sql` y `HN_NAP_HO_MISBI_F_01_insert_source_system.sql` ahora insertan directamente `SQL_POOL`, para que una reejecución desde cero quede coherente.
- **Esto reemplaza el supuesto 1 de la lista de supuestos** (`Source_System` igual al esquema destino); el esquema destino sigue en `ingestion_logic.target_schema`, así que el aterrizaje en el Lakehouse (`hn_t24_ho_dwh_f`, `hn_nap_ho_misbi_f`) no cambia.
- **Riesgos que hay que revisar:**
  1. El Lookup del pipeline pasa `Source_System` = `HN_T24_HO_DWH_F` al procedimiento `[metadata].[sp_master_query_ingestion_logic]`. **Hay que cambiarlo a `SQL_POOL`**, o el Lookup no devolverá filas.
  2. Con `SQL_POOL`, una sola ejecución probablemente traerá las tablas de los dos sistemas (`USER` y `SC_VENTAS`). Depende del procedimiento, que no se ha visto.
  3. Si `Source_System` tiene restricción de unicidad, el segundo `UPDATE` fallará; habría que usar nombres distintos (por ejemplo `SQL_POOL_T24` y `SQL_POOL_MISBI`).
- **Pendiente:** ejecutar el script, cambiar el parámetro del pipeline y confirmar que el Lookup devuelve las filas esperadas. **Regla para el futuro:** antes de registrar una tabla, revisar que su nombre no sea palabra reservada de T-SQL (`USER`, `ORDER`, `GROUP`, `TABLE`, `KEY`, `INDEX`, `TRANSACTION`, etc.).

## 14. Sesión 2026-10-27: reconstrucción de `YSERA_SWITCH_SWITCH` desde CSV

### Solicitud y contexto confirmado por el usuario

El usuario pidió leer el blueprint, continuar documentando esta nueva sesión y reconstruir la query de `YSERA_SWITCH_SWITCH`. **El script original no existe**; hay que construirlo a partir de los archivos de `TABLA_SWITCH`. Las fuentes `tm_c2_ptlfx` y `tm_c2_tlfplus` ya están disponibles en el Lakehouse, esquema **`swt_hnd`**, según indicó el usuario. No se solicitó ni se ejecutó publicación en Fabric.

### Qué se revisó y qué se puede afirmar

| Archivo de `TABLA_SWITCH` | Filas | Columnas | Evidencia |
|---|---:|---:|---|
| `csv/YSERA_SWITCH_SWITCH.csv` | 20 | 67 | Resultado de referencia; todas las filas son POS, transacción 2022-07-30, captura 2022-07-29 |
| `csv/swt_hnd.tm_c2_ptlfx.csv` | 3 | 138 | Fuente con campos POS; transacciones 2026-04-22 |
| `csv/swt_hnd.tm_c2_tlfplus.csv` | 1.000 | 126 | Fuente de terminales; transacciones 2026-01-31 a 2026-02-02 |

Se leyó el blueprint completo y se revisó `3- QUERY ATM.sql`: su segunda consulta **consume** `[ANDROMEDA_BUENO].[YSERA].[SWITCH].[SWITCH]`; no la construye. La primera consume `YSERA.HNBNK_T24.ITXN_SWITCH`, que es otra tabla. No apareció un script de construcción de SWITCH en los SQL revisados.

**Hipótesis de reconstrucción:** proyectar POS y terminales a las mismas 67 columnas y concatenar las filas con `UNION ALL`. La correspondencia por campos sugiere esta separación; **no está demostrado que sea exactamente la lógica histórica**, ni que no existan filtros, conversiones, más fuentes o reglas de deduplicación.

- En 20/20 filas de referencia se cumple `prcode = t_cde + tran_t + t_from + tran_c` (concatenación). Para terminales se propone `t_cde + t_from + t_to`, pendiente de conciliar con una referencia ATM.
- Se propone `respcode = respbyte1 + respbyte2` para POS y `resp_byte1 + resp_byte2` para terminales, conservando tres dígitos.
- `seq_num` **no es una llave única**: tiene un duplicado en la muestra de 1.000 terminales. `dat_tim` es único dentro de cada muestra, pero eso no demuestra una llave global. No se elimina ningún registro automáticamente.
- **No hay fechas de transacción comunes** entre fuentes y resultado. No puede demostrarse igualdad fila a fila con estos CSV; el resultado de referencia tampoco incluye ATM.

### Entregables de esta sesión

| Archivo | Contenido |
|---|---|
| `TABLA_SWITCH/queries/01_reconstruir_switch_candidata.spark.sql` | Spark SQL para notebook de Fabric: crea la vista **temporal** `ysera_switch_switch_candidata` con 67 columnas, en el orden de la referencia, desde `swt_hnd.tm_c2_ptlfx` y `swt_hnd.tm_c2_tlfplus`. No publica ni reemplaza una tabla persistente. |
| `TABLA_SWITCH/queries/02_validar_switch_candidata.spark.sql` | Diagnósticos para ejecutar en la misma sesión: conteos, importes por moneda/día/estado/respuesta, códigos, campos sin regla, secuencias repetidas y tipos de terminal. |
| `TABLA_SWITCH/docs/RECONSTRUCCION_SWITCH.md` | Evidencia, mapeo de las 67 columnas, ejecución, diferencias de formato y reglas pendientes. |
| `TABLA_SWITCH/codigo/validar_switch.py` | Perfilador reproducible y ejecución opcional del SQL con Spark local (`--spark`), sin imprimir PAN, cuentas ni pistas. |
| `TABLA_SWITCH/docs/VALIDACION_SWITCH.json` | Resultado agregado de la validación sobre las muestras locales. |

### Resultado de validación y límites

La candidata se ejecutó con **PySpark 3.5.1 local y modo ANSI**: produjo **1.003 filas** (3 POS y 1.000 terminales), conservó las **67 columnas en el orden esperado** y evaluó todas las expresiones. Se verificaron códigos de estado/respuesta/proceso, importes calculados por moneda y preservación de filas; también se ejecutaron las **6 consultas de diagnóstico** del archivo 02. Esto valida ejecución y consistencia sobre las muestras; **no demuestra equivalencia con la tabla histórica ni ejecución en el entorno de Fabric**. El detalle reproducible está en `VALIDACION_SWITCH.json`.

**Reglas pendientes, explícitas en el SQL:**

1. `datein` y `timein`: no se conoce cómo decodificar los relojes de origen. Se dejan **NULL**, sin copiarlos de la fecha/hora de transacción.
2. `curn_cdb` y `cdbamt`: se dejan **NULL** por falta de regla de conversión. Aunque `cdbamt = tbill_amt` en 20/20 referencias, la moneda `curn_cdb` difiere de `tbill_crncy` en una fila.
3. `capdate`: hipótesis `autposdate` en POS y `postyy/postmm/postdd` en terminales. Confirmar contra las fechas de adquirente y emisor; afecta directamente al filtro del reporte Q3.
4. `txnamt`, `tbill_amt` y `tsetl_amt`: se propone **dividir entre 100**; confirmar unidad y exponente por moneda. `amt_2`, `amt_3`, `auth_conv` y `tlfcomi` quedan crudos.
5. `fecha_carga`: se propone `ingest_date` en `yyyyMMdd`. Las fuentes actuales se cargaron meses después de las transacciones; esa fecha de Fabric no demuestra la fecha de carga original de Andromeda.
6. `terminal = ATM` para TLFPLUS es provisional; la muestra incluye `term_typ` 00, 22 y 30. POS es consistente con las 20 referencias.
7. Formatos, tipos originales, rellenos, truncamientos, clasificación de red, llave y filtros históricos: pendientes. La candidata usa texto para códigos/identificadores y decimal para importes; no reproduce el DDL original que no se conoce.

Los filtros de febrero de 2026, `status = 0210`, respuesta `000/001` y `acqinst = 8000` pertenecen al **reporte Q3**. No se trasladaron a la reconstrucción sin evidencia. Antes de usarla como origen del reporte hay que revisar también `SUBSTRING(acc_termid,6,3)`, `acc_ident` como RED y el significado de `acceptorname` (contiene identificadores en el histórico, no nombres de comercio).

### Cómo retomar este frente

Ejecutar `python TABLA_SWITCH\codigo\validar_switch.py --spark` para reproducir la comprobación local. Para Fabric, adjuntar el Lakehouse y ejecutar los archivos 01 y 02 en celdas `%%sql`, en la misma sesión. Son Spark SQL, **no T-SQL del endpoint SQL**.

Para cerrar la equivalencia se requieren fuentes y resultado del **mismo período**, incluyendo ATM, respuestas aprobadas/rechazadas, reversos y varias monedas. Conciliar conteos e importes por día/moneda/estado/respuesta, luego filas con sus multiplicidades. Resolver las reglas anteriores y definir el esquema destino antes de materializar. El Excel de linaje, el archivo de control y los diagramas **no se actualizaron** en esta sesión; la relación de SWITCH con estas fuentes queda documentada aquí como **inferida**.

### Seguimiento: validación por referencias sin filtro de fechas

El usuario señaló que la fecha de carga puede pertenecer a otro año aunque la transacción sea la misma. Se agregó `TABLA_SWITCH/queries/03_buscar_ids_sin_filtrar_fecha.spark.sql`: busca cuatro `refnun` reales de la referencia en `seqnum` (PTLFX) y `seq_num` (TLFPLUS), sin filtrar fecha de carga ni fecha de transacción. No depende de la vista candidata; presenta fechas, terminal, moneda e importe crudo y conserva coincidencias múltiples.

Comprobación local adicional: el conjunto de los **20 `refnun` del resultado no tiene intersección** con las referencias de ninguna de las dos muestras fuente. La falta de coincidencias se verificó por ID, no solo por las fechas. Aún falta ejecutar la búsqueda sobre las **tablas completas del Lakehouse**, donde sí podrían existir registros históricos. Una coincidencia de referencia debe contrastarse con otros atributos porque `seq_num` no es único. La fecha de carga, por sí sola, no permite confirmar ni descartar identidad.


## 15. Sesión 2026-10-28: SharePoint (`OFFL_DEV`): conexión y validación de los catálogos

### Qué se pidió
(1) Conectarse al sitio de SharePoint siguiendo `sharepont\Instrucciones_conexion_OFFL_DEV.md` y validar la conexión. (2) Comparar los tres CSV de la carpeta `sharepont` con las listas de SharePoint y confirmar que se insertaron bien. (3) Entregar un informe en Excel y documentarlo aquí.

### Contexto: por qué existen estas tres tablas
Son catálogos que **no vienen de Andromeda**: en la hoja `Andromeda` del archivo de control figuran como `BI.VISA_TRIMESTRAL.CAT_PROCESSING_CODE`, `CAT_CODIGO_RESPUESTA` y `CAT_RED_EMISOR`, y en `Detalle Tablas Migradas` (filas 6 a 8) como motor `sharepoint`, conexión `cnx_sharepoint_offload_dev` (id `4ce1d899-afc7-4ac4-b601-da7de04a0888`), esquema destino `SHAREPOINT`, fecha 10/27/2026. Los CSV son la copia con la que se cargaron las listas.

### Conexión al sitio
| Dato | Valor |
|---|---|
| Sitio | `https://ficohsa0.sharepoint.com/sites/PCAD-DEVQA/OFFL_DEV` |
| Mecanismo | Microsoft Graph API con MSAL, flujo de código de dispositivo (la persona autoriza en el navegador) |
| Script | `C:\Users\CAA4746\Documents\SETI\flujos\Mapeos-SHAREPOINT\sp_conexion.py` (**no está** en la carpeta `sharepont`; no se modificó) |
| Aplicación (client id) | `14d82eec-204b-4c2f-b7e8-296a70dab67e` |
| Caché del token | `~\.sp_ficohsa\msal_cache.bin` (cifrada) |
| Permiso pedido | Solo lectura (`Sites.Read.All`) |
| Dependencias | `msal`, `msal_extensions`, `requests` (ya instaladas) |

**Pasos que se hicieron:** (1) `python sp_conexion.py login` imprime un código de 9 caracteres y el enlace `https://login.microsoft.com/device`; (2) la persona lo autoriza con su cuenta; (3) `python sp_conexion.py esperar` guarda la sesión; (4) se listaron las listas del sitio. La sesión guardada del 11-sep estaba vencida, por eso hubo que repetir el login. **El primer código no funcionó** y se generó otro; si pasa de nuevo: copiarlo y pegarlo (no escribirlo), usar una ventana de incógnito si el navegador tiene otra cuenta abierta y recordar que expira a los 15 minutos. Hay que lanzar `esperar` mientras se autoriza.

**Resultado:** usuario conectado `juan.camacho@ficohsa.com`; el sitio tiene **7 listas**: `CAT_PROCESSING_CODE`, `CAT_RED_EMISOR`, `CAT_CODE_RESPONSE`, `CAT_TYPE_ACCOUNT_LIABILITY`, `CAT_ZONES_AGENCY`, `Documentos compartidos` y `wte` (interna de SharePoint).

**Advertencia de seguridad:** aunque se pidió solo lectura, el token devuelto trae permisos mucho más amplios (`Sites.FullControl.All`, `Sites.ReadWrite.All`, `Directory.ReadWrite.All`, `User.ReadWrite.All`, `Policy.ReadWrite.ConditionalAccess`, entre otros): la aplicación registrada los tiene concedidos. Esta sesión solo hizo lecturas. El script trae además `actualizar_campos()` (PATCH por lotes) que **no se usó**. Conviene que el dueño de la aplicación revise esos permisos.

### Correspondencia entre CSV y listas
Los CSV y las listas usan nombres de columna distintos, así que se compararon **por posición** (clave y descripción):

| CSV | Lista SharePoint | Columnas CSV → lista |
|---|---|---|
| `CAT_PROCESSING_CODE.csv` | `CAT_PROCESSING_CODE` | `PRCODE`, `DETALLE_PROCESSING_CODE` → `PROCESSING_CODE`, `PROCESSING_CODE_DESCRIPTION` |
| `CAT_RED_EMISOR.csv` | `CAT_RED_EMISOR` | `ACQINST`, `RED_ADQUIRENTE` → `ACQUIRING_INSTITUTION_CODE`, `ACQUIRING_NETWORK` |
| `CAT_CODIGO_RESPUESTA.csv` | `CAT_CODE_RESPONSE` | `RESPCODE`, `DETALLA_CODIGO_RESPUESTA` → `RESPONSE_CODE`, `RESPONSE_CODE_DESCRIPTION` |

La asociación `CAT_CODIGO_RESPUESTA` ↔ `CAT_CODE_RESPONSE` la indicó el usuario; no se verificó por otra vía.

### Resultado de la comparación (exacta, carácter por carácter)
| Lista | Filas CSV | Items SharePoint | Iguales | Faltan | Sobran | Distintas |
|---|---|---|---|---|---|---|
| `CAT_PROCESSING_CODE` | 69 | 69 | 69 | 0 | 0 | 0 |
| `CAT_RED_EMISOR` | 15 | 15 | 15 | 0 | 0 | 0 |
| `CAT_CODE_RESPONSE` | 84 | 84 | 84 | 0 | 0 | 0 |

**Conclusión: las tres listas coinciden con sus CSV, sin diferencias.** No hay claves repetidas ni vacías en ningún lado y todos los items se crearon el 2026-10-27. La columna `Title` no se usa (vacía en los 168 items).

**Dato para la ingesta:** SharePoint devuelve la **clave como número** (tipo decimal/float) y la descripción como texto. El CSV la trae como texto. La comparación convirtió los números enteros a texto, así que no se probaron claves con ceros a la izquierda; en estos tres catálogos no hay ninguna. Al ingestar a Fabric hay que decidir el tipo de la clave. Esto importa para cruzar `prcode` con `PROCESSING_CODE`.

### Registro en los metadatos de Fabric (2026-10-27)
Scripts en `Tablas Fabric Bitacora\`, mismo patrón que los de los sistemas 25 y 26: `SHAREPOINT_01_insert_source_system.sql` (id 27, `SHAREPOINT`, motor `sharepoint`, conexión `4ce1d899-…`), `SHAREPOINT_02_insert_ingestion_logic.sql` (2700 `CAT_PROCESSING_CODE`, 2701 `CAT_CODIGO_RESPUESTA`, 2702 `CAT_RED_EMISOR`; Full; `target_schema` `SHAREPOINT`), `SHAREPOINT_03_insert_audit_config.sql` (2700 a 2702) y `SHAREPOINT_04_insert_load_scheduling.sql` (una fila para el sistema 27). **Problemas abiertos:**
1. **El pipeline `PL_SQL_DAT_BRZ` no tiene caso `sharepoint`** en el Switch (solo oracle, sqlserver, googlebigquery, mysql, postgresql y sybase, sin caso por defecto): con `engine_name = sharepoint` no se carga nada y no da error.
2. `source_schema` quedó vacío porque el archivo de control no indica esquema, sitio ni lista.
3. **Nombre de la lista:** en SharePoint la tercera lista se llama `CAT_CODE_RESPONSE`, no `CAT_CODIGO_RESPUESTA` como en el archivo de control y en el script `SHAREPOINT_02`. Si el pipeline va a leer por el nombre de la lista, hay que usar `CAT_CODE_RESPONSE` (por ejemplo con `onelake_path` para conservar el nombre destino).
4. Las listas `CAT_TYPE_ACCOUNT_LIABILITY` y `CAT_ZONES_AGENCY` están en el mismo sitio y no están registradas; parecen corresponder a `CAT_TIPO_CUENTA_PASIVOS` y `CAT_ZONAS_AGENCIAS` del linaje de `BASE_APERTURAS_26` (sin verificar).

### Archivos de esta sesión
`sharepont\Informe_comparacion_SharePoint_vs_CSV.xlsx` (hojas `Resumen`, tres `Detalle`, `Diferencias`, `Calidad de datos`) y `sharepont\comparar_sharepoint_vs_csv.py` (script que lo genera; se puede volver a ejecutar para repetir la validación).

---

## 16. Sesión 2026-10-30: SWITCH mínima (`SWITCH_HND`) y reporte ATM en Fabric

### Contexto y decisión
El usuario pidió construir la SWITCH **solo con los campos que usa `3- QUERY ATM.sql`** (segunda consulta, la que lee `YSERA.SWITCH.SWITCH`), a partir de las dos tablas de `swt_hnd`, y luego una versión del reporte sobre esa tabla. Esto **no reemplaza** la reconstrucción de 67 columnas de la sección 14: es una versión mínima de 10 columnas. La primera consulta del archivo lee otra tabla (`HNBNK_T24.ITXN_SWITCH`) y no está cubierta.

### Dónde están las cosas
| Qué | Dónde |
|---|---|
| Tablas fuente `tm_c2_ptlfx` (POS) y `tm_c2_tlfplus` (cajeros) | Lakehouse `lh_canales_offload_bronze_dev`, esquema `swt_hnd` (así las muestra el explorador del notebook). El usuario había nombrado `lh_canales_productividadAgencias_bronze`; ahí Spark no las encontró (`TABLE_OR_VIEW_NOT_FOUND`). |
| Catálogos `cat_processing_code`, `cat_code_response`, `cat_red_emisor` (además `cat_type_account_liability`, `cat_zones_agency`) | Mismo lakehouse, esquema `sharepoint` (son las listas de la sección 15, ya ingestadas) |
| Tabla destino del reporte ATM | `CAN_OFF_MOV_ATM.MOV_ATM_HND` (mismo esquema y lakehouse silver que la SWITCH; lo escribe `nb_reporte_atm.py`, celda 6, `overwrite`). El usuario confirmó que `MOV_ATM_HND` y `SWITCH_HND` están en el mismo lakehouse y esquema. |
| Tabla destino de la SWITCH | `CAN_OFF_MOV_ATM.SWITCH_HND`, en el lakehouse `lh_canales_productividadAgencia_silver` (sin "s" tras `Agencia`, tal como lo escribió el usuario; el bronze lleva "Agencias") |

El código escribe en el **lakehouse predeterminado del notebook**. Por eso la celda 1 lee `notebookutils.runtime.context["defaultLakehouseName"]` y se detiene si no es el silver. Esa lectura no se pudo probar fuera de Fabric.

### Archivos (carpeta `TABLA_SWITCH`, reorganizada)
- `queries\`: los 6 archivos de query (`01`–`04`, `Query_SWITCH.sql` y `QUERY_SWITCH.sql.txt`, este vacío).
- `csv\`: los tres CSV. `codigo\`: `validar_switch.py`, `nb_switch_minima_ATM.py`, `nb_reporte_atm.py`. `docs\`: `RECONSTRUCCION_SWITCH.md` y `VALIDACION_SWITCH.json`. Se actualizaron las rutas en `validar_switch.py` (que se volvió a ejecutar con éxito), en el `.md` y en la sección 14.
- `queries\04_switch_minima_ATM.spark.sql`: versión SQL de la SWITCH mínima (solo vista temporal).

### `nb_switch_minima_ATM.py`: construye `CAN_OFF_MOV_ATM.SWITCH_HND`
`UNION ALL` (`unionByName`) de las dos fuentes, sin filtros de fecha ni de estado; escribe Delta con `overwrite` (se reconstruye completa en cada corrida) y crea el esquema si no existe. La celda final compara filas escritas contra la suma de las fuentes.

| Columna | PTLFX (POS) | TLFPLUS (cajeros) |
|---|---|---|
| `issinst` | `crdfiid` | `crd_fiid` |
| `acqinst` | `termfiid` | `term_fiid` |
| `acc_termid` | `termid` | `term_id` |
| `status` | `typ` a 4 dígitos | `typ` a 4 dígitos |
| `capdate` | `autposdate` | `postyy`+`postmm`+`postdd` |
| `prcode` | `t_cde`+`tran_t`+`t_from`+`tran_c` | `t_cde`+`t_from`+`t_to` |
| `respcode` | `respbyte1`+`respbyte2` | `resp_byte1`+`resp_byte2` |
| `txnamt` | `ttran_amt` / 100 | `ttran_amt` / 100 |
| `acceptorname` | `crdaccptid` | `crd_accpt` |
| `acc_ident` | primeros 22 de `termnamelo` | `term_owner` |

**Comprobado con las muestras de los CSV** (1.003 filas; PySpark local, la escritura Delta se simuló porque no corre en Windows): en cajeros `prcode` da `101100`/`100100` (los códigos que la consulta traduce a "Retiro BCA/BCC"), `respcode` da `000`/`001`, y `acc_ident` da `BANRED`/`FICORED`/`CREDOMATIC HN`. Con los filtros del reporte quedan 579 filas con `000` y 88 con `001`, todas con adquirente 8000.

**Sigue siendo hipótesis:** `txnamt` = `ttran_amt`/100; `capdate` = fecha de posteo (puede correr un día en madrugada y mover filas entre meses); `acc_ident` de POS (patrón de 22 caracteres de la referencia histórica). Nada se contrastó contra la tabla real de Andrómeda.

El parámetro de periodo (`CAPDATE_DESDE`/`CAPDATE_HASTA`) solo afecta a la revisión de la celda 4, no a la tabla, y está en `None` por defecto.

### `nb_reporte_atm.py`: equivalente a la segunda consulta de `3- QUERY ATM.sql`
Lee `SWITCH_HND` y los tres catálogos de `sharepoint`. Reproduce: filtros `status = '0210'`, `respcode IN ('001','000')`, `acqinst = '8000'` (+ periodo opcional); `EMISOR` (CASE sobre `issinst`); `CAJERO` = `SUBSTRING(acc_termid, 6, 3)`; `RED` = `acc_ident`; `TRANSACCIONES` (CASE sobre `prcode`, primer WHEN que coincide gana, sin coincidencia = NULL); `CANTIDAD` y `MONTO`.

Decisiones que conviene conocer:
- **Los `LEFT JOIN` a los catálogos se conservan**, aunque la consulta no usa ninguna de sus columnas: solo cambiarían el resultado si los catálogos repitieran claves. La celda 5 comprueba que la suma de `CANTIDAD` coincide con las filas filtradas.
- **Comparación numérica:** T-SQL compara `ISSINST = 879` y `PRCODE = 100000` como números; el código convierte a entero (`try_cast … AS BIGINT`) para que `'0879'` equivalga a `879`. Los catálogos de SharePoint traen la clave como número (sección 15), y se unen también como entero.
- **`MONTO_COMO_NUMERIC = True`** imita `SUM(CAST(txnamt AS NUMERIC))` de SQL Server, que redondea cada monto a entero. Con `False` se suma con decimales.
- El código `400111` aparece dos veces en el CASE original ("BCA a BCC" y "BCC a BCA"); la segunda etiqueta nunca se alcanza, igual que en la consulta. Se conservó y se dejó anotado.
- `Retiro Cupón Tengo`: en el `.sql` el acento se ve dañado (codificación Windows-1252); se escribió con el acento correcto.
- Las columnas de los catálogos en el Lakehouse se **supusieron** iguales a las de las listas (`PROCESSING_CODE`, `RESPONSE_CODE`, `ACQUIRING_INSTITUTION_CODE`). La celda 2 falla con un mensaje que lista las columnas reales si no coinciden.
- Con `CAPDATE_DESDE/HASTA = None` el reporte agrupa **todos los meses** juntos; la consulta original pide un mes ("CAMBIAR MES DE REPORTE").

Probado en local con las muestras y los CSV de catálogos como si fueran las tablas de SharePoint: corre y la suma de `CANTIDAD` (667) coincide con las filas filtradas.

### Pendiente
1. Ejecutar ambos notebooks en Fabric. Puede fallar la lectura del origen con nombre `lakehouse.esquema.tabla`; alternativas: nombre con workspace, ruta `abfss://` o un shortcut en el silver.
2. Contrastar el resultado de un mes contra `YSERA.SWITCH.SWITCH` (conteo y monto); si el monto difiere por un factor fijo, es el `/100`.
3. Confirmar los nombres de columnas de las tablas del esquema `sharepoint` en el Lakehouse.
4. Decidir cómo se refresca `SWITCH_HND` (hoy es un notebook manual) y si entra al framework de ingesta (ver la pregunta sobre un caso para tablas derivadas).
5. Confirmar la grafía de los nombres de lakehouse (`Agencia` / `Agencias`).

---

## 17. Sesión 2026-11-03: notebook de la query 4 (Corresponsal Tengo)

### Qué se hizo
El usuario pidió el notebook PySpark, listo para pegar en Fabric, equivalente a `4- Corresponsal_TENGO-KC 1.sql` (queries base, sección 4). Archivo: `TABLA_SWITCH\codigo\nb_tengo.py` (se dejó junto a los otros notebooks; no es de la SWITCH). Fuentes: `tengo.ft_billpay` y `tengo.ft_retiros_ficohsa` del lakehouse bronze. Se puso `lh_canales_offload_bronze_dev` por ser el que muestra el explorador del notebook; **el usuario no indicó el nombre del lakehouse**, solo el esquema `tengo`.

### Lógica reproducida del `.sql`
| Paso del `.sql` | En el notebook |
|---|---|
| `#TEMP1`: `ft_billpay` con `aniomes = @FECHA` + `IDENTIFICADOR_APP` (APP TENGO si `ag_name` es `Usuarios GO`, `Tarjeta Recargable` o `Tengo Honduras`; si no, KIOSKOS TENGO) y `SERVICIOS_FICOHSA` (INCLUIR si `Biller_ref` = `ENEE` con `ag_name` = `Kioskos`, o `Biller_ref` en la lista de 28 códigos, o `Biller_name` en la lista de 7 nombres) | Celda 3 |
| `#TEMP3`: solo `INCLUIR FICOHSA` | `temp3` |
| `#TEMP2`: `FT_RETIROS_FICOHSA` con `aniomes = @FECHA` + `IDENTIFICADOR_APP` | `temp2` |
| `#BASEFINAL`: `UNION ALL` de 43 columnas; `id_beneficiario` y `ref_ficohsa` en NULL para pagos; `rango_comision_biller`, `numusu`, `service_tr_id` en NULL para retiros; los retiros llevan `'INCLUIR FICOHSA'` | Celda 4 |
| `SELECT *, tp_amount / taza_cambio AS MONTO_USD` | `resultado` (44 columnas) |

### Decisiones y diferencias frente a SQL Server
- **Comparación de texto:** SQL Server no distingue mayúsculas ni cuenta espacios finales (la query usa colación `SQL_Latin1_General_CP1_CI_AS`). El notebook compara con `lower(rtrim(...))`. Se asume que `ft_billpay` también es CI; el `COLLATE` del `.sql` solo se necesitaba en la rama de retiros.
- **Periodo:** `ANIOMES = None` por defecto (todos los meses); el `.sql` usa `@FECHA = 202604`.
- **División:** `try_divide` devuelve NULL si `taza_cambio` es 0; T-SQL daría error de división por cero.
- **Columnas ausentes en una tabla:** NULL con el tipo de la otra, no un NULL genérico.
- **Escritura:** el `.sql` solo hace `SELECT` (el `INSERT INTO BI.DBO.BASE_CORRESPONSAL_FICOHSA_TENGO` está comentado). La celda 6 escribe una tabla Delta solo si se definen `DESTINO_ESQUEMA` y `DESTINO_TABLA`; **hoy no hay destino definido**. Escribe en el lakehouse predeterminado y no lleva aún la protección que sí tienen los notebooks de la SWITCH y del reporte ATM.

### Verificación
Con datos **sintéticos** de pocas filas, creados a mano (no hay datos reales de Tengo en la carpeta): `ENEE` con `Kioskos` queda incluido; `'ELGA '` (mayúsculas y espacio final) queda incluido; `Biller_name = 'remesas'` en minúsculas queda incluido; un caso fuera de las listas queda excluido; el filtro de mes funciona; los NULL salen en las columnas correctas y el resultado tiene 44 columnas. La escritura Delta no se probó (no corre en Windows). **No se ejecutó en Fabric ni se contrastó con la salida real de la query en SQL Server.**

### Pendiente
1. Confirmar el lakehouse bronze donde están las tablas de `tengo`.
2. Definir esquema y nombre de la tabla destino (y el lakehouse), y agregar la protección del lakehouse predeterminado.
3. Comprobar los tipos reales de las columnas en ambas tablas: la unión falla si, por ejemplo, una es texto y la otra número.
4. Contrastar un mes (conteo y `MONTO_USD`) con la query en SQL Server.
5. En el linaje, las dos tablas de Tengo figuran como ya migradas (sección 4). Falta confirmar que las versiones del lakehouse tienen las mismas columnas que las del servidor.

## 18. Sesión 2026-11-23: TEMPO_CTAS_PRE y esquema en Fabric del script TxnsCaja 02

### Qué se pidió
1. Aclarar de dónde salen `ACCOUNT_ID`, `TIPO_CTA` y `TIPO_CUENTA_CLASS` de `TEMPO_CTAS_PRE` (los usa TxnsCaja 02 para armar `MOVIMIENTOS_AGN07`).
2. Validar si `CAL_DESCRIPTION` de `FT_TXN_TYPE_CONDITION_DESCRIPTION_MV_V01` es necesario.
3. Sacar el esquema en Fabric de las tablas del script 02, mapear con el usuario los campos que necesita y, con eso, construir el código/notebook. **Se va documentando aquí.**

### Hallazgos confirmados (leyendo los scripts, sin ejecutar nada)
- **`TEMPO_CTAS_PRE` se arma en `2.2 - BD_Cliente_SS\P3-SQL-PASIVOS & PRESTAMOS.sql`**, con `SELECT … INTO` desde `YSERA.DWHOUSE.ACCOUNT_MASTER_HIS`. `TEMPO\SQLQuery_SC_BANCA_PASIVOS.sql` (carpeta nueva del usuario) **no** la arma: es el `SELECT` de `TARGET_DESCRIPTION_MV` con la columna `BANCA`, y sirve a `MIS_BI.SC_BANCA_PASIVOS` (la une `sc_ventas_script.txt`).
- Solo dos scripts usan `TEMPO_CTAS_PRE`: el P3 (que la crea y la consume para tablas propias del P3) y TxnsCaja 02. De ella, el 02 usa únicamente `ACCOUNT_ID`, `TIPO_CTA`, `TIPO_CUENTA_CLASS`.
- `TIPO_CTA` y `TIPO_CUENTA_CLASS` se calculan con `CATEGORY` de `ACCOUNT_MASTER_HIS`; el P3 luego borra cuentas cerradas (`ACCT_CLOSE_DATE` no nulo) y las `SRV`/`NDF`.
- **Versión mínima** (3 campos, mismos filtros, `SELECT DISTINCT`): `TEMPO\SQL_TEMPO_CTAS_PRE_minimo.sql`. Otro agente entregó una versión con `WITH`; **se comparó el `CASE` código por código: 79 códigos de categoría, mismas clases, sin diferencias.** Falta ejecutarla y comparar conteos contra la tabla real (el `DISTINCT` puede reducir filas si `ACCOUNT_MASTER_HIS` es histórico).
- **`CAL_DESCRIPTION` es necesario:** se renombra `CODE_DESCRIPCION` en `#CODE_DESC2` (filtro `CORRELATIVO = 1`), entra por `LEFT JOIN` a `MOVIMIENTOS_AGN05` por `TRANSACTION_TYPE`, sigue hasta `MOVIMIENTOS_TXNS_CAJA_2018` (scripts 06/07) y la query 2 lo usa en `SELECT`/`GROUP BY` y como `NombreTransaccion`. `DESCRIPTION` de esa tabla se trae pero no se usa después (confirmar con Kurt).
- **`SC_VENTAS`:** el `INSERT` entregado es solo la rama `'SEGUROS'` (`HNBNK_SEGUROS.HN_SC_SEGUROS`); la 2.1.1 filtra `PRODUCTO IN ('AHORROS','CDS','CHEQUES')`, así que esa rama no llega a `BASE_APERTURAS_26`. Faltan los `INSERT` de esos productos. `PERFIL` (= `CUSTOMER_ID`) sí es necesario en la 2.1.1: llave a `CUSTOMER_LEGAL_ID_MV` (identidad) y `CUSTOMER` (sector, industria, target).

### Script TxnsCaja 02: qué hace (283 líneas; 202 sin comentarios)
Flujo de tablas: `FUNDS_TRANSFER` → `AGN03` (`PROCESSING_DATE` entre 20260301 y 20261231) → borra 51 `CAL_INPUTTER` técnicos → `AGN04` → `AGN05` (+ descripción del tipo de transacción; año, mes, día, día de semana y hora) → `AGN05_1` (+ `OTHER_OFFICER` y `CUSTOMER` de `ACCOUNT_MASTER_HIS`, por cuenta crédito y si no por débito) → `AGN05_2` (+ `TELLER_FINANCIAL_SERVICES_LOCAL_REF` por `TFS_REFERENCE` y `FUNDS_TRANSFER_LOCAL_REF` por `FUNDS_TRANSFER_ID`) → `AGN06` (+ `DESC_COBRANZA` por `LR_AG_CLIENT_ID`) → `AGN07` (renombres, `CODIGO_AGENCIA`, `CLIENT_ID`, `TIPO_CTA`, `TIPO_CTA_PLANILLA`, `FLAG_TAR_DEBITO` con `TEMPO_CTAS_PRE`).

| Fuente (nombre en el script) | Columnas que necesita 02 |
|---|---|
| `YSERA.DWHOUSE.FUNDS_TRANSFER` | `FUNDS_TRANSFER_ID, CAL_FUNDS_TRANSFER_ID, TFS_REFERENCE, DATE_TIME, PROCESSING_DATE (solo filtro), TRANSACTION_TYPE, CAL_INPUTTER, DEBIT_CURRENCY, CREDIT_CURRENCY, CREDIT_ACCT_NO, DEBIT_ACCT_NO, DEBIT_CUSTOMER, CREDIT_CUSTOMER, LOC_AMT_DEBITED, LOC_AMT_CREDITED, CHARGED_CUSTOMER` |
| `YSERA.DWHOUSE.FT_TXN_TYPE_CONDITION_DESCRIPTION_MV_V01` | `FT_TXN_TYPE_CONDITION_ID, CORRELATIVO (filtro = 1), CAL_DESCRIPTION` (+ `DESCRIPTION`, sin uso posterior) |
| `STAGE1.HNBNK_T24.LATAM_AG_CONTRACT_DESCRIPTION_MV` | `LATAM_AG_CONTRACT_ID, DESCRIPTION, CORRELATIVO (filtro = 1)` |
| `YSERA.DWHOUSE.TELLER_FINANCIAL_SERVICES_LOCAL_REF` | `TELLER_FINANCIAL_SERVICES_ID, LR_AGENCY_CODE, CLIENT_ID, CREDIT_CARD_NUM` |
| `YSERA.DWHOUSE.FUNDS_TRANSFER_LOCAL_REF` | `FUNDS_TRANSFER_ID, LR_OTHER_OFFCER, LR_AG_CLIENT_ID` |
| `YSERA.DWHOUSE.ACCOUNT_MASTER_HIS` | `ACCOUNT_ID, OTHER_OFFICER, CUSTOMER` |
| `MIS_BI.MIS_BI.TEMPO_CTAS_PRE` (construida) | `ACCOUNT_ID, TIPO_CTA, TIPO_CUENTA_CLASS` (se arma desde `ACCOUNT_MASTER_HIS` con `CATEGORY` y `ACCT_CLOSE_DATE`) |

### Código sin consumidor en 02 (decisión pendiente)
`PCM03ABM_A`, `PCM10ABM_A`, `#BD_PLASTICOS_FT`, `#PRECARD_DOC`, `#CARD_DOC` y `#BD_PLASTICOS4` se construyen, pero **`#BD_PLASTICOS4` no se usa en ninguna sentencia posterior**: no entra a `AGN06` ni a `AGN07`. Por eso `PCM03ABM_A` y `PCM10ABM_A` **no afectan el resultado de 02**. `CREDIT_CARD_NUM` sí llega a `AGN07` (viene de `AGN_COD`). Se recomienda no migrar `PCM*` salvo que otro script (01, 03, 04) las use; hay que confirmarlo con Kurt o Claudia. En el notebook de esquema quedan solo como opcionales.

### Plan acordado con el usuario
1. **Extraer el esquema en Fabric:** correr `TXNS_CAJA_02\nb_esquema_tablas_02.py` en un notebook de Fabric. Solo lee. Los nombres candidatos (`HN_T24_HO_DWH_F.*`, `HN_T24_CR_DWH_F.*`) salen de la columna "Equivalente en SQL pool" del Excel y **son supuestos**: hay que ajustarlos al lakehouse y esquema reales.
2. El usuario pega la salida (resumen, columnas y tipos).
3. Se **mapea** columna a columna (nombre en Fabric, tipo, diferencias) y se registra aquí.
4. Se construye el notebook de TxnsCaja 02 (`AGN03` … `AGN07`) y se documenta aquí.

### Pendiente
- Ejecutar el notebook de esquema en Fabric y pegar la salida.
- Confirmar con Kurt: lakehouse y esquema de las fuentes; si `ACCOUNT_MASTER_HIS` tiene una fila por cuenta o es histórico; si `PCM03ABM_A` y `PCM10ABM_A` se usan en otro script.
- Decidir el destino de `AGN07` (lakehouse, esquema, tabla) y la ventana de fechas (`PROCESSING_DATE` está fija del 2026-03-01 al 2026-12-31 en el script).
- Decidir cómo reproducir la comparación de texto: el script usa la colación `SQL_LATIN1_GENERAL_CP1_CI_AS` (sin distinción de mayúsculas).
- Decidir si `TEMPO_CTAS_PRE` queda como tabla o como vista, según Kurt.
- Excel `Fuentes_y_campos_Queries_2_2.1_2.1.1.xlsx`: ya refleja el origen de `TEMPO_CTAS_PRE`; falta anotar el recorrido de `CAL_DESCRIPTION` y la rama SEGUROS de `SC_VENTAS` si el usuario lo pide.

### Archivos de esta sesión
| Archivo | Para qué |
|---|---|
| `TEMPO\SQL_TEMPO_CTAS_PRE_minimo.sql` | `TEMPO_CTAS_PRE` con los 3 campos que usa 02. |
| `TXNS_CAJA_02\nb_esquema_tablas_02.py` | Notebook PySpark que lista columnas y tipos de las fuentes de 02 y marca las que faltan. |

### Corrección (misma sesión): dónde están las fuentes de 02 en Fabric
En Fabric **no existen** `YSERA`, `MIS_BI` ni `DWHOUSE`. Los nombres de las secciones anteriores son los del servidor Andromeda. Lo que dicen el diagrama (`Diagrama_linaje_Offload.vsdx`) y `TablasAMigrarAndromeda.xlsx` para las fuentes de 02:

| Fuente en Andromeda | En Fabric según diagrama / mapeo | Observación |
|---|---|---|
| `FUNDS_TRANSFER` | `HN_T24_HO_DWH_F.FUNDS_TRANSFER` (**Shortcut t24**) | Coincide en diagrama y mapeo. |
| `ACCOUNT_MASTER_HIS` | `HN_T24_CR_DWH_F.ACCOUNT_MASTER_HIS`; en otro cuadro `t24.account` (**Shortcut t24**) | El mapeo dice que **DW dará un script** para armarla desde `ACCOUNT`: no es un shortcut directo y sus columnas pueden diferir (hay que validar `CATEGORY`, `ACCT_CLOSE_DATE`, `OTHER_OFFICER`, `CUSTOMER`). |
| `FUNDS_TRANSFER_LOCAL_REF` | El diagrama muestra `HN_T24_HO_DWH_F.FUNDS_TRANSFER_LOCAL_REF_LR_TENGO_AGEN_MV` (**Shortcut t24**); el mapeo dice `…FUNDS_TRANSFER_LOCAL_REF` | **No son la misma tabla** (la del diagrama es una MV de Tengo). Validar cuál trae `LR_OTHER_OFFCER` y `LR_AG_CLIENT_ID`. |
| `LATAM_AG_CONTRACT_DESCRIPTION_MV` | Diagrama: `HNBNK_T24.LATAM_AG_CONTRACT_DESCRIPTION_MV` (**Shortcut t24**); mapeo: `HN_T24_CR_DWH_F.…` | Distinto esquema entre diagrama y mapeo. |
| `FT_TXN_TYPE_CONDITION_DESCRIPTION_MV_V01` | Mapeo: `HN_T24_CR_DWH_F.FT_TXN_TYPE_CONDITION_DESCRIPTION_MV_v01`, con la nota "¿ft_txn_type_condition_description_mv? t24" | **El diagrama la marca "No aplica: comentada o sin uso", y en 02 está activa** (alimenta `CODE_DESCRIPCION`). Corregir el diagrama. |
| `TELLER_FINANCIAL_SERVICES_LOCAL_REF` | Mapeo: `HN_T24_HO_DWH_F.TELLER_FINANCIAL_SERVICES_LOCAL_REF`, con la nota "(teller_financial_local_ref_mv) – validar" | Sin cuadro de Fabric en el diagrama. |
| `TEMPO_CTAS_PRE` | "Pendiente: pedir script a Kurt" | Ya hay versión mínima (`TEMPO\SQL_TEMPO_CTAS_PRE_minimo.sql`). |
| `PCM03ABM_A`, `PCM10ABM_A` | Mapeo: "No existe" | Sin uso en el resultado de 02: no migrar. |

`Shortcut t24` en el diagrama indica que la tabla se lee por shortcut de la fuente T24 en el lakehouse (los cuadros equivalentes del Excel de fuentes se llaman `t24.account`, `t24.target_description_mv`, etc.). **El nombre exacto con que quedó cada shortcut en el lakehouse no consta en ningún archivo**; por eso `TXNS_CAJA_02\nb_esquema_tablas_02.py` se reescribió con modo descubrimiento: lista las tablas de todos los esquemas del lakehouse adjunto, filtra las que se parecen a cada fuente, prueba además los nombres de arriba y reporta columnas, tipos y faltantes.

### Dato confirmado por el usuario (2026-11-23): lakehouse y esquema de T24
El lakehouse es **`lh_canales_offload_bronze_dev`** y el esquema de las tablas T24 es **`t24_hnd`** (no `t24`). Esquemas visibles en `Tables`: `dbo`, `omc_hnd`, `sharepoint`, `swt_hnd`, `t24_hnd`, `tengo`, `vis_hnd` (los de `omc_hnd`, `swt_hnd`, `t24_hnd` y `vis_hnd` llevan el ícono de shortcut). Por tanto "Shortcut t24" del diagrama equivale a una tabla en `t24_hnd`. El notebook `TXNS_CAJA_02\nb_esquema_tablas_02.py` ya busca en `t24_hnd`; los nombres `HN_T24_*` del mapeo quedan solo como respaldo (son nombres del SQL pool, no del lakehouse). Falta ver las tablas reales dentro de `t24_hnd`.

### Resultado del notebook de esquema (2026-11-23, `Data\Tablas_fabric.csv`)
El CSV tiene 364 filas (215 + 5 + 84 + 30 + 5 + 25) y coincide con lo que imprimió el notebook. **Todo está en `lh_canales_offload_bronze_dev`, esquema `t24_hnd`.** El descubrimiento dio "Tablas visibles: 0" (la lista de esquemas no devolvió nada), así que solo se probaron los nombres conocidos; el notebook ya imprime el error si vuelve a pasar.

| Fuente de 02 | Tabla en Fabric | Resultado |
|---|---|---|
| `FUNDS_TRANSFER` | `t24_hnd.funds_transfer` (84 columnas) | **OK**: las 16 columnas existen (con `processing_date`). Todas son `string`. |
| `FUNDS_TRANSFER_LOCAL_REF` | `t24_hnd.funds_transfer_local_ref` (30) | **OK**: `funds_transfer_id`, `lr_other_offcer`, `lr_ag_client_id`. Es la tabla normal; la `…_LR_TENGO_AGEN_MV` del diagrama no apareció ni hizo falta. |
| `TELLER_FINANCIAL_SERVICES_LOCAL_REF` | `t24_hnd.teller_financial_services_local_ref` (25) | **OK**, incluido `credit_card_num`. `lr_agency_code` es `decimal(20,0)`, no texto. |
| `LATAM_AG_CONTRACT_DESCRIPTION_MV` | `t24_hnd.latam_ag_contract_description_mv` (5) | **OK**. `correlativo` es `decimal(5,0)`. |
| `FT_TXN_TYPE_CONDITION_DESCRIPTION_MV_V01` | `t24_hnd.ft_txn_type_condition_description_mv` (5) | **FALTA `cal_description`.** Solo trae `description`, `correlativo`, `ft_txn_type_condition_id` y dos de ingesta. |
| `ACCOUNT_MASTER_HIS` | `t24_hnd.account` (215) | **FALTA `acct_close_date`.** Sí están `account_id`, `customer`, `category`, `other_officer`. Candidatas: `closure_date`, `closed_online`, `record_status`. |
| `PCM03ABM_A`, `PCM10ABM_A` | no existen | Esperado: no se usan en el resultado de 02. |

**Hallazgos que condicionan el código**
1. **`CAL_DESCRIPTION`**: en Andromeda es una columna de la vista `_V01` (las columnas `CAL_*` son calculadas por el DWH). En Fabric no existe; `description` podría ser la fuente, pero **no se sabe qué calcula `CAL_DESCRIPTION`**. Validar en SQL Server: `SELECT DESCRIPTION, CAL_DESCRIPTION FROM YSERA.DWHOUSE.FT_TXN_TYPE_CONDITION_DESCRIPTION_MV_V01 WHERE CORRELATIVO = 1`. Mientras tanto se usaría `description`, marcado como supuesto.
2. **`ACCT_CLOSE_DATE`**: también es calculada de la vista. `closure_date` es la candidata más probable, pero hay que confirmarla con datos (cuentas cerradas con y sin `closure_date`).
3. **`t24_hnd.account` no es `ACCOUNT_MASTER_HIS`**: el mapeo dice que DW da el script de la historia. Si `account` trae una fila por cuenta (estado actual), el resultado difiere del original cuando una cuenta cambió de oficial o cliente. Validar duplicados por `account_id`.
4. **Tipos**: todo `string` salvo `lr_agency_code` (`decimal(20,0)`), `correlativo` (`decimal(5,0)`). Hay que convertir fechas (`date_time`, `processing_date`: **formato desconocido**), montos (`loc_amt_*`) y el código de agencia antes del `COALESCE`.
5. **Fabric distingue el esquema, no la base**: todas las tablas viven en `t24_hnd`; el filtro de `PROCESSING_DATE` y la limpieza de `CAL_INPUTTER` se mantienen igual.

**Siguiente paso:** correr `TXNS_CAJA_02\nb_validar_datos_02.py` en Fabric (solo lectura): revisa formatos de fecha, duplicados en `account`, cómo se marca una cuenta cerrada, unicidad de llaves con `correlativo = 1`, y tipos del código de agencia.

### Resultado de `nb_validar_datos_02.py` (2026-11-23)
| # | Qué se vio | Consecuencia para el notebook de 02 |
|---|---|---|
| 1 | `funds_transfer` tiene **dos poblaciones**: 4 565 661 filas normales (`ingest_type` NULL; `processing_date` = `yyyyMMdd`, `date_time` = `yyMMddHHmm`, p. ej. `2608192156`) y 2 263 525 filas `BACKFILL` (`processing_date` = `2026-09-24 00:00:00.0000000`, `date_time` de 27 caracteres). Ids duplicados: 0. | **El filtro original `PROCESSING_DATE BETWEEN '20260301' AND '20261231'`, comparado como texto, descarta las 2.26 M filas BACKFILL** (`'2026-09…'` es menor que `'20260301'`). Hay que normalizar la fecha y revisar si esas filas son datos válidos que no están duplicados por fecha. |
| 2 | Montos: texto con decimales (`70.00`); 0 valores no convertibles. | `CAST` a `DECIMAL` sin riesgo. |
| 3 | `t24_hnd.account`: 2 670 651 filas = 2 670 651 cuentas (**una por cuenta**). `closure_date` **sin ningún valor**; `record_status` sin valores; `closed_online` = `Y` en 14 434, `''` en 184 210. `category` siempre numérica; `other_officer` de 12 dígitos. | `ACCT_CLOSE_DATE` **no se puede reconstruir** con `closure_date`. Hipótesis (por verificar): en T24 las cuentas cerradas salen de `ACCOUNT` y van a la historia, así que `t24_hnd.account` solo tiene cuentas vivas y **faltan las cerradas** que sí estaban en `ACCOUNT_MASTER_HIS`. Efecto: las transacciones sobre cuentas cerradas perderían `OTHER_OFFICER` y `CUSTOMER`, y `CODIGO_AGENCIA` caería a `'110000000000'`. |
| 4 | `ft_txn_type_condition_description_mv`: por tipo hay `correlativo` 1 (inglés: "Account Transfer") y 2 (español: "Debito / Credito Miscelaneo"). Un solo `correlativo = 1` por tipo y todos los tipos de `funds_transfer` tienen descripción. Hay acentos mal codificados (`prÃ©stamo`). | **Hipótesis para `CAL_DESCRIPTION`:** en el script 01 la descripción de ventanilla toma el `correlativo` 2 (español) y, si es NULL, el 1 (`CASE WHEN B.[DESC] IS NULL THEN C.[DESC] ELSE B.[DESC] END`). `CAL_DESCRIPTION` probablemente hace lo mismo. **Sin confirmar**: comparar con SQL Server (consulta abajo). |
| 5 | `funds_transfer_local_ref` tiene **4 074 432 ids repetidos**; `latam_ag_contract` y `teller_financial_services_local_ref` no. | Un `LEFT JOIN` directo **multiplicaría transacciones**. Hay que entender por qué se repiten (¿poblaciones BACKFILL y normal? ¿versiones?) y deduplicar antes del cruce. |
| 6 | `lr_agency_code` (decimal), `lr_other_offcer` y `other_officer` (texto) tienen el mismo formato de 12 dígitos. | `CAST(lr_agency_code AS STRING)` es suficiente. Falta ver si hay cadenas vacías que impidan que el `COALESCE` caiga al siguiente valor. |

**Consulta para confirmar `CAL_DESCRIPTION` (ejecutar en SQL Server / Andromeda):**
```sql
SELECT TOP 40 FT_TXN_TYPE_CONDITION_ID, CORRELATIVO, DESCRIPTION, CAL_DESCRIPTION
FROM YSERA.DWHOUSE.FT_TXN_TYPE_CONDITION_DESCRIPTION_MV_V01
WHERE FT_TXN_TYPE_CONDITION_ID IN ('AC','AC1F','ACAC','ACAD','ACAB','ACAA')
ORDER BY FT_TXN_TYPE_CONDITION_ID, CORRELATIVO;
```
Si `CAL_DESCRIPTION` (con `CORRELATIVO = 1`) trae el texto en español, en Fabric se arma con el `correlativo` 2 y, si es NULL, el 1.

**Siguiente paso:** correr `TXNS_CAJA_02\nb_validar_datos_02b.py` (solo lectura): fechas de cada población por mes, causa de los duplicados de `local_ref`, cuentas de transferencias que no están en `account`, vacío vs NULL y acentos.

### Resultado de `nb_validar_datos_02b.py` (2026-11-23)
| # | Qué se vio | Consecuencia |
|---|---|---|
| A | `funds_transfer` normal: 4 565 661 filas del 2026-08-20 al 2026-11-02. `BACKFILL`: 2 263 525 filas del 2026-09-24 al 2026-09-30 (cargadas el 2026-10-28 con `cut_off_date` 2026-10-12). Filas por mes: ago 2.03 M (normal), sep 1.57 M (normal) + 2.26 M (backfill), **oct 0**, nov 0.97 M. Con la fecha normalizada pasan el filtro 6 829 186 filas (todas); con el texto original solo 4 565 661. | **La tabla de Fabric no cubre la ventana del script (2026-03-01 a 2026-12-31): empieza el 2026-08-20 y no tiene octubre.** El filtro hay que reescribirlo con fecha real. Falta explicar el hueco de octubre y la ausencia de marzo-agosto (puede ser carga incompleta en Fabric). |
| B | `funds_transfer_local_ref`: 31.6 M filas, 27.5 M ids. 4 074 432 ids con 2 filas: una normal (`ingest_type` NULL, `cut_off_date` anterior) y una `BACKFILL` (`cut_off_date` 2026-10-12, `ingest_date` 2026-10-28). En los ejemplos las dos filas traen NULL; **199 ids tienen valores distintos** en `lr_other_offcer` o `lr_ag_client_id`. 3 366 495 filas de `funds_transfer` repetirían por el cruce directo (casi la mitad). | Hay que quedarse con **una fila por `funds_transfer_id`** antes del `LEFT JOIN`. Criterio provisional: la de mayor `cut_off_date` y, si empata, la de mayor `ingest_date`. Falta ver los 199 casos. `local_ref` tiene muchos más ids (27.5 M) que `funds_transfer` (6.8 M): cubre más historia. |
| C | **484 233 de 557 527 cuentas** (87 %) de las transferencias no están en `t24_hnd.account.account_id`; 480 307 son solo dígitos (p. ej. `200017874275`, `7618549`, `358525`). | No es razonable que sean cuentas cerradas: parece que `account_id` **no es el identificador que usan las transferencias**. Probar `account_number`, `alt_acct_id` o `mnemonic` (existen en `account`). Sin esto el cruce de `OTHER_OFFICER`, `CUSTOMER` y `TEMPO_CTAS_PRE` quedaría casi vacío. |
| D | Vacío vs NULL: `lr_other_offcer` NULL 20.2 M, vacío 0; `lr_ag_client_id` NULL 28.8 M, vacío 5; `lr_agency_code` NULL 8 528; `client_id` NULL 3 259, vacío 170; **`charged_customer` NULL 235 k, vacío 496 k**; `tfs_reference` NULL 2.2 M, vacío 4.5 M; `account.other_officer` NULL 110 k, vacío 1 877; `customer` NULL 284 k, vacío 15 k. | En SQL Server `ISNULL` solo salta NULL. Si en Andromeda esos vacíos llegaban como NULL, hay que convertir vacío en NULL (`NULLIF(TRIM(x), '')`) antes del `COALESCE` o cambia `CODIGO_AGENCIA` y `CLIENT_ID`. Por confirmar con una muestra de Andromeda. |
| E | 23 de 446 descripciones de `ft_txn_type_condition_description_mv` con caracteres mal codificados (`ReversiÃ³n`). 100 de 240 tipos tienen texto distinto entre `correlativo` 1 y 2. | Hay que corregir la codificación al cargar (UTF-8 leído como Latin-1) o al leer. Confirma que el idioma sí importa para `CAL_DESCRIPTION`. |

**Siguiente paso:** correr `TXNS_CAJA_02\nb_validar_datos_02c.py`: conteo por día de `funds_transfer` (hueco de octubre), cobertura de `local_ref`, qué fila conservar en los repetidos y con qué columna de `account` cruzan las cuentas de las transferencias.

### Notebook de TxnsCaja 02 (2026-11-23): `TXNS_CAJA_02\nb_txns_caja_02.ipynb`
Equivalente en PySpark del script `SQLQ-02-TXNS_CAJA_MES_VDWH_P2.sql`; lee `t24_hnd.*` del lakehouse `lh_canales_offload_bronze_dev` y produce `MOVIMIENTOS_AGN07` (35 columnas, mismos nombres que el original). 13 celdas: parámetros, lectura y validación de columnas, `AGN03/04`, `AGN05`, `AGN05_1`, `AGN05_2`, `AGN06`, `TEMPO_CTAS_PRE` (calculada en el momento desde `account`), `AGN07`, controles de calidad y salida opcional (`DESTINO_ESQUEMA`/`DESTINO_TABLA`; sin definir no escribe).

**Decisiones y supuestos (todos son parámetros de la celda 1; ninguno está confirmado):**
| Tema | Qué hace el notebook | Por qué |
|---|---|---|
| Ventana de fechas | `FECHA_DESDE 2026-03-01` a `FECHA_HASTA 2026-12-31`, con `processing_date` convertido a fecha (acepta `yyyyMMdd` y el formato BACKFILL) | El filtro de texto original descartaba las 2.26 M filas BACKFILL. |
| `date_time` | Acepta `yyMMddHHmm` (normal) y `yyyy-MM-dd HH:mm:ss…` (BACKFILL) | Dos formatos en la misma tabla. |
| Usuarios técnicos | Excluye los **51** `CAL_INPUTTER` del script (sin distinguir mayúsculas; los NULL se conservan, como el `DELETE … IN`) | Corrige el "50" anotado antes: son 51. |
| `CAL_DESCRIPTION` | `CAL_DESCRIPTION_MODO = "ES_CON_RESPALDO"`: descripción en español (`correlativo` 2) y, si no hay, la de inglés (1); alternativa `"CORRELATIVO_1"` | Hipótesis por analogía con el script 01; falta confirmar con la consulta en SQL Server. |
| Acentos | Repara `Ã³` → `ó` (UTF-8 leído como Latin-1) | 23 de 446 descripciones llegan mal. |
| Cuenta ↔ `account` | `CLAVE_CUENTA = "account_id"` | Solo cruzó el 13 % de las cuentas de las transferencias; probar `account_number` o `alt_acct_id` con el control de la celda 10. |
| Cuentas cerradas | `EXCLUIR_CUENTAS_CERRADAS = False` | `closure_date` viene vacía; no hay forma de saber cuáles están cerradas. |
| Vacío vs NULL | `VACIO_COMO_NULL = True` | `ISNULL` de SQL Server solo salta NULL; hay muchos vacíos (`charged_customer`, `tfs_reference`). |
| `funds_transfer_local_ref` | Una fila por transferencia: la de mayor `cut_off_date`, luego `ingest_date` | Repite 4.07 M ids (carga normal + BACKFILL). Hay 199 ids con valores distintos entre sus filas. |
| `TEMPO_CTAS_PRE` | Se calcula en el notebook (`TIPO_CTA` por rangos, `TIPO_CUENTA_CLASS` con el mapa de 79 códigos) y excluye `SRV`/`NDF` | No hay tabla `TEMPO_CTAS_PRE` en Fabric. |
| `DIA_SEMANA` | En inglés (`Wednesday`) | `DATENAME(DW)` depende del idioma del servidor; la query 2 no lo usa. |
| `PCM03ABM_A`, `PCM10ABM_A` | No se migran | `#BD_PLASTICOS4` nunca se usa en 02. |
| Llaves de texto | Se comparan en mayúsculas y sin espacios finales | Equivale a la colación `SQL_LATIN1_GENERAL_CP1_CI_AS` del servidor. |

**Controles incluidos (celda 10):** `AGN04` y `AGN07` deben tener las mismas filas (falla si un cruce multiplica filas), filas por mes, porcentaje sin descripción / sin oficial / con agencia por defecto / sin `CLIENT_ID` / `TIPO_CTA = NDEF` / `DATE_TIME` o monto que no se convirtió, y porcentaje de transferencias cuya cuenta cruza con `account.<CLAVE_CUENTA>`.

**Verificación:** se ejecutó con PySpark 3.5.1 local sobre datos **sintéticos** de 6 transferencias (`TXNS_CAJA_02\test_nb_txns_caja_02.py`, 19 comprobaciones, todas correctas): filtros de fecha y de usuarios técnicos, los dos formatos de fecha, descripción en español y reparación de acentos, deduplicación de `local_ref`, cruce sin distinguir mayúsculas, vacío → NULL, cuenta de crédito → débito, `TEMPO`, montos no numéricos y 35 columnas. **No se ejecutó en Fabric ni se comparó con la salida real de `MOVIMIENTOS_AGN07` en SQL Server.** Para correr el test en Windows hace falta fijar `PYSPARK_PYTHON` y no usar `python -I`.

**Pendiente para dar por cerrado el notebook:** (1) confirmar `CAL_DESCRIPTION`; (2) resolver con qué columna cruzan las cuentas; (3) aclarar por qué `funds_transfer` empieza el 2026-08-20 y no tiene octubre; (4) decidir el destino de la tabla; (5) comparar conteos y una muestra contra SQL Server para un mes.

### TEMPO_CTAS_PRE en Fabric (2026-11-24)
El usuario pidió que `TEMPO_CTAS_PRE` se guarde como tabla en el esquema `TXNS_CAJA_HND` (antes se calculaba en memoria dentro del notebook de 02). Paso 1 entregado: `TEMPO\SQL_CREATE_TEMPO_CTAS_PRE_fabric.spark.sql` (`CREATE SCHEMA IF NOT EXISTS TXNS_CAJA_HND` y `CREATE TABLE IF NOT EXISTS TXNS_CAJA_HND.TEMPO_CTAS_PRE` con `ACCOUNT_ID`, `TIPO_CTA`, `TIPO_CUENTA_CLASS`, todas `STRING`, Delta). **El usuario no dijo en qué lakehouse va el esquema**: se crea en el lakehouse predeterminado del notebook. Pendiente: el `INSERT` (carga desde `t24_hnd.account`) y cambiar el notebook de 02 para leer esta tabla en vez de calcularla.

Paso 2 (2026-11-24): carga de `TXNS_CAJA_HND.TEMPO_CTAS_PRE` con `TEMPO\SQL_INSERT_TEMPO_CTAS_PRE_fabric.spark.sql` (`INSERT OVERWRITE`, repetible). Es la query `TEMPO\SQL_TEMPO_CTAS_PRE.sql` del usuario traducida a Spark: lee `t24_hnd.account` en vez de `YSERA.DWHOUSE.ACCOUNT_MASTER_HIS`, `closure_date` hace de `ACCT_CLOSE_DATE` (vacío o NULL = cuenta abierta; hoy viene vacía en todas las filas), `CATEGORY` se convierte con `TRY_CAST`, y se conserva el `CASE` de 79 códigos y la exclusión de `SRV`/`NDF`. El `DISTINCT` del original quedó comentado; no hace falta porque `account` tiene una fila por `account_id`. Probado en local con 8 cuentas sintéticas (abierta, cerrada, SRV, NDF, categoría no numérica): resultado correcto. **No se ejecutó en Fabric.** Sigue abierta la duda de si `account_id` es la clave con la que cruzan las transferencias (solo cruzó el 13 %%).

### Validación del notebook del reporte ATM y columna FECHA (2026-11-25)
**Validación:** `TABLA_SWITCH\codigo\nb_reporte_atm.py` equivale a la **segunda** consulta de `3- QUERY ATM.sql` (la de "TABLA NUEVA", que lee `YSERA.SWITCH.SWITCH`). Se comparó por programa: los 11 `CASE` de `EMISOR` y los 33 de `TRANSACCIONES` coinciden código por código y etiqueta por etiqueta. Filtros iguales (`status = 0210`, `respcode IN (001, 000)`, `acqinst = 8000`, periodo por `capdate`), mismos grupos y `COUNT(*)` / `SUM(CAST(txnamt AS NUMERIC))`. **No cubre la primera consulta** (lee `HNBNK_T24.ITXN_SWITCH`, con otros filtros: `status = 210`, `respcode = 0`, excluye `Compra` y prefijos 97 y 37, y agrega la columna `TIPO`).
**Columna nueva `FECHA`:** `to_date(capdate, "yyMMdd")`, primera columna y parte del `GROUP BY`; el reporte pasa a ser **diario** (antes un solo renglón por combinación en todo el periodo). No existe en la consulta original. Si `capdate` no se puede convertir, `FECHA` queda NULL y la fila se conserva; la celda 5 cuenta esas filas. `MOV_ATM_HND` queda con 8 columnas (`FECHA DATE` + las 7 anteriores); la escritura usa `overwriteSchema`, así que reemplaza la tabla existente de 7 columnas. `capdate` sigue siendo una **hipótesis** (fecha de posteo). Probado en local con 8 filas sintéticas.

### Ajustes por la captura de `switch_hnd` (2026-11-25)
La captura del explorador muestra `switch_hnd` y `mov_atm_hnd` dentro del lakehouse **`lh_canales_offload_silver_dev`** (workspace `ws_vadi_squad-transversal_datalab`), esquema `CAN_OFF_MOV_ATM`, con 10 columnas y `capdate` como texto `yymmdd` (`260422`, `260201`). Cambios: (1) `DESTINO_LAKEHOUSE` de `nb_switch_minima_ATM.py` y `nb_reporte_atm.py` pasa de `lh_canales_productividadAgencia_silver` a **`lh_canales_offload_silver_dev`**; con el nombre anterior la protección del lakehouse predeterminado habría detenido ambos notebooks. Se actualizó también `05_create_tablas_atm.spark.sql`. Se resuelve la duda "Agencia / Agencias" de la sección 16: el nombre real es otro. (2) `FECHA` ahora es `to_date(trim(capdate), "yyMMdd")` solo si `capdate` tiene exactamente 6 dígitos; sin esa guarda, un `capdate` de 5 dígitos hace fallar el notebook (error del analizador de fechas de Spark, comprobado en local). **Observación:** en la muestra, `acc_termid` trae valores como `7.2`, `7.1`, `4035`, `131`, `232`, `00000103`; `CAJERO = SUBSTRING(acc_termid, 6, 3)` queda vacío o con otro significado en la mayoría. Esas filas eran de adquirente `4000`, no `8000`, así que no entran al reporte, pero conviene revisar `acc_termid` en las filas `8000`.

### Validación de `acc_termid` / `CAJERO` con datos reales (2026-11-25, carpeta `TABLA_ATM`)
Resultados de `TABLA_SWITCH\queries\06_validar_acc_termid.spark.sql` (consultas 1 a 3; la 4, de POS, no se corrió): las **25 759** filas del reporte (`status 0210`, `respcode 000/001`, `acqinst 8000`) tienen `acc_termid` de 8 caracteres (`SHN00003` a `SHN00668`) y `CAJERO` no queda vacío en ninguna (`SHN00109` -> `109`). En `tm_c2_tlfplus` con `term_fiid = 8000`: 33 054 filas de 8 caracteres y 26 de 9 (`SHN00049X`, no entran al reporte). Con el filtro de adquirente 8000 todo es de cajeros; los valores cortos vistos antes (`7.2`, `4035`) eran de adquirente 4000. **Conclusión: `SUBSTRING(acc_termid, 6, 3)` es correcto para el reporte; el mapeo de `acc_termid` de POS no lo afecta.** Observación: `acc_ident` (RED) trae variantes del mismo nombre (`FICORED` / `FICORED HN`, `BANRED` / `BANRED HN`); la consulta original agrupa por ese valor tal cual y el notebook también, así que cada variante sale como una fila aparte.

## 19. Sesión 2026-12-01: GPS del 23 al 30-nov, qué hace el script 01 y notebooks de los scripts 01 a 05

### Qué se pidió
1. Llenar el GPS (`GPS_Bitacora_Offload.xlsx`) con la mañana y la tarde del 23 al 27 de noviembre y del 30 de noviembre. Lo que indicó el usuario: esos días hizo los scripts 01 a 04 de `TxnsCaja\TxnsCaja`, y hubo una **sesión con Jean Pierre** sobre la carga de los CSV.
2. Explicar qué hace `SQLQ-01-TXNS_CAJA_MES_VDWH_P1.sql`.
3. Decidir si el script se arma en PySpark o con el mismo SQL dentro de Fabric.
4. Armar los notebooks de los primeros 5 scripts. **Son uno por script** (la primera entrega fue un solo notebook y el usuario lo corrigió).

### GPS (23 al 30-nov)
Se agregaron 12 filas (4 h por franja) al GPS y 6 días a `Resumen por día` (el total ahora suma hasta la fila 34); la hoja `Cómo usar y supuestos` tiene la nota I. Respaldo previo: `GPS_Bitacora_Offload.bak_20261130.xlsx`.

| Día | Mañana | Tarde |
|---|---|---|
| 23-nov | Origen de `TEMPO_CTAS_PRE` y `CAL_DESCRIPTION` (Mixto) | Esquema de las fuentes en Fabric y validación de datos (Registrado) |
| 24-nov | Notebook de TxnsCaja 02 y pruebas locales (Registrado) | `TEMPO_CTAS_PRE` como tabla y `NB_SWITCH` (Mixto) |
| 25-nov | Validación del reporte ATM y `acc_termid` (Registrado) | **Script 01** (Deducido) |
| 26-nov | **Script 03** (Deducido) | **Script 04** y revisión de 01 a 04 (Deducido) |
| 27-nov | Documentos de despliegue de Tengo y ATM (Registrado) | Cierre de 01 a 04 y pendientes (Deducido) |
| 30-nov | **Sesión con Jean Pierre** (Registrado) | Pendiente del FTP con SETI (Mixto) |

**Por confirmar con el usuario:** (a) los scripts 01, 03 y 04 no tienen archivos propios en la carpeta; el día de cada uno es una deducción y se interpretó "realicé los scripts" como migrarlos a Fabric; (b) la franja de la sesión con Jean Pierre (se puso en la mañana del 30); (c) los documentos de despliegue tienen fecha del 27-nov 00:27 a 00:49: si se trabajaron la noche del 26, mover la fila.

### Sesión con Jean Pierre (carga de los CSV)
Lo indicó el usuario, sin más detalle del que sigue. La carga de los archivos CSV se hace **a través de un pipeline (PL)**; Jean Pierre explicó el paso a paso y la sesión quedó **grabada**. Como el archivo se **actualiza periódicamente**, hay un **paso adicional por FTP** que Jean Pierre desconoce: lo consultará con SETI, y SETI citará al equipo para explicar cómo se actualiza el archivo por FTP. **Pendiente:** esa cita y el procedimiento del FTP. El nombre del archivo, el pipeline y la frecuencia de actualización no constan en ningún archivo.

### Qué hace `SQLQ-01-TXNS_CAJA_MES_VDWH_P1.sql` (leído completo, sin ejecutar)
Arma `MOVIMIENTOS_AGN01`, la tabla de transacciones de ventanilla (Teller) del 2026-03-01 al 2026-12-31.
1. **Limpieza (líneas 3 a 10):** `DROP` de `AGN00`, `AGN01`, `AGN06`, `AGN07`, `AGN08`, `AGN_COD` y `AGN_COD1`. Si alguna no existe, el `DROP` falla. Borra `AGN06`, `AGN07` y `AGN08`, que crean el 02 y el 04: por eso el orden es 01, 02, 03, 04.
2. **Catálogos (líneas 17 a 46):** `#CODE_DESC` (descripción del `TRANSACTION_CODE` de ventanilla: `CORRELATIVO` 2 = español y, si es `NULL`, el 1 = inglés), `#CODE_DESC2` (`CAL_DESCRIPTION` de `FT_TXN_TYPE_CONDITION_DESCRIPTION_MV_V01`, correlativo 1; **este script no la usa después**, sirve al 02) y `#COBRANZAS` (nombre del contrato de cobranza).
3. **`MOVIMIENTOS_AGN00` (líneas 52 a 84):** `TELLER` + `TELLER_LOCAL_REF` (por `TELLER_ID`) + `TELLER_FINANCIAL_SERVICES_LOCAL_REF` (por `TFS_REFERENCE`). `CODIGO_AGENCIA` = `LR_AGENCY_CODE` de `TELLER_LOCAL_REF` y, si es `NULL`, el de `TFS_LOCAL_REF`. Año, mes, día, día de la semana y hora salen de `DATE_TIME`.
4. **Cliente por tarjeta de crédito (líneas 89 a 116):** `#BD_PLASTICOS`, `#PRECARD_DOC`, `#CARD_DOC` y `#BD_CARDNBR` buscan en `PCM03ABM_A` y `PCM10ABM_A` el número de cliente único de cada tarjeta (categoría `'0'` y `'E'`, el documento más reciente por `NUMUSU`).
5. **`MOVIMIENTOS_AGN01` (líneas 121 a 156):** `AGN00` + descripción del código + cobranza + cliente. `CLIENT_ID` = primero no nulo entre `CUSTOMER_1`, `CUSTOMER_2`, `CLIENT_ID` de `TFS` y el número de cliente único de la tarjeta. `TELLER_ID` pasa a `CODIGO_BASE_ID`. Quedan 24 columnas.
6. **Control (líneas 160 a 170):** conteo por mes y día.

**Observaciones:** `AGN01` queda sin agencia, `FLAG_TXNS` ni clasificación de cliente (lo agrega el 03). Los `LEFT JOIN` podrían multiplicar filas si `TELLER_LOCAL_REF` repite ids (en Fabric `funds_transfer_local_ref` sí los repetía). `PCM03ABM_A` y `PCM10ABM_A` **sí se usan en el 01** (aportan `CLIENT_ID` cuando solo hay tarjeta) aunque en el 02 no afectan el resultado (sección 18); en Fabric figuran como "no existe". Las fechas están fijas a 2026.

### Decisión: lógica en Spark (DataFrame / Spark SQL) dentro de notebooks de Fabric
- Las tablas están en el lakehouse (`t24_hnd`): el endpoint T-SQL de un lakehouse es de solo lectura, así que no admite `SELECT INTO` ni `UPDATE`. Habría que copiar los datos a un Warehouse.
- El T-SQL hay que adaptarlo igual (`ISNULL`→`COALESCE`, `DATENAME`/`DATEPART`, `#temp`, `SELECT INTO`).
- Se eligió dejar la lógica cercana al SQL original, con los parámetros, la limpieza (vacío→`NULL`, acentos, fechas en dos formatos, deduplicación de `local_ref`) y los controles en Python. Es el mismo enfoque del notebook del 02 y de `TEMPO_CTAS_PRE`.

### Notebooks de los scripts 01 a 05 (`Offload\TXNS_CAJA_01_05\`)
Son **cinco**, uno por script, y **se ejecutan en orden 01 → 05**: cada uno lee la tabla que dejó el anterior en `DESTINO_ESQUEMA` (por defecto `TXNS_CAJA_HND`, el mismo esquema de `TEMPO_CTAS_PRE`).

| Notebook | Script | Lee | Escribe |
|---|---|---|---|
| `nb_txns_caja_01.ipynb` | 01 ventanilla | `t24_hnd`: `teller`, `teller_local_ref`, `teller_transaction_desc_mv`, `teller_financial_services_local_ref`, `latam_ag_contract_description_mv` (opcional: `pcm03abm_a`, `pcm10abm_a`) | `MOVIMIENTOS_AGN00` y `MOVIMIENTOS_AGN01` (24 columnas) |
| `nb_txns_caja_02.ipynb` | 02 transferencias | `t24_hnd` (las fuentes de la sección 18) | `MOVIMIENTOS_AGN07` (35 columnas). Mismo código que `TXNS_CAJA_02\nb_txns_caja_02.ipynb` con la celda de escritura unificada |
| `nb_txns_caja_03.ipynb` | 03 (`UPDATE` de `AGN01`) | `AGN01`, `TBL_AGENCIAS_2018M9`, `BD_CLIENTE_SS` | `AGN01` con 7 columnas más (31); reemplaza la tabla |
| `nb_txns_caja_04.ipynb` | 04 (`AGN08`) | `AGN07`, `TBL_AGENCIAS_2018M9`, `BD_CLIENTE_SS` | `MOVIMIENTOS_AGN08` (31 columnas) |
| `nb_txns_caja_05.ipynb` | 05 y `_conteo` | `AGN01` y `AGN08` | copia filtrada en `ESQUEMA_COPIA` (por defecto `TXNS_CAJA_BI`) y conteo por año, mes y día |

**Cómo se tradujo cada parte**
- **01:** `AGN00` filtra por fecha ya convertida (`date_time` llega como `yyMMddHHmm` o como `yyyy-MM-dd HH:mm:ss…`, igual que `funds_transfer`); `teller_local_ref` se reduce a una fila por `teller_id` (mayor `cut_off_date`, luego `ingest_date`); `CODE_DESC` = español con respaldo en inglés; el cliente por tarjeta solo se calcula con `USAR_PCM = True`. Aserciones: `TELLER` = `AGN00` = `AGN01` en filas.
- **03 y 04:** los ~25 `UPDATE` se vuelven 7 columnas calculadas. En `FLAG_TXNS` cada regla solo aplica si el flag sigue `NULL` (gana la primera, en el orden del script) y las tres reglas `OMITIR` van al final y **sobrescriben**; la última (agencias) exceptúa el código `ACCU`. Las listas de códigos se **leyeron de los `.sql` por programa**: 14 reglas en ambos, pero **no son iguales** (el 04 no tiene `925`/`ACRT` en remesas ni `996`/`ACLB` en giros; sí `ACDM`/`ACRA` en general; en omitir trae `ACFR`/`ACPT`: 30 códigos frente a 28). Son repetibles: si `AGN01` ya trae las columnas, se recalculan.
- **04:** `AGN08` = `SELECT DISTINCT` de `AGN07` con `LR_PAY_CODE` en `NULL` (el bloque comentado del script, líneas 7 a 31), y al final se borran las filas con `CAL_INPUTTER` nulo.
- **05:** el filtro `ANIO 2026, MES 3` queda en `COPIA_ANIO` / `COPIA_MES` (`None` = todo). El notebook se detiene si `ESQUEMA_COPIA` es igual a `DESTINO_ESQUEMA` (sobrescribiría las tablas completas con las filtradas).
- **Escritura:** Delta con `overwrite` (como el `DROP` + `SELECT INTO`). `ESCRIBIR = True` por defecto porque los notebooks se encadenan por tablas, pero **se detiene si no se define `DESTINO_LAKEHOUSE`** y si no coincide con el lakehouse predeterminado del notebook (misma protección que los notebooks de ATM). Los controles corren antes de la escritura.

**Supuestos sin confirmar (todos son parámetros de la primera celda)**
1. ~~Los nombres `teller`, `teller_local_ref` y `teller_transaction_desc_mv` en `t24_hnd`~~ **Confirmados el 2026-12-01** con `Data\Tablas_fabric_2.csv` (ver la actualización al final de esta sección).
2. `TBL_AGENCIAS_2018M9` y `BD_CLIENTE_SS` **no existen en Fabric** (Kurt debe entregar sus scripts). Nombres supuestos: `TXNS_CAJA_HND.tbl_agencias_2018m9`, `TXNS_CAJA_HND.bd_cliente_ss`, o en `sharepoint`. Si faltan, 03 y 04 siguen: agencia en `NULL`, cliente `NO DEF`. Con `REQUERIR_REFERENCIAS = True` se detienen.
3. `PCM03ABM_A` y `PCM10ABM_A` no existen en Fabric: `USAR_PCM = False`, así que `CLIENT_ID` no se completa con el cliente de la tarjeta de crédito.
4. `AGN08` se arma con el `SELECT DISTINCT` **comentado** del script 04; la tabla real se creó a mano en Andromeda.
5. `ESQUEMA_COPIA = TXNS_CAJA_BI` (equivalente de `BI_BANCO.MIS_BI`) es un supuesto.
6. Los supuestos del 02 (sección 18: descripción en español, cruce de cuentas por `account_id`, vacío = `NULL`, una fila por `local_ref`) aplican igual al 01. Además, el `DISTINCT` de `AGN08` y el `max` al elegir una clasificación o un cliente único por clave son decisiones del notebook, no del script original.
7. El cruce de `CLIENT_ID` con `CUSTOMER_ID` compara texto; si `customer_id` viene como número decimal (`123.0`) no cruzará: revisar el porcentaje de `NO DEF`.

**Verificación:** `TXNS_CAJA_01_05\test_nb_txns_caja_01_05.py` corre los 5 notebooks seguidos con PySpark 3.5.1 local sobre datos **sintéticos** de pocas filas (33 comprobaciones, todas correctas): fechas en los dos formatos, ventana de fechas, deduplicación de `teller_local_ref` y de la tabla de agencias (no multiplican filas), descripción en español con respaldo y acentos reparados, `CLIENT_ID`, agencia por `local_ref` y por `TFS`, flags (remesas, `OMITIR` por código y por agencia, `ACCU` exceptuado, `996` = giros en el 03 y sin regla en el 04), `NO DEF`, 24/31 columnas, borrado de `CAL_INPUTTER` nulo y las mismas columnas en `AGN01` y `AGN08`. **No se ejecutó en Fabric ni se comparó con la salida real de Andromeda.** Para correrlo en Windows hay que fijar `PYSPARK_PYTHON` y no usar `python -I`; escribir Parquet o Delta no funciona en local (por eso la prueba no escribe: `ESCRIBIR = False` y las tablas pasan de un notebook al otro como vistas temporales). El test **no hace falta para llevar los notebooks a Fabric**.

### Pendiente
- Ejecutar los 5 notebooks en Fabric y comparar conteos (por mes y día) y una muestra contra `MOVIMIENTOS_AGN01` / `AGN08` de Andromeda.
- Confirmar los nombres de las tablas de ventanilla en `t24_hnd` (listar el esquema y ampliar `Tablas_fabric.csv`).
- Conseguir con Kurt los scripts de `TBL_AGENCIAS_2018M9` y `BD_CLIENTE_SS`, y decidir qué se hace con `PCM03ABM_A` / `PCM10ABM_A`.
- Fijar `DESTINO_LAKEHOUSE` y confirmar `ESQUEMA_COPIA`.
- Los scripts 06, 07, 08 y `P4` (que insertan en `MOVIMIENTOS_TXNS_CAJA_2018` y le hacen `UPDATE`) **aún no tienen notebook**.
- Cita con SETI sobre la actualización periódica del CSV por FTP (Jean Pierre).
- Confirmar con el usuario las tres fechas del GPS marcadas arriba.

### Actualización 2026-12-01 (tarde): `Tablas_fabric_2.csv` y las resoluciones del DWH

**Notebook de esquema ampliado.** `Data\nb_esquema_tablas_01_05.py` busca en Fabric **todas** las fuentes de los scripts de `TxnsCaja\TxnsCaja` (01 a 08, `P4` y la versión anterior del 04), no solo las de los 5 primeros: valida columnas obligatorias y opcionales, imprime todas las columnas de cada tabla con su tipo, marca las que faltan como `NO EXISTE` con sugerencias de nombres parecidos, agrega la columna `scripts` y tiene la opción `VOLCAR_TODO_EL_ESQUEMA` (todas las columnas de `t24_hnd` a un CSV). Sumó también `account_closed`. En los scripts 06 a `P4` casi todo lo que se lee son tablas que arman los notebooks 01 a 05 (`MOVIMIENTOS_AGN01/08`, `MOVIMIENTOS_TXNS_CAJA_2018`), más `TBL_ZONA_AGENCIAS` y `BASE_IDENTIFICICAR_AGENCIAS_AD` (08, activas), `TXNS_AGENCIAR2` (`P4`, solo un `SELECT TOP 10`) y `DEPT_ACCT_OFFICER` (08, solo en código comentado).

**Resultado (`Data\Tablas_fabric_2.csv`, es el resumen por tabla, sin las columnas):**
| Fuente | Estado |
|---|---|
| `teller` (53 columnas), `teller_local_ref` (24), `teller_transaction_desc_mv` (7), `teller_financial_services_local_ref` (25), `latam_ag_contract_description_mv` (5), `funds_transfer` (82), `funds_transfer_local_ref` (30), `ft_txn_type_condition_description_mv` (7), `account` (215), `dept_acct_officer` (18) | Existen en `t24_hnd` con las columnas obligatorias. Los nombres supuestos para el 01 eran correctos. En `teller_transaction_desc_mv` la descripción se llama **`desc`** (no `description`; el notebook 01 ya lo maneja). |
| `TXNS_CAJA_HND.tempo_ctas_pre` | Existe (3 columnas). |
| `pcm03abm_a`, `pcm10abm_a` | **No encontradas** (siguen con `USAR_PCM = False`). |
| `TBL_AGENCIAS_2018M9`, `BD_CLIENTE_SS`, `TBL_ZONA_AGENCIAS`, `BASE_IDENTIFICICAR_AGENCIAS_AD`, `TXNS_AGENCIAR2` | **No encontradas** en `TXNS_CAJA_HND` ni en `sharepoint` (las entrega Kurt). |
| `MOVIMIENTOS_AGN00/01/07/08`, copias en `TXNS_CAJA_BI`, `MOVIMIENTOS_TXNS_CAJA_2018` | No existen todavía (se crean al ejecutar los notebooks). |

**Dónde se usan los dos campos faltantes (búsqueda en todos los `.sql` y `.txt`):**
- `CAL_DESCRIPTION`: solo en `SQLQ-01` (línea 34, `#CODE_DESC2`, que el script 01 **nunca vuelve a usar**) y en `SQLQ-02` (línea 9; la une en la línea 143 para armar `CODE_DESCRIPCION` en `AGN05`). Esa descripción llega a `AGN07`, `AGN08` y `MOVIMIENTOS_TXNS_CAJA_2018`.
- `ACCT_CLOSE_DATE`: ningún script de TxnsCaja lo lee directamente. Está en `2.2 - BD_Cliente_SS\P3-SQL-PASIVOS & PRESTAMOS.sql`: columna de `TEMPO_CTAS_PRE` (líneas 487-488), `DELETE … ACCT_CLOSE_DATE IS NOT NULL` en `TEMPO_CTAS_PRE` (líneas 515 y 548) y en `PASIVO_VIGTOTAL` (línea 549), y en el `SELECT INTO PASIVO_VIGTOTAL` (línea 537). El 02 solo toma `ACCOUNT_ID`, `TIPO_CTA` y `TIPO_CUENTA_CLASS` de `TEMPO_CTAS_PRE`, pero esa tabla ya viene sin cuentas cerradas.

**Resoluciones del DWH** (hoja `TablasAMigrarAndromeda` con la columna "RESOLUCIÓN DWH" y mensajes de Jean Pierre del 23 y 24-nov; las confirma el DWH, no se verificaron todavía con datos de Fabric):
| Campo | Resolución |
|---|---|
| `ft_txn_type_condition_description_mv.cal_description` | Es el **`description` del `correlativo` 2**. T24 guarda la descripción como multivalor: `correlativo` 1 = `description` (en inglés) y `correlativo` 2 = `cal_description`. **Corrige la hipótesis de la sección 18** (español con respaldo en inglés): si un tipo no tiene `correlativo` 2, queda `NULL`. |
| `account.acct_close_date` | **Unir con `t24.account_closed`** (`account_id` en `account`, `account` en `account_closed`) y usar **`fecha_cancelacion_real`**, el día exacto en que se canceló la cuenta. `fecha_cancelacion` es solo la fecha en que se procesó en el DWH (sirve para reportes que usan esa fecha); "lo ideal es la real". **Corrige la sección 18**, donde `closure_date` venía vacía y se decía que no había forma de saber cuáles cuentas estaban cerradas. |

**Qué se cambió**
- `nb_txns_caja_02.ipynb` (en `TXNS_CAJA_02\` y en `TXNS_CAJA_01_05\`): `CAL_DESCRIPTION_MODO = "CORRELATIVO_2"` por defecto (quedan `ES_CON_RESPALDO` y `CORRELATIVO_1` como alternativas); `EXCLUIR_CUENTAS_CERRADAS = True` con los parámetros `TABLA_CERRADAS = "account_closed"`, `CERRADAS_CLAVE = ["account", "account_id"]` (usa la primera que exista) y `CERRADAS_FECHA = "fecha_cancelacion_real"`. `TEMPO_CTAS_PRE` excluye las cuentas con fecha de cancelación real. El notebook valida las columnas de `account_closed` y se detiene si no coinciden, e imprime cuántos tipos de transacción quedan sin descripción y cuántas cuentas cerradas excluye. Respaldo: `TXNS_CAJA_02\nb_txns_caja_02.bak_20261201.ipynb`.
- `TEMPO\SQL_INSERT_TEMPO_CTAS_PRE_fabric.spark.sql`: `ACCT_CLOSE_DATE` sale de `account_closed.fecha_cancelacion_real` (antes `closure_date`). Respaldo: `…bak_20261201.spark.sql`.
- `nb_txns_caja_01.ipynb`: la nota de supuestos quedó como confirmada.
- Pruebas: se agregaron cuentas cerradas y abiertas, y un tipo con solo `correlativo` 1; 37 comprobaciones correctas con datos sintéticos (`TXNS_CAJA_01_05\test_nb_txns_caja_01_05.py`). No se ejecutó en Fabric.

**Sin confirmar / pendiente**
- Los nombres exactos de las columnas de `t24_hnd.account_closed` (el notebook asume `account` o `account_id` y `fecha_cancelacion_real`): correr `nb_esquema_tablas_01_05.py` y ver la fila `ACCOUNT_CLOSED`.
- Si `account_closed` trae más de una fila por cuenta (reaperturas). El SQL de `TEMPO_CTAS_PRE` toma la fecha más reciente (`MAX`) y el notebook excluye la cuenta si alguna fila trae fecha; confirmar con el DWH.
- Si, al excluir cuentas cerradas, cae mucho el cruce de `TIPO_CTA` (el control de `NDEF` del notebook 02).
- Las 6 tablas de apoyo y `PCM03ABM_A` / `PCM10ABM_A` siguen sin existir en Fabric.

### Actualización 2026-12-01 (noche): `SC_VENTAS` en Fabric (se va completando)

**Contexto.** El usuario agregó `2.2- TxnsCaja\TxnsCaja\SC_VENTAS.SQL` y pidió armar en Fabric el código de `SC_VENTAS`, la tabla que consume la query de cartera pasivos (`2.1.1`, desde `ANDROMEDA_BUENO.MIS_BI.MIS_BI.SC_VENTAS`). Primero se recopiló dónde están las tablas en Fabric y luego se escribieron los dos notebooks descritos al final de este apartado. Se va ampliando.

**Qué es el archivo.** Es igual (salvo espacios) a `sc_ventas_script.txt` del 18-nov: un solo `INSERT INTO MIS_BI.MIS_BI.SC_VENTAS` de la rama **`PRODUCTO = 'SEGUROS'`** (45 líneas), sin lista de columnas (el orden es posicional). Carga las pólizas con `FECHA_PRIMER_PAGO` entre el primer día del mes de `@ParamFecha` y esa fecha. La primera columna es `CONVERT(CHAR(8), @ParamFecha, 112)` (la `ANCLA`). Los montos van en 0. `STATUS` = `VIGENTE` si `DESC_ESTADO_CERT = 'Activo'`, si no `CANCELADO`. La query 2.1.1 filtra `ANCLA = '20260930'`, `PRODUCTO IN ('AHORROS','CDS','CHEQUES')` y `STATUS = 'VIGENTE'`: **la rama SEGUROS no llega a ese reporte** y faltan los `INSERT` de esos productos (ver preguntas abiertas).

**Fuentes del script y su equivalente en Fabric** (mapeo entregado por Jean Pierre y Sariel; los nombres `inx.`, `t24.` y `abk.` son los del mapeo: en el lakehouse los esquemas llevan el sufijo `_hnd`, confirmado para `t24_hnd`, y `abk_hnd` aparece en `lh_canales_offload_silver_dev`):
| Tabla en Andromeda | Para qué se usa en el script | Nombre en Fabric |
|---|---|---|
| `HNBNK_SEGUROS.HN_SC_SEGUROS` (`SE`) | Tabla base: pólizas | **`inx.vw_movs_banco_inxxu`** (una vista). **Sus columnas pueden tener otros nombres**; el script usa `FECHA_PRIMER_PAGO`, `NUMERO_CUENTA`, `ENTIDAD2`, `EMPLEADO`, `DESCRIPCION_PRODUCTO`, `NUMERO_CERTIFICADO`, `DESCRIPCION_PLAN`, `MONEDA_POLIZA`, `DESC_ESTADO_CERT`, `SUCURSAL`, `IDENTIFICACION` |
| `HNBNK_T24.CUSTOMER_LEGAL_ID_MV` (`LEG`) | `IDENTIFICACION` → `CUSTOMER_ID` | supuesto `t24_hnd.customer_legal_id_mv` (sin verificar) |
| `HNBNK_T24.CUSTOMER` (`CUS`) | `ACCOUNT_OFFICER` y `TARGET` del cliente | supuesto `t24_hnd.customer` (sin verificar) |
| `HNBNK_T24.CUSTOMER_OTHER_OFFICER_MV` (`CO`, `CORRELATIVO` = 1) | Agencia del cliente | supuesto `t24_hnd.customer_other_officer_mv` (sin verificar) |
| `EROS.V_DEPT_ACCT_OFFICER_DIMENSION` (`DAOEJ`, `STATUS = 'A'`) | Nombre de la banca del oficial | **`t24.dept_acct_officer`** y **`t24.dept_acct_officer_his`** |
| `MIS_BI.MIS_BI.SC_BANCA_PASIVOS` (`BAN`, `CORRELATIVO` = 1) | Banca por `TARGET` | **se arma de `HNBNK_T24.TARGET_DESCRIPTION_MV`** (ver abajo) |
| `MIS_BI.MIS_BI.MAESTRO_CONSOLIDADO` (`M`) | Define el canal (`AGENCIA` / `SIN ASIGNAR`) | **`lh_canales_offload_silver_dev` → esquema `ARCHIVOS_KNIME` → `maestro_consolidado`** (lakehouse **silver**, no el bronze de `t24_hnd`) |
| `DWHOUSE.MG_AGENCIAS_GENERALES@HN` | (aparece en el mapeo de `SC_VENTAS`; el uso exacto no consta en este script) | `abk.mg_agencias_generales` |
| `HNBNK_ABK.PR_PRESTAMOS` | idem (probablemente las ramas de préstamos) | `abk.pr_prestamos` |
| `DWHOUSE.ACCT_ACTIVITY_DAILY` | idem (probablemente las ramas de cuentas) | `t24.acct_activity` |
| `DWHOUSE.ACCOUNT_MASTER_HIS` | idem; en el 02 ya se vio que `t24.account` **no** es la historia | `t24.account` |

Las cuatro últimas filas vienen del mismo mapeo (columna `PROCESO` = `SC_VENTAS`) pero **este archivo no las usa**: apuntan a las demás ramas de `SC_VENTAS` (cuentas, préstamos), que todavía no se han recibido. Del mapeo solo se vieron las filas 2 a 8 (la primera, `SC_BANCA_PASIVOS`, tiene el nombre de Fabric cortado en la captura).

**`SC_BANCA_PASIVOS` (lo indicó el usuario).** Se arma así: `SELECT *` de `TARGET_DESCRIPTION_MV` con `CORRELATIVO = 2`, más una columna `BANCA` según `TARGET_ID`:
- `'1','2','3','5','11'` → `BANCA CORPORTIVA` (así, con ese error de escritura)
- `'4','10','17','20'` → `BANCA EMPRESEARIAL` (idem)
- `'7','13','14','16','24'` → `BANCA MAS`
- `'6','19','22','23'` → `BANCA PRIVADA`
- cualquier otro → `CONSUMO`

(Está en `TEMPO\SQLQuery_SC_BANCA_PASIVOS.sql`.) **Inconsistencia sin resolver:** `SC_VENTAS` une con `BAN.CORRELATIVO = 1`, pero la consulta que arma `SC_BANCA_PASIVOS` deja solo las filas con `CORRELATIVO = 2`. Si la tabla se llenó exactamente con esa consulta, ese `LEFT JOIN` no encuentra nada y `BANCA_CLIENTE` y `TARGET_ID` quedan `NULL`. Para confirmarlo hay que ver en Andromeda qué valores de `CORRELATIVO` tiene realmente `SC_BANCA_PASIVOS` (`SELECT DISTINCT CORRELATIVO FROM MIS_BI.MIS_BI.SC_BANCA_PASIVOS`). Los nombres con error (`CORPORTIVA`, `EMPRESEARIAL`) se conservan hasta que alguien confirme si son los valores que esperan los reportes.

**Detalles del código original a tener en cuenta al traducirlo**
- `STAGE2_ETL.LibPrevia.GetStringSplit` (separa por `-` y toma la parte 1 o 2) y `GetPrimerDiaMes` son funciones propias de SQL Server: se traducen a `split` y `trunc(..., 'MM')` en Spark.
- `WHEN M.PERFIL = NULL` **nunca es verdadero** en SQL (debería ser `IS NULL`): se mantiene el comportamiento original salvo que se decida corregirlo.
- Las columnas de salida del `INSERT` (por posición: `ANCLA`, `FECHA_PRIMER_PAGO`, `ANIO`, `MES`, `DIA`, `PERFIL`, `CODIGO_AGENCIA_CLIENTE`, `OFICIAL_CLIENTE`, `BANCA_CLIENTE`, `COD_PRODUCTO`, `CODIGO_AGENCIA_PRODUCTO`, `OFICIAL_PRODUCTO`, `BANCA_OFICIAL`, `PRODUCTO`, `SUBPRODUCTO`, `COD_SUBPRODUCTO_2`, `SUBPRODUCTO_2`, `MONEDA`, `MONTO_LPS`, `MONTO_ORIGINAL`, `SALDO_PROM_LPS`, `SALDO_PROM_ORIG`, `MONTO_DESEMBOLSO`, `STATUS`, `CODIGO_EMPLEADO`, `CODIGO_AGENCIA_ACTUAL_PRODUCTO`, `FACTOR_CAMBIO`, canal asesor, `TARGET_ID`) no coinciden en nombre con las que lee la query 2.1.1 (`SALDO_PROMEDIO_ORIGINAL`, `SALDO_PROMEDIO_LPS`): los nombres reales de la tabla `SC_VENTAS` los define su `CREATE TABLE`, que no se ha visto.

**Preguntas abiertas**
1. ¿Se arma solo la rama `SEGUROS` (lo que trae el archivo) o también las de `AHORROS`, `CDS` y `CHEQUES` (las que usa la 2.1.1)? Falta recibir esos `INSERT`.
2. ¿Qué valor toma `@ParamFecha` y cómo se carga: se acumula una carga por `ANCLA` o se reescribe la tabla?
3. `SC_VENTAS` ya existe en Fabric por la ingesta del SQL pool (sección 13: `HN_NAP_HO_MISBI_F.SC_VENTAS`, ids 26 y 2600). ¿Se reconstruye para dejar de depender del SQL pool?
4. Columnas reales de `inx.vw_movs_banco_inxxu`, `t24_hnd.customer*` y `dept_acct_officer`: correr `Data\nb_esquema_tablas_01_05.py` (ya incluye estas fuentes con los nombres de arriba como candidatos) y pasar el CSV.
5. La inconsistencia de `CORRELATIVO` de `SC_BANCA_PASIVOS` (arriba).
6. Cómo se lee `maestro_consolidado` (lakehouse silver) desde un notebook cuyo lakehouse predeterminado es el bronze: con el nombre completo `lh_canales_offload_silver_dev.ARCHIVOS_KNIME.maestro_consolidado` si ambos están en el mismo workspace; sin verificar.

**Notebooks entregados (`Offload\SC_VENTAS\`)**. Se ejecutan en este orden:
| Notebook | Qué hace | Lee | Escribe |
|---|---|---|---|
| `nb_sc_banca_pasivos.ipynb` | Arma `SC_BANCA_PASIVOS`: filas de `target_description_mv` con `CORRELATIVO` 2 (parámetro `CORRELATIVO`) + columna `BANCA` según la regla de arriba (textos con sus errores, parámetro `BANCAS`) | `t24_hnd.target_description_mv` (nombre supuesto) | `DESTINO_ESQUEMA.SC_BANCA_PASIVOS` (sobrescribe) |
| `nb_sc_ventas.ipynb` | Rama `SEGUROS` de `SC_VENTAS`: 29 columnas en el orden del `INSERT` | vista de seguros (`inx.vw_movs_banco_inxxu`), `t24_hnd.customer_legal_id_mv`, `customer`, `customer_other_officer_mv`, `dept_acct_officer`, `SC_BANCA_PASIVOS` y `lh_canales_offload_silver_dev.ARCHIVOS_KNIME.maestro_consolidado` | `DESTINO_ESQUEMA.SC_VENTAS`: **borra las filas de esa `ANCLA` con `PRODUCTO = 'SEGUROS'` y agrega las nuevas** (el `INSERT` original solo agregaba y repetirlo duplicaba) |

Parámetros de `nb_sc_ventas`: `FECHA_PARAM` (el `@ParamFecha`; por defecto `2026-09-30`, la `ANCLA` que usa la 2.1.1), `VISTA_SEGUROS`, `SEGUROS_COLS` (nombre que usa el script → columna de la vista, editable), `TABLAS_T24`, `MAESTRO`, `BANCA_CORRELATIVO` (1, como el original), `CORREGIR_PERFIL_NULL` (`False`), `DEDUPLICAR` (`True`). Escritura con `ESCRIBIR = True`, protegida: se detiene si no se define `DESTINO_LAKEHOUSE` o no coincide con el lakehouse predeterminado. `DESTINO_ESQUEMA = TXNS_CAJA_HND` es un supuesto; **no usar `HN_NAP_HO_MISBI_F`**, donde está la `SC_VENTAS` que copia la ingesta del SQL pool.

**Cómo se tradujo:** `GetStringSplit(x,'-',n)` → `split` por `-` (parte n; `NULL` si no existe); `GetPrimerDiaMes(@paramfecha)` → `trunc(fecha, 'MM')`; el filtro `CONVERT(date, FECHA_PRIMER_PAGO, 111) BETWEEN … AND @paramfecha` acepta `yyyy-MM-dd` y `yyyy/MM/dd` y es inclusivo en ambos extremos; la agencia del oficial se cruza con `concat(substring(ACCOUNT_OFFICER,1,4), '00000000') = DEPT_ACCT_OFFICER_ID` y `STATUS = 'A'` (si `dept_acct_officer` no trae `STATUS`, no se filtra y se avisa); `MONEDA`: `DOLAR`→`USD`, `LEMPIRA`→`HNL`, cualquier otra → `NULL`; `STATUS`: `Activo`→`VIGENTE`, el resto `CANCELADO`; los 5 montos y el factor de cambio van en 0; el canal sigue la regla del original (sucursal `0001` o `6000` → parte 2 de `SUCURSAL`; `PERFIL` del maestro vacío → `SIN ASIGNAR`; si no, `AGENCIA`).

**Decisiones propias (no vienen del original)**
- Los cruces con `customer_legal_id_mv`, `customer`, `customer_other_officer_mv`, `dept_acct_officer`, `SC_BANCA_PASIVOS` y `maestro_consolidado` se **deduplican por su llave** (`DEDUPLICAR = True`) para que no multipliquen pólizas; si `customer_legal_id_mv` tiene un mismo `legal_id` con varios clientes, se toma el de menor `customer_id`. El notebook se detiene si el número de filas cambia.
- **Nombres de columnas de salida:** el `INSERT` no lleva lista de columnas. Se usaron los que lee la query 2.1.1: `FECHA_APERTURA` (2.ª posición, donde el `INSERT` pone `FECHA_PRIMER_PAGO`), `SALDO_PROMEDIO_ORIGINAL` y `SALDO_PROMEDIO_LPS` (el `INSERT` los llama `SALDO_PROM_ORIG` / `SALDO_PROM_LPS`). Los nombres reales los define el `CREATE TABLE`, que no se ha visto.
- `PRODUCTO` = `SEGUROS`; `CANAL_ASESOR` es la columna sin alias del `INSERT` (la que tiene el alias está comentada).

**Lo que el notebook mide y avisa:** pólizas del periodo frente a filas finales; `FECHA_PRIMER_PAGO` que no se pudo convertir en toda la vista; porcentaje sin cliente (`IDENTIFICACION` que no cruza), sin `BANCA_CLIENTE`, sin `BANCA_OFICIAL`, sin agencia del cliente y con `MONEDA` no reconocida; distribución de `STATUS` y `CANAL_ASESOR`; y un aviso si **ningún** cliente obtiene `BANCA_CLIENTE` (la inconsistencia de `CORRELATIVO`: con `SC_BANCA_PASIVOS` armada con 2 y el cruce con 1, ocurre siempre; se corrige con `BANCA_CORRELATIVO = 2`).

**Verificación:** `SC_VENTAS\test_nb_sc_ventas.py` corre los dos notebooks con PySpark 3.5.1 local y datos **sintéticos** de pocas filas (25 comprobaciones, todas correctas): solo `CORRELATIVO` 2 y los textos de banca originales; ventana de fechas (primer día del mes incluido, antes y después excluidos, formato `yyyy/MM/dd`); `legal_id` repetido sin multiplicar filas; agencia del cliente (`CORRELATIVO` 1); `BANCA_OFICIAL` solo con `STATUS = 'A'`; `GetStringSplit`; `MONEDA`; `STATUS`; canal por sucursal y `SIN ASIGNAR`; `AGENCIA` cuando no hay coincidencia en el maestro; 29 columnas; y que con `BANCA_CORRELATIVO = 1` la banca queda `NULL` (la inconsistencia) y con 2 cruza. **No se ejecutó en Fabric ni se comparó con la `SC_VENTAS` de Andromeda.** Para correrlo en Windows hay que fijar `PYSPARK_PYTHON` y no usar `python -I`; el test no escribe nada.

**Pendiente de `SC_VENTAS`**
- Confirmar los nombres: `inx.vw_movs_banco_inxxu` (y sus columnas; si no coinciden con `SEGUROS_COLS`, el notebook se detiene y las muestra), `t24_hnd.customer*`, `dept_acct_officer` y `target_description_mv`; correr `Data\nb_esquema_tablas_01_05.py` (ya incluye estas fuentes).
- Resolver la inconsistencia de `CORRELATIVO` con Kurt (`SELECT DISTINCT CORRELATIVO FROM MIS_BI.MIS_BI.SC_BANCA_PASIVOS` en Andromeda).
- Recibir los `INSERT` de `AHORROS`, `CDS` y `CHEQUES` (cuentas y préstamos: `acct_activity`, `pr_prestamos`, `mg_agencias_generales`, `t24.account`); sin ellos `SC_VENTAS` no alimenta la query 2.1.1.
- Confirmar `@ParamFecha` y si se acumula una carga por `ANCLA` o se reescribe la tabla.
- Confirmar si los textos `BANCA CORPORTIVA` y `BANCA EMPRESEARIAL` son los que esperan los reportes.
- Comparar conteos contra la `SC_VENTAS` de Andromeda (rama `SEGUROS`, una `ANCLA`).

**Validación de las columnas de `abk_hnd` e `inx_hnd` (2026-12-01).** Ambos esquemas están en el lakehouse **silver** (`lh_canales_offload_silver_dev`; ahí hay también `dbo`, `ARCHIVOS_KNIME`, `CAN_OFF_COR_TENGO`, `CAN_OFF_MOV_ATM` y `dashboard_omc`). Para extraerlas se hizo `Data\nb_esquema_abk_inx.py`; el usuario guardó el resultado en `Data\columnas_esquema_inx_abk.md`.

| Tabla / vista en silver | Resultado |
|---|---|
| `inx_hnd.vw_movs_banco_inxxu` (la vista de seguros, 31 columnas) | Trae todo lo que usa el script, **pero con los nombres sin guion bajo**: `fechaprimerpago` (timestamp), `numerocuenta`, `numeroidentificacion`, `empleado`, `sucursal`, `entidad2`, `descripcionproducto`, `numerocertificado`, `descripcionplan`, `monedapoliza`, `descriestadocert`. Por eso no se encontraban. Además trae `estadocertificado`, `fechaultimopago`, `fechaventa` (timestamp), `nombreempleado`, `nombrescliente`, `categoria`, `region`, `ingest_date` e `ingest_type`. |
| `abk_hnd.mg_agencias_generales` (~90 columnas, en mayúsculas) | `CODIGO_AGENCIA` es **numérico corto** (`smallint`), no el código de 12 dígitos de T24 (`143500000000`); la equivalencia entre ambos **no está verificada**. Trae `NOMBRE_AGENCIA`, `ZONA`, `CODIGO_ZONA`, `CODIGO_REGIONAL`, `AREA`, `ESTADO`, `FECHA_DE_APERTURA`. Podría servir de origen para las tablas de apoyo de agencias, sin confirmar. |
| `abk_hnd.pr_prestamos` (~250 columnas, en minúsculas) | **Casi todo es `string`, incluidas fechas y montos** (`fecha_apertura`, `monto_inicial`, `valor_cuota`…): habrá que convertir los tipos al armar la rama de préstamos. Trae `banca`, `codigo_cliente`, `codigo_agencia`, `numero_prestamo`, `estado`, `cut_off_date`, `ingest_date` (tipo `date`) e `ingest_date_2` (texto). |

**Cambios en `nb_sc_ventas.ipynb` (probados):** `VISTA_SEGUROS` apunta a `lh_canales_offload_silver_dev.inx_hnd.vw_movs_banco_inxxu` y `SEGUROS_COLS` tiene primero el nombre real de la vista y, como respaldo, el del script. Se agregaron tres controles: pólizas repetidas por cuenta, certificado y fecha (por si la vista trae varias cargas con `ingest_date`), valores de la columna de estado del certificado (debe existir `Activo`) y ejemplos de `EMPLEADO` y `SUCURSAL` (el script los separa por `-`). La prueba local se rehízo con la vista tal como es en Fabric (nombres reales y `fechaprimerpago` como `timestamp`): 25 comprobaciones correctas, sin ejecutar en Fabric.

**Por confirmar con datos reales (al correr el notebook):**
- Que `descriestadocert` (y no `estadocertificado`) sea la columna que dice `Activo`. Si fuera la otra, cambiar el primer candidato de `desc_estado_cert`.
- Que `empleado` y `sucursal` vengan con formato `CODIGO-NOMBRE`.
- Que la vista no repita pólizas entre cargas (`ingest_date`).

**Validación con muestras reales (2026-12-01).** Regla del usuario: no suponer; validar con datos. Se usaron `Data\vw_movs_banco_inxxu.parquet` (261 125 filas, 31 columnas) y `Data\maestro_consolidado.parquet` (1 486 filas, 20 columnas). Es una muestra descargada: no consta que sea la tabla completa.

*Vista de seguros (`inx_hnd.vw_movs_banco_inxxu`) — comprobado con datos:*
| Punto | Resultado |
|---|---|
| Columna de estado | **`descriestadocert` trae `Activo`** (51 234 filas) y es la que corresponde a `estadocertificado = ACT` (51 234). Las demás son `Anulado por …` (`ANU`). Confirmada la columna que usa el notebook. |
| `empleado` | Siempre `CODIGO-NOMBRE` (100 %), p. ej. `23503-BRENDA ELIZABETH MEJIVAR CASTILLO`. También hay códigos que parecen genéricos: `12345-LUIS GARCIA` (70 477 filas), `99999999-PEDRO PEDRO RODRIGUEZ RODRIGUEZ`, `1100000-Empleado Default Bco. Ficohsa`. |
| `sucursal` | Formato `25 - AGN EL CENTRO SPS` (**con espacios alrededor del `-`**); 24 053 nulos. La parte 1 vale `0001` o `6000` solo en **86 filas**; lo normal es `642`, `5000`, `6009`, `720`… **Consecuencia:** la regla del canal del original (`0001` o `6000` → nombre; si no, `AGENCIA`) casi siempre da `AGENCIA`; con diciembre 2025 dio `AGENCIA` en el 100 % de las 954 pólizas (el maestro no trae valores vacíos). La parte 2 de `sucursal` lleva un espacio al inicio: **se desconoce si `GetStringSplit` recorta espacios** (la función `STAGE2_ETL.LibPrevia` no se ha visto), por eso el notebook no recorta. |
| **Rango de fechas** | `fechaprimerpago` va del 2010-07-09 al **2026-01-06** (20 691 nulos). Pólizas por mes: 2025-08: 2 055; 09: 1 975; 10: 1 917; 11: 1 865; 12: 954; **2026-01: 82**. La carga fue una sola (`ingest_date` 2026-08-01, `SCHEDULED`). **La `ANCLA` 20260930 que usa la query 2.1.1 no devuelve pólizas de seguros desde esta vista**; `FECHA_PARAM` pasó a `2025-12-31` (954 pólizas) y el notebook avisa si la ventana queda vacía. Hay que confirmar con el equipo de datos si falta historia en la vista. |
| Duplicados | Solo 2 filas con (cuenta, certificado) repetidos y ninguna con la misma fecha: sin problema. |
| Moneda | `DOLAR` 133 736, `LEMPIRA` 120 406 y **6 983 nulos** (esos quedan sin `MONEDA`, como el original). En diciembre 2025 no hubo ninguna sin reconocer. |
| `entidad2` | Mezcla códigos de 12 dígitos de T24 (`114000000000`) con códigos cortos (`0004`): estos últimos no cruzarán con `dept_acct_officer`. **No verificado** qué son. |

*`maestro_consolidado` — lo comprobado y lo no comprobado:*
- **Comprobado:** el parquet trae las columnas como `col-<guid>` (mapeo de columnas de Delta), así que **sus nombres no se pueden leer del archivo**. De las 20 columnas, **solo una** tiene valores que coinciden con el código de empleado de la vista (el número antes del `-`): la de códigos numéricos (p. ej. `27757`). Cruza con el 36 % de los códigos distintos de toda la vista y el 11 % de sus filas, y con **352 de 421 códigos (84 %)** de diciembre 2025. Las otras 19 columnas casi no cruzan (la mejor, 2 de 421). No hay valores vacíos en ninguna columna.
- **No comprobado (se infirió):** que esa columna se llame `CODIGOEMPLEADO`. Se dedujo por la posición (es la primera de las 26 columnas que entregó el usuario) y por el contenido; el parquet trae 20 de las 26 columnas, así que no es una copia exacta de la tabla. **`CODIGOINXXU` no se pudo comprobar** porque la muestra no la trae.
- Por esto `MAESTRO_PERFIL` queda en `["perfil", "codigoempleado"]` con el nombre **marcado como sin confirmar** en el código y en el notebook, y la celda 2 mide el cruce con el nombre real de cada columna. Para cerrar la duda: exportar el maestro **con nombres** (`spark.table(...).limit(2000).toPandas().to_csv(...)` en Fabric), no descargar el parquet crudo.

**Prueba con datos reales (`SC_VENTAS\test_nb_sc_ventas_datos_reales.py`).** Corre `nb_sc_ventas` con ambas muestras (las tablas de T24 van vacías, así que los cruces con cliente, oficial y banca salen 100 % nulos: es esperado y no un hallazgo). Resultado con `FECHA_PARAM = 2025-12-31`: **954 pólizas = las 954 que cuenta pandas para diciembre 2025**; 29 columnas; `STATUS`: 923 `VIGENTE` y 31 `CANCELADO`; `FECHA_APERTURA` convertida en todas; ninguna póliza repetida; `OFICIAL_PRODUCTO` y `CODIGO_EMPLEADO` bien separados. Se ejecutó con `spark.sql.session.timeZone = UTC` porque `fechaprimerpago` es un `timestamp` en UTC y la fecha resultante depende de la zona horaria de la sesión (Fabric usa UTC por defecto; no verificado en tu workspace).

**Cambios derivados (probados en local):** `FECHA_PARAM = "2025-12-31"` con el comentario del rango; aviso cuando la ventana queda vacía (imprime el rango real de la vista); `MAESTRO_PERFIL = ["perfil", "codigoempleado"]`. La prueba sintética sigue pasando (25 comprobaciones).

**Pendiente de este tema**
- Confirmar el nombre real de la columna del maestro (exportar con nombres) y comprobar `CODIGOINXXU`.
- Preguntar si la vista de seguros debería traer datos posteriores al 2026-01-06 (hoy no cubre septiembre 2026).
- Obtener el código de `STAGE2_ETL.LibPrevia.GetStringSplit` para saber si recorta espacios.
- Entender los códigos genéricos de empleado (`12345`, `99999999`, `1100000`) y el significado de las `entidad2` cortas (`0004`).

**Actualización (2026-12-01): salida real del maestro con nombres.** El usuario pegó la vista transpuesta de las primeras filas de `maestro_consolidado_muestra.csv` (exportado desde Fabric; el primer pegado llegó cortado y el segundo, completo). El archivo quedó en el `Files` del lakehouse **bronze** porque es el predeterminado del notebook (`/lakehouse/default/Files/` apunta al predeterminado).
- **Nombre confirmado:** la salida completa (1 638 filas, 26 columnas) muestra que la primera columna se llama **`CODIGOEMPLEADO`** y trae códigos numéricos (`11016`, `1297`, `13580`, `13663`…). Las 9 columnas finales de la muestra en parquet (`CORREOELECTRONICO INDIVIDUAL` … `NOMBRE AGENCIA`) coinciden en contenido y orden con la salida con nombre, y las 10 restantes también (`USUARIORED` con `HN11016`/`NAGUIRRE`, `USUARIOT24` con `HN.01297`, `NOMBRE COMPLETO`, `PUESTO`, `CODIGOAGENCIAT24` con 12 dígitos…). **Se cierra la duda del nombre:** `CODIGOEMPLEADO` es la columna que cruza con el código de empleado de la vista (36 % de los códigos distintos de toda la vista y 84 % de los de diciembre 2025, medido con la muestra en parquet). Observación: `USUARIOT24` lleva el código con ceros (`HN.01297`) mientras `CODIGOEMPLEADO` lo trae sin ellos (`1297`); la vista también trae códigos con ceros (`000041`, `0740`). El cruce se midió con texto exacto y, quitando ceros a la izquierda, dio prácticamente lo mismo (36,3 % frente a 36,4 %).
- **`CODIGOINXXU` no sirve como `PERFIL`:** los 6 valores visibles (`891`, `925`, `98`, `929`, `802`, `818`) **no aparecen entre los códigos de empleado de la vista** (0 filas). Comprobación limitada a esos 6 valores. Qué representa ese código no consta.
- **Las 6 columnas que el parquet no traía** (`GERENTE`, `CIUDAD`, `DEPARTAMENTO`, `ESPECIALIZADA`, `PROCESO`, `CODIGOINXXU`) existen en Fabric, y `FECHA` pasó de `2026-08-01` (parquet) a **`2026-09-01`**: la tabla se recargó después de la muestra, por eso el parquet era una versión anterior.
- `MAESTRO_PERFIL` queda en `["perfil", "codigoempleado"]`, ya confirmado por nombre.
- Los archivos de inventario que generó `nb_esquema_abk_inx.py` salieron casi vacíos (24 y 50 bytes: solo el encabezado): **no pudo listar los esquemas de silver desde un notebook con el bronze predeterminado**. En cambio, `spark.table("lh_canales_offload_silver_dev.ARCHIVOS_KNIME.maestro_consolidado")` **sí funciona** desde ese notebook, lo que confirma la lectura de silver con el nombre completo.

**Corrección (2026-12-01): qué consta y qué es inferencia sobre las ramas de `SC_VENTAS`.** El usuario preguntó cómo se sabía que faltaban los `INSERT` de `AHORROS`, `CDS` y `CHEQUES`. Separación:
- **Consta en los archivos:** (1) la query 2.1.1 filtra `ANCLA = '20260930'`, `PRODUCTO IN ('AHORROS','CDS','CHEQUES')` y `STATUS = 'VIGENTE'` (línea 46 el filtro de producto); (2) `SC_VENTAS.SQL` carga solo `PRODUCTO = 'SEGUROS'` (fijo, línea 15) y no filtra por producto ni por estado (guarda `VIGENTE` y `CANCELADO`); (3) una búsqueda de `SC_VENTAS` en todos los `.sql` y `.txt` del proyecto solo encuentra `SC_VENTAS.SQL` y `sc_ventas_script.txt` (idénticos) como cargas.
- **Es inferencia, no comprobada:** que existan otros `INSERT` para esos tres productos, que sean "uno por producto" y que `SC_VENTAS` contenga hoy filas de `AHORROS`, `CDS` o `CHEQUES`. Lo único que lo sugiere es que la 2.1.1 las pide y que el mapeo de Jean Pierre y Sariel lista fuentes de cuentas y préstamos con el proceso `SC_VENTAS`. Las frases anteriores de este documento que dicen que esos `INSERT` "faltan" o "no se han recibido" deben leerse con esta salvedad.
- **Cómo comprobarlo:** en Andromeda, `SELECT PRODUCTO, STATUS, COUNT(*) FROM MIS_BI.MIS_BI.SC_VENTAS WHERE ANCLA = '20260930' GROUP BY PRODUCTO, STATUS`; para saber qué objeto la carga, `SELECT OBJECT_NAME(object_id) FROM sys.sql_modules WHERE definition LIKE '%SC_VENTAS%'`. En Fabric sirve el mismo `GROUP BY PRODUCTO` sobre `HN_NAP_HO_MISBI_F.SC_VENTAS` si esa ingesta ya corrió.

### Preguntas para Kurt y fechas de validación (2026-12-01)

**Preguntas que el usuario va a hacer (sobre `SC_VENTAS`)**
1. ¿`SC_VENTAS` tiene hoy filas de `AHORROS`, `CDS` y `CHEQUES`, y qué proceso las carga? Comprobación en Andromeda: `SELECT PRODUCTO, STATUS, COUNT(*) FROM MIS_BI.MIS_BI.SC_VENTAS WHERE ANCLA = '20260930' GROUP BY PRODUCTO, STATUS` y `SELECT OBJECT_NAME(object_id) FROM sys.sql_modules WHERE definition LIKE '%SC_VENTAS%'`. Pedir también el `CREATE TABLE` de `SC_VENTAS` (nombres reales de las columnas) y la lista de `ANCLA` que existen.
2. ¿`STAGE2_ETL.LibPrevia.GetStringSplit` recorta espacios? Prueba: `SELECT '[' + STAGE2_ETL.LibPrevia.GetStringSplit('25 - AGN EL CENTRO SPS','-',1) + ']', '[' + STAGE2_ETL.LibPrevia.GetStringSplit('25 - AGN EL CENTRO SPS','-',2) + ']'` (`[25 ]` y `[ AGN EL CENTRO SPS]` = no recorta; `[25]` y `[AGN EL CENTRO SPS]` = recorta), o el código con `USE STAGE2_ETL; EXEC sp_helptext 'LibPrevia.GetStringSplit'` (si es CLR no mostrará nada).
3. `SC_BANCA_PASIVOS`: `SELECT DISTINCT CORRELATIVO FROM MIS_BI.MIS_BI.SC_BANCA_PASIVOS` (el `SC_VENTAS` une con `CORRELATIVO = 1` y la consulta que la arma deja `CORRELATIVO = 2`).
4. ¿Los textos `BANCA CORPORTIVA` y `BANCA EMPRESEARIAL` son los que esperan los reportes?

**Qué fechas se pueden validar contra Andromeda (según los datos disponibles hoy)**
| Frente | Rango con datos en Fabric | Fecha sugerida para pedir la muestra | Por qué / salvedades |
|---|---|---|---|
| `SC_VENTAS` rama `SEGUROS` (vista `vw_movs_banco_inxxu`, muestra en parquet) | `fechaprimerpago` hasta el **2026-01-06** (martes). Pólizas por día estables (≈30 a 45 en diciembre 2025) hasta ese día; `2026-01-06` trae solo 9 (puede ser un día incompleto: no se sabe). | **`ANCLA = 20251231`** (ventana 1 a 31 dic 2025): **954 pólizas** esperadas, 923 `VIGENTE` y 31 `CANCELADO`. Alternativa: `ANCLA = 20251130`: el 2025-11-30 trae un pico de 796 pólizas (un día cargado en bloque), útil como prueba de volumen. | Evitar **enero 2026** (ventana parcial, 82 pólizas) y **septiembre 2026** (la vista no tiene datos). Hay que preguntar a Kurt qué `ANCLA` existen en Andromeda: si `20251231` no existe, usar la más cercana que quede dentro del rango de la vista. |
| `TxnsCaja` 01 a 04 (`teller` y `funds_transfer`) | `teller` solo del **2026-09-24 al 2026-09-30** (299 963 filas, todas del tipo BACKFILL; resultado del usuario). `funds_transfer` (hasta la validación del 23-nov, que puede haber cambiado) tenía carga normal del 20-ago al 2-nov, sin octubre, y BACKFILL del 24 al 30-sep. | **2026-09-24 a 2026-09-30** (conteo por día, como `SQLQ-05_conteo`) y, para filas detalladas, un día completo a mitad de semana, p. ej. **lunes 2026-09-28**. | La muestra de Andromeda debe salir de `MOVIMIENTOS_AGN01` y `MOVIMIENTOS_AGN08` (y de `MOVIMIENTOS_AGN07` para el 02) para esos días; confirmar que Andromeda hoy los tiene (el script filtra del 2026-03-01 al 2026-12-31). `teller` empieza a las 00:03 del 24 y termina a las 23:59 del 30, pero **no se verificó** la cobertura de `teller_local_ref` ni de los demás cruces. |

**Diferencias esperables al comparar (no son necesariamente errores)**
- Fabric lee el `maestro_consolidado` de **septiembre 2026** (`FECHA` 2026-09-01), mientras que las filas de `SC_VENTAS` de diciembre 2025 en Andromeda se cargaron con el maestro de ese momento: `CANAL_ASESOR` puede diferir.
- `t24_hnd.account` y las tablas de cliente son el **estado actual**, no la historia (`ACCOUNT_MASTER_HIS`): `OTHER_OFFICER`, `CUSTOMER`, `PERFIL` y la banca de pólizas antiguas pueden haber cambiado. Comparar primero lo que sale solo de la vista (conteo, `STATUS`, `FECHA_APERTURA`, `COD_PRODUCTO`, `MONEDA`, `OFICIAL_PRODUCTO`, `CODIGO_EMPLEADO`) y después los cruces.
- La conversión de fechas de la vista depende de la zona horaria de la sesión (la pruebas locales usaron UTC).

**Mensaje para Kurt (borrador):** "Kurt, para validar los notebooks en Fabric necesito una muestra de Andromeda: (1) `MIS_BI.MIS_BI.SC_VENTAS` con `PRODUCTO = 'SEGUROS'` y `ANCLA = 20251231` (o la `ANCLA` más cercana a esa fecha que exista), con el conteo por `STATUS` y unas 100 filas; (2) `MOVIMIENTOS_AGN01` y `MOVIMIENTOS_AGN08` del 24 al 30 de septiembre de 2026: conteo por día y las filas completas del 28 de septiembre. También: el `CREATE TABLE` de `SC_VENTAS`, qué productos tiene la tabla y qué proceso la carga."

**Corrección (2026-12-01, tarde): las muestras en parquet son ~10 % de la tabla y la fecha para Kurt sale de los datos reales.** El usuario ejecutó en Fabric las consultas de `SC_VENTAS\fechas_disponibles_fabric.spark.sql` sobre la tabla completa (`lh_canales_offload_silver_dev.inx_hnd.vw_movs_banco_inxxu`):
- **Rango:** `fechaprimerpago` de 2010-07-09 a **2026-01-06**. La regla de la consulta dio `ancla_sugerida` = **2025-12-31** (`20251231`), con ventana desde 2025-12-01. (La captura corta la columna `polizas_en_la_ventana`.)
- **Filas por mes (tabla real):** 2026-01: 748 (hasta el día 6); 2025-12: **9 295**; 2025-11: 18 515; 2025-10: 18 973; 2025-09: 19 303; 2025-08: 20 534; 2025-07: 21 511; 2025-06: 53 137; 2025-05: 154 015; 2025-04: 5 766; 2025-03: 5 529; 2025-02: 4 949; 2025-01: 27 573; 2024-12: 4 245. Cada mes termina en su último día salvo enero 2026.
- **Consecuencia:** `Data\vw_movs_banco_inxxu.parquet` (261 125 filas) es una **muestra de aproximadamente el 10 %** (954 de 9 295 en diciembre 2025; 82 de 748 en enero; 1 865 de 18 515 en noviembre). Por eso **las cifras de esta sección que salen de la muestra no son las de la tabla**: el "954 pólizas" (923 `VIGENTE` y 31 `CANCELADO`) de diciembre 2025 es de la muestra; en la tabla completa la ventana tiene unas 9 295 filas. También son de la muestra: los porcentajes de cruce con el maestro (36 % / 84 %), las 2 pólizas repetidas, los códigos genéricos de empleado y los 6 983 pólizas sin moneda. **La fecha (`ANCLA 20251231`) sí se confirma con los datos reales.**
- **A pedir a Kurt:** `MIS_BI.MIS_BI.SC_VENTAS` con `PRODUCTO = 'SEGUROS'` y `ANCLA = 20251231` (o la más cercana que exista), con conteo por `STATUS` y ~100 filas. El número a comparar es el de Fabric (~9 295 filas; desglose por `STATUS` con la consulta de `descriestadocert`).
- Pendiente: repetir en la tabla completa las comprobaciones que se hicieron con la muestra (duplicados por póliza, cruce con `CODIGOEMPLEADO`, moneda nula) ejecutando `nb_sc_ventas` con `FECHA_PARAM = 2025-12-31`.

