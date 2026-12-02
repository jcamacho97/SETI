# Reconstrucción candidata de YSERA.SWITCH.SWITCH

Sesión: **2026-10-27**. El usuario confirmó que no existe el script de construcción y que las dos fuentes ya están en el Lakehouse, esquema `swt_hnd`. Este análisis parte de los CSV y de `3- QUERY ATM.sql`; no se consultó una base de datos remota.

La estructura sugiere proyectar cada fuente a las mismas 67 columnas y combinarlas con `UNION ALL`. **Es una hipótesis de reconstrucción, no la recuperación del SQL original.** Los CSV no permiten descubrir filtros históricos, conversiones, deduplicación, otras fuentes o reglas que no aparecen en sus filas.

## Archivos y evidencia

| Archivo | Filas | Columnas | Fechas de transacción |
|---|---:|---:|---|
| `YSERA_SWITCH_SWITCH.csv` | 20 | 67 | 2022-07-30; todas `terminal = POS` |
| `swt_hnd.tm_c2_ptlfx.csv` | 3 | 138 | 2026-04-22 |
| `swt_hnd.tm_c2_tlfplus.csv` | 1.000 | 126 | 2026-01-31 a 2026-02-02 |

Los tres CSV están alineados con sus cabeceras. El histórico usa `;`; las fuentes usan `,`. No hay fechas de transacción comunes para una conciliación fila a fila. La referencia tampoco contiene movimientos ATM para validar esa rama.

En las 20 filas históricas se cumple `prcode = t_cde || tran_t || t_from || tran_c`. Ejemplo de composición, sin datos de clientes: `10 + 2 + 11 + 0 = 102110`. La fórmula candidata de terminales es distinta: `t_cde || t_from || t_to`; esta última necesita confirmación con resultados ATM.

El histórico tiene `cdbamt = tbill_amt` en 20/20 filas, pero `curn_cdb` difiere de `tbill_crncy` en una. Por eso no se completa automáticamente la pareja de conversión. Los relojes `dat_tim`, `aut_enttim` y `entry_tim` son cadenas largas, no fechas `YYMMDD`; su decodificación no está documentada en los insumos.

## Cómo ejecutar

1. Adjuntar el Lakehouse que contiene `swt_hnd` a un notebook de Fabric.
2. Copiar `queries/01_reconstruir_switch_candidata.spark.sql` en una celda `%%sql` y ejecutarla. Crea únicamente la vista temporal `ysera_switch_switch_candidata`.
3. Ejecutar `queries/02_validar_switch_candidata.spark.sql` en la misma sesión para revisar conteos, códigos, monedas y campos pendientes.
4. Conciliar las reglas pendientes antes de materializar el resultado. El esquema destino definitivo aún no está definido.

La query usa **Spark SQL**, no T-SQL del endpoint SQL. Requiere las columnas de los CSV en las tablas del Lakehouse. Conservar PAN, cuentas, referencias y códigos como texto al importar: los ceros ya perdidos por una importación numérica no se recuperan con un `CAST` posterior.

Se conserva la estructura y el orden de las 67 columnas, pero los tipos son propuestos: texto para identificadores/códigos y `DECIMAL(24,6)` para importes normalizados. Los CSV no proporcionan el DDL original. Se recortan espacios en la mayoría de los textos y no se reproduce el relleno de columnas `CHAR`; `acc_ident` POS conserva la hipótesis de truncamiento a 22 caracteres observada en el histórico. No se debe asumir equivalencia binaria del contenido exportado.

`UNION ALL` conserva los registros de ambas ramas; no prueba que no haya duplicados entre ellas. No se hace `JOIN` entre transacciones, ni se usa `DISTINCT`, ni se filtra por país, estado, respuesta o adquirente. Esas reglas no se pueden deducir de la pequeña muestra histórica. [Referencia oficial de Spark sobre UNION ALL](https://spark.apache.org/docs/3.5.1/sql-ref-syntax-qry-select-setops.html).

## Mapeo de las 67 columnas

En la tabla, **directo** significa correspondencia por nombre y significado aparente; **no** significa que se haya conciliado la misma transacción. `NULL de rama` sigue la separación de campos sugerida por la referencia POS, pendiente de validar con más datos. `NULL sin regla` indica información que falta reconstruir.

| Destino | PTLFX (POS) | TLFPLUS (terminales) | Regla / certeza |
|---|---|---|---|
| rec_typ | rec_typ | rec_typ | Directo |
| issinst | crdfiid | crd_fiid | Inferido: institución emisora |
| pan | crdpan | crd_pan | Directo; texto |
| acqinst | termfiid | term_fiid | Inferido: institución adquirente; no usar el identificador ISO |
| acc_termid | termid | term_id | Inferido; en las 3 POS también coincide con rtl_termid |
| status | typ | typ | Completar a 4 dígitos |
| rte_stat | rte_stat | rte_stat | Directo |
| datein, timein | NULL | NULL | Sin regla; decodificar reloj de entrada |
| capdate | autposdate | postyy + postmm + postdd | Hipótesis: fecha de proceso; contrastar fechas adquirente/emisor |
| transdate | trandatyy + trandatmm + trandatdd | tranyy + tranmm + trandd | Inferido; YYMMDD |
| refnun | seqnum | seq_num | Inferido; no es llave única |
| iso_acqinst | autacqinst | acq_id_num | Directo; 11 posiciones |
| iso_reqinst | autrcvinst | rcv_id_num | Inferido; 11 posiciones |
| prcode | t_cde + tran_t + t_from + tran_c | t_cde + t_from + t_to | POS consistente en las 20 referencias; ATM pendiente |
| t_cde | t_cde | t_cde | Directo; 2 dígitos |
| tran_t | tran_t | NULL | NULL de rama ATM |
| t_from | t_from | t_from | Directo; 2 dígitos |
| tran_c | tran_c | NULL | NULL de rama ATM |
| t_to | NULL | t_to | NULL de rama POS; 2 dígitos en ATM |
| acctid1 | from_acct | from_acct | Inferido; texto |
| respcode | respbyte1 + respbyte2 | resp_byte1 + resp_byte2 | Inferido; 0 + 01 → 001 |
| amt_2 | amt2 | amt_2 | Crudo como texto; no dividir automáticamente |
| auth_id | autaprvcde | auth_resp | Inferido |
| acc_ident | primeros 22 de termnamelo | term_owner | Inferido; en Q3 se usa como RED |
| terminal_city | autttycity | term_city | Directo |
| terminal_country | autttypais | term_cntry | Directo |
| terminal_location | termnamelo | term_name | Inferido |
| rtl_ln | rtl_ln | NULL | NULL de rama ATM |
| termln | termln | term_ln | Directo |
| aut_origin | aut_origin | NULL | NULL de rama ATM |
| aut_respon | aut_respon | NULL | NULL de rama ATM |
| merchant | retlsiccde | NULL | Inferido: código de comercio |
| aut_orig | aut_orig | NULL | NULL de rama ATM |
| aut_dest | aut_dest | NULL | NULL de rama ATM |
| aut_crdtyp | aut_crdtyp | NULL | NULL de rama ATM |
| respbyte1 | respbyte1 | NULL | Campo POS separado de resp_byte1 |
| expdate | aut_expdat | NULL | Inferido |
| reavreason | autrvrlcde | NULL | Inferido; confirmar significado del nombre histórico |
| autchrgbck | autchrgbck | NULL | NULL de rama ATM |
| pos_entry_mode | autentrmde | NULL | Inferido; conserva texto, no elimina ceros iniciales |
| crd_ln | NULL | crd_ln | POS tiene crdln, pero el histórico deja este destino en NULL |
| originator | aut_origin | originator | Inferido; histórico duplica aut_origin en originator |
| responder | NULL | responder | NULL de rama POS |
| acctid2 | NULL | to_acct | NULL de rama POS |
| amt_3 | NULL | amt_3 | Crudo; NULL de rama POS |
| resp_byte1 | NULL | resp_byte1 | Campo ATM distinto de respbyte1 |
| auth_conv | NULL | auth_conv | Crudo; NULL de rama POS |
| setl_crncy | NULL | setl_crncy | Crudo; distinto de tsetl_crncy |
| revreason | NULL | rvsl_rsn | Inferido; NULL de rama POS |
| pin_ofst | NULL | pin_ofst | NULL de rama POS |
| curn_cdb, cdbamt | NULL | NULL | Sin regla de moneda y conversión |
| terminal | literal POS | literal ATM | POS consistente con referencia; ATM provisional |
| fecha_carga | ingest_date en yyyyMMdd | ingest_date en yyyyMMdd | Hipótesis; no es fecha de transacción ni se usa la fecha actual |
| tbill_amt | tbill_amt / 100 | tbill_amt / 100 | Hipótesis de 2 decimales |
| tbill_crncy | tbill_crncy | tbill_crncy | Directo; vacío → NULL |
| tsetl_amt | tsetl_amt / 100 | tsetl_amt / 100 | Hipótesis de 2 decimales |
| tsetl_crncy | tsetl_crncy | tsetl_crncy | Directo; vacío → NULL |
| txnamt | ttran_amt / 100 | ttran_amt / 100 | Hipótesis de 2 decimales; no usar amt_2 |
| cur_tran | tcrncy_cde | tcrncy_cde | Directo |
| acceptorname | crdaccptid | crd_accpt | Inferido; el histórico contiene identificadores, no nombres de comercio |
| PAYEE | payee | payee | Directo |
| TRACE | trace | trace | Directo; texto |
| PRTL_AUTH_IND | prtl_auth_ind | NULL | NULL de rama ATM |
| tlfcomi | NULL | tlfcomi | Crudo; escala pendiente |
| dateread | NULL | dateread | Campo ausente en fuente POS; NULL en muestras |

## Reglas pendientes que afectan el resultado

- **Fechas:** la referencia tiene `capdate = 220729`, `transdate = 220730` y `datein` repartido entre los días 29 y 30. No deben hacerse iguales por conveniencia. En las fuentes actuales `ingest_date` está meses después de la transacción: es una carga/reproceso, por lo que `fecha_carga` propuesta no reproduce necesariamente la carga histórica de Andromeda.
- **Importes:** `/100` es una hipótesis que produce 13, 13 y 12 en las tres POS actuales. No existe una transacción común para demostrarla. Confirmar unidad y exponente por moneda; no sumar monedas diferentes. La query deja `amt_2`, `amt_3`, `auth_conv` y `tlfcomi` crudos.
- **Conversión:** `curn_cdb/cdbamt` podrían requerir moneda/tasa/reglas de fallback. Permanecen NULL aunque `cdbamt` coincida con facturación en el histórico pequeño.
- **Clasificación:** TLFPLUS incluye `term_typ` 00, 22 y 30; no se conoce la regla histórica de `terminal`. La etiqueta ATM identifica provisionalmente la rama, no una clasificación de negocio demostrada.
- **Filtros y deduplicación:** no se conocen. Conservar las filas permite medir; no equivale a afirmar que el histórico también las conservaba todas.
- **Formato:** los códigos de entrada como `autentrmde = 022` conservan ceros; el histórico muestra valores como `22`. Confirmar DDL y reglas antes de exigir igualdad de texto. Lo mismo aplica a rellenos y longitudes de `acc_termid`, `pan`, `auth_id` y `acceptorname`.

## Relación con el reporte existente

`3- QUERY ATM.sql` **consume**, no construye, `YSERA.SWITCH.SWITCH` en su segunda consulta. Esta usa `capdate`, `status`, `respcode`, `acqinst`, `issinst`, `prcode`, `txnamt`, `acceptorname`, `acc_termid` y `acc_ident`. Su primera consulta lee otra tabla: `YSERA.HNBNK_T24.ITXN_SWITCH`.

La segunda filtra febrero de 2026, `status = 0210`, respuestas `001/000` y `acqinst = 8000`. Esos filtros se aplican al **reporte**, no se copiaron a la reconstrucción. La extracción de cajero con `SUBSTRING(acc_termid,6,3)` y la identificación de red deben validarse con el formato real de terminales antes de sustituir el origen del reporte.

## Validación reproducible

Ejecutar desde la raíz del proyecto:

```powershell
python TABLA_SWITCH\codigo\validar_switch.py --spark
```

El validador carga los CSV como texto, sustituye únicamente los nombres de las dos fuentes por vistas temporales locales y ejecuta el SQL candidato con modo ANSI. Verifica las 67 columnas y su orden, preservación de filas, evaluación de todas las expresiones, formato de códigos, valores esperados de las tres POS y sumas de `txnamt` bajo la hipótesis `/100`. No publica tablas ni imprime PAN, cuentas o pistas. Guarda `VALIDACION_SWITCH.json`.

Sin `--spark` solo perfila los CSV y registra que el SQL no se ejecutó. **Una ejecución correcta prueba que la candidata funciona con las muestras; no prueba equivalencia con el histórico ni ejecución en Fabric.**

Resultado de esta sesión: PySpark 3.5.1 con modo ANSI, **1.003 filas** (3 POS y 1.000 terminales), **67 columnas** en el orden esperado y **6 consultas de diagnóstico ejecutadas**. Los importes se comprobaron por rama y moneda bajo la hipótesis `/100`; los cuatro campos sin regla permanecieron NULL. El resultado está guardado en `VALIDACION_SWITCH.json`.

Para cerrar la equivalencia hacen falta extractos del resultado y de ambas fuentes del **mismo período**, incluyendo ATM, casos aprobados/rechazados/reversos y varias monedas. Comparar conteos e importes por día/moneda/estado/respuesta y luego filas, conservando multiplicidades. Definir también DDL, llave, regla de carga y destino persistente.

`seq_num` tiene un duplicado en 1.000 filas; `dat_tim` es único en cada muestra, pero no demuestra una llave global. Si se necesita un identificador técnico para rastrear candidatos, estudiar `(fuente, dat_tim)` sobre el histórico completo; no se incorpora como llave de negocio a estas 67 columnas.

## Seguimiento: buscar referencias sin filtrar por fecha

El usuario aclaró que una fecha de carga de otro año no descarta por sí sola una misma transacción: puede ser una recarga. Se agregó `queries/03_buscar_ids_sin_filtrar_fecha.spark.sql`, que busca cuatro referencias reales del CSV histórico en `seqnum` de PTLFX y `seq_num` de TLFPLUS, sin filtros de fecha y sin depender de la vista candidata. Devuelve la fuente, identificador de origen, fechas de transacción/carga, terminal, importe crudo y moneda. Conserva coincidencias múltiples y muestra `SIN COINCIDENCIA` cuando no encuentra una referencia.

Se comprobó directamente el conjunto completo de referencias de los CSV: **ninguno de los 20 `refnun` históricos aparece en `seqnum/seq_num` de las dos muestras disponibles**, independientemente de sus fechas. Esto no prueba ausencia en las tablas completas del Lakehouse. La query permite comprobarlo allí. Si aparece una referencia, comparar los demás atributos de la transacción; la igualdad del ID por sí sola no prueba identidad ni valida toda la reconstrucción.
