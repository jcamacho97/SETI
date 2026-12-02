# Documento de despliegue: reportes Tengo y ATM (Fabric)

Para: equipo de Plataforma. Proyecto Offload (SETI), migración de queries de Andromeda a Fabric.
Estado de los datos: Tengo y ATM ya tienen notebook. Los puntos sin confirmar están en la sección 7.

## 1. Resumen

| Proceso | Notebooks | Tabla(s) que producen | Lakehouse destino |
|---|---|---|---|
| **ATM** (movimientos de cajeros) | `NB_SWITCH` y `NB_MOVIMIENTO_ATM` | `CAN_OFF_MOV_ATM.SWITCH_HND` y `CAN_OFF_MOV_ATM.MOV_ATM_HND` | `lh_canales_offload_silver_dev` |
| **Tengo** (corresponsal) | `NB_TENGO` | `CAN_OFF_COR_TENGO.cor_tengo_hnd` | Lakehouse predeterminado del notebook (por confirmar, sección 7) |

**Ubicación en Fabric:** workspace `ws_vadi_squad-consumo_dev`, carpeta `Offload / Notebooks`.

```
Notebooks
├── NB_MOVIMIENTO_ATM        (reporte ATM)
│   └── NB_SWITCH            (carpeta con el cuaderno NB_SWITCH, que construye SWITCH_HND)
└── NB_TENGO                 (proceso independiente)
```

**Relación entre procesos:** `SWITCH_HND` (lo construye `NB_SWITCH`) es la entrada de ATM (`NB_MOVIMIENTO_ATM`). Por eso **ATM depende de SWITCH** y siempre se ejecutan en ese orden. **Tengo no depende de ninguno de los dos** y se programa por separado.

Todas las lecturas de origen salen de `lh_canales_offload_bronze_dev`. Los notebooks escriben en el lakehouse predeterminado del notebook. Los de ATM se detienen si ese lakehouse no es `lh_canales_offload_silver_dev`.

Orden de ejecución: primero `NB_SWITCH` y después `NB_MOVIMIENTO_ATM`. Tengo es independiente.

## 2. Qué necesita cada proceso (origen)

Lakehouse de origen: `lh_canales_offload_bronze_dev`. Todos los notebooks leen por nombre completo `lakehouse.esquema.tabla`.

| Esquema | Tabla | Cómo llega al lakehouse | Lo usa |
|---|---|---|---|
| `swt_hnd` | `tm_c2_ptlfx` (POS) | **Shortcut** (el ícono del esquema lo marca así en el explorador) | ATM |
| `swt_hnd` | `tm_c2_tlfplus` (cajeros) | **Shortcut** | ATM |
| `sharepoint` | `cat_processing_code` | Ingesta de lista de SharePoint, conexión `cnx_sharepoint_offload_dev` | ATM |
| `sharepoint` | `cat_code_response` | Ingesta de lista de SharePoint | ATM |
| `sharepoint` | `cat_red_emisor` | Ingesta de lista de SharePoint | ATM |
| `tengo` | `ft_billpay` | Ingesta por pipeline desde SQL Server, conexión `cnx_tengo_dwh_banco` (BD `ASTRADTS`, `dbo.ft_billpay`) | Tengo |
| `tengo` | `ft_retiros_ficohsa` | Ingesta por pipeline, misma conexión (`dbo.FT_RETIROS_FICOHSA`) | Tengo |
| `tasa_cambio` | `tasa_cambio_compra` | **Carga manual** con `TABLA_TENGO\Tasa_Cambio_crear_e_insertar.sql`, desde `Tasa_Cambio.xlsx` (hoja FX). No tiene pipeline | Tengo |

Cosas que Plataforma debe saber de las fuentes:
- `tasa_cambio_compra` hay que **recargarla cada mes** con la tasa del cierre. Hoy tiene 46 filas, de 2023-01-31 a 2026-10-31. Sin la tasa del mes, `MONTO_USD` queda NULL. No hay automatización.
- Las tablas `tengo.*` traen dos columnas de control de la ingesta (`ingest_date`, `ingest_type`). Los notebooks no las usan.
- Los catálogos de SharePoint se ingestaron el 2026-10-27. Si alguien edita las listas, hay que volver a ingestarlas.

## 3. Columnas que usa cada proceso

### 3.1 ATM

**`swt_hnd.tm_c2_ptlfx`** (POS), 14 columnas:
`crdfiid`, `termfiid`, `termid`, `typ`, `autposdate`, `t_cde`, `tran_t`, `t_from`, `tran_c`, `respbyte1`, `respbyte2`, `ttran_amt`, `crdaccptid`, `termnamelo`.

**`swt_hnd.tm_c2_tlfplus`** (cajeros), 15 columnas:
`crd_fiid`, `term_fiid`, `term_id`, `typ`, `postyy`, `postmm`, `postdd`, `t_cde`, `t_from`, `t_to`, `resp_byte1`, `resp_byte2`, `ttran_amt`, `crd_accpt`, `term_owner`.

**Catálogos de `sharepoint`** (solo se usa la columna clave, para el join):

| Tabla | Columna |
|---|---|
| `cat_processing_code` | `PROCESSING_CODE` |
| `cat_code_response` | `RESPONSE_CODE` |
| `cat_red_emisor` | `ACQUIRING_INSTITUTION_CODE` |

**Tablas que se crean (esquema `CAN_OFF_MOV_ATM`, lakehouse silver):**

`SWITCH_HND` (10 columnas): `issinst`, `acqinst`, `acc_termid`, `status`, `capdate` (texto `yymmdd`), `prcode`, `respcode` (todas STRING), `txnamt` DECIMAL(24,6), `acceptorname`, `acc_ident` (STRING).

`MOV_ATM_HND` (8 columnas): `FECHA` DATE, `EMISOR` STRING, `ACCEPTORNAME` STRING, `CAJERO` STRING, `RED` STRING, `TRANSACCIONES` STRING, `CANTIDAD` BIGINT, `MONTO` DECIMAL(28,0).

Los DDL completos están en `TABLA_SWITCH\queries\05_create_tablas_atm.spark.sql`.

Escritura: las dos tablas se **reconstruyen completas** en cada corrida (`overwrite` con `overwriteSchema`).

### 3.2 Tengo

**`tengo.ft_billpay`** y **`tengo.ft_retiros_ficohsa`**, columnas comunes a ambas (36):
`trans_id`, `tr_id`, `tr_type`, `tr_state`, `tr_last_modified`, `fecha`, `semana_filtro`, `Anio`, `anio_semana`, `AnioMes`, `Datecode`, `Nombre_Mes`, `Semana`, `agent_reference`, `Agente`, `Biller_ref`, `Biller_name`, `reference1`, `reference2`, `telefono`, `Biller`, `nombre`, `tp_type`, `tp_amount`, `taza_cambio`, `taza_cambio_diaria`, `Rango_transaccion_usuario`, `Costo_transaccion_usuario`, `rango_comision_agente`, `factor_comision_agente`, `comision_agente`, `factor_comision_biller`, `comision_biller`, `ag_name`, `Costo_adicional`, `Dia`.

Solo en `ft_billpay` (3): `rango_comision_biller`, `numusu`, `service_tr_id`.
Solo en `ft_retiros_ficohsa` (2): `id_beneficiario`, `ref_ficohsa`.

El notebook valida estas columnas al arrancar y falla con un mensaje que lista las columnas reales si falta alguna. La búsqueda no distingue mayúsculas de minúsculas.

**`tasa_cambio.tasa_cambio_compra`** (3 columnas): `fecha` DATE (último día del mes), `nombre_dia` STRING, `compra` DECIMAL(10,4) (lempiras por dólar).

**Tabla que se crea:** `CAN_OFF_COR_TENGO.cor_tengo_hnd`, 45 columnas: las 41 de las fuentes, `IDENTIFICADOR_APP`, `SERVICIOS_FICOHSA`, `tasa_cambio_mes` y `MONTO_USD`. Se reconstruye completa en cada corrida.

## 4. Parámetros de cada notebook

| Notebook | Parámetro | Valor actual |
|---|---|---|
| `NB_SWITCH` | `ORIGEN_LAKEHOUSE` / `ORIGEN_ESQUEMA` | `lh_canales_offload_bronze_dev` / `swt_hnd` |
| | `DESTINO_ESQUEMA` / `DESTINO_TABLA` | `CAN_OFF_MOV_ATM` / `SWITCH_HND` |
| | `CAPDATE_DESDE`, `CAPDATE_HASTA` | `None` (solo afecta la revisión de la celda 4) |
| `NB_MOVIMIENTO_ATM` | `SWITCH` | `CAN_OFF_MOV_ATM.SWITCH_HND` |
| | `CAT_LAKEHOUSE` / `CAT_ESQUEMA` | `lh_canales_offload_bronze_dev` / `sharepoint` |
| | `DESTINO_ESQUEMA` / `DESTINO_TABLA` | `CAN_OFF_MOV_ATM` / `MOV_ATM_HND` |
| | `ADQUIRENTE` | `"8000"` |
| | `CAPDATE_DESDE`, `CAPDATE_HASTA` | `None` (todo el rango) |
| | `MONTO_COMO_NUMERIC` | `True` (redondea cada monto a entero, como el T-SQL original) |
| `NB_TENGO` | `ORIGEN_LAKEHOUSE` / `ORIGEN_ESQUEMA` | `lh_canales_offload_bronze_dev` / `tengo` |
| | `ANIOMES` | `None` (todos los meses) |
| | `DESTINO_ESQUEMA` / `DESTINO_TABLA` | `CAN_OFF_COR_TENGO` / `cor_tengo_hnd` |

## 5. Requisitos del entorno

- Los lakehouses con **esquemas habilitados** (los nombres tienen tres partes).
- Notebook de ATM: adjuntar el lakehouse **silver** como predeterminado y el bronze agregado. Si el predeterminado es otro, el notebook se detiene sin escribir.
- Permiso de lectura sobre el bronze, incluidos los shortcuts de `swt_hnd` y su origen.
- Permiso de escritura en el silver, para crear el esquema `CAN_OFF_MOV_ATM` y sus tablas.
- Permiso para crear el esquema `CAN_OFF_COR_TENGO` y la tabla `cor_tengo_hnd`, en el lakehouse que se defina como predeterminado de `NB_TENGO`.
- Spark SQL con `try_cast` y `try_divide` (Spark 3.4 o superior).

## 6. Pasos de despliegue

1. Confirmar que existen en el bronze los esquemas `swt_hnd`, `sharepoint`, `tengo` y `tasa_cambio`, con las tablas de la sección 2.
2. Crear las tablas de ATM con `TABLA_SWITCH\queries\05_create_tablas_atm.spark.sql`. Es opcional: los notebooks las crean si no existen.
3. Si no existe `tasa_cambio_compra`, ejecutar `TABLA_TENGO\Tasa_Cambio_crear_e_insertar.sql`. Debe dar 46 filas, de 2023-01-31 a 2026-10-31.
4. Ejecutar `NB_SWITCH`. La celda 4 debe imprimir `OK` (filas de las fuentes = filas de `SWITCH_HND`).
5. Ejecutar `NB_MOVIMIENTO_ATM`. La celda 5 debe imprimir `OK` y la cantidad de filas sin `FECHA`.
6. Ejecutar `NB_TENGO`. La celda 5 debe mostrar `OK` y `filas sin tasa del mes: 0`.
7. Validar el contenido con `TABLA_SWITCH\queries\06_validar_acc_termid.spark.sql` y `07_validar_fechas_mov_atm.spark.sql`.
8. Programar la ejecución en el orden de la sección 1, si Plataforma lo requiere.

## 7. Puntos sin confirmar (para decidir con Plataforma)

1. **Lakehouse destino de Tengo.** `NB_TENGO` escribe en el predeterminado y no tiene la protección que sí tienen los de ATM. Hay que definir cuál es y, si se quiere, añadir la misma verificación.
2. **Origen de `swt_hnd`.** El explorador la muestra con ícono de shortcut. Falta el nombre del origen real y quién lo mantiene, para saber si sigue recibiendo datos nuevos.
3. **Frecuencia.** Los tres notebooks reconstruyen todo en cada corrida. No hay carga incremental.
4. **Tasa de cambio.** Tengo usa una tasa mensual única. La query original usa `taza_cambio`, que viene en cada fila. Hay que confirmar con el negocio cuál vale y quién recarga la tabla cada mes.
5. **Nombres de lakehouse.** En algunos documentos aparece `lh_canales_productividadAgencia_silver`. Los notebooks usan `lh_canales_offload_silver_dev`. En producción habrá que cambiar el sufijo `_dev`.
6. **Columnas de los catálogos de SharePoint.** Se asumió que se llaman `PROCESSING_CODE`, `RESPONSE_CODE` y `ACQUIRING_INSTITUTION_CODE`. El notebook falla con un mensaje claro si no coinciden.
7. **Primera query del script ATM.** `3- QUERY ATM.sql` tiene dos consultas. La que lee `HNBNK_T24.ITXN_SWITCH` no está migrada. Solo se cubre la segunda, la de `YSERA.SWITCH.SWITCH`.

## 8. Archivos de referencia

| Archivo | Contenido |
|---|---|
| `TABLA_SWITCH\codigo\nb_switch_minima_ATM.py` | Copia local de `NB_SWITCH` (construye `SWITCH_HND`) |
| `TABLA_SWITCH\codigo\nb_reporte_atm.py` | Copia local de `NB_MOVIMIENTO_ATM` (construye `MOV_ATM_HND`) |
| `TABLA_SWITCH\queries\05_create_tablas_atm.spark.sql` | DDL de las dos tablas de ATM |
| `TABLA_SWITCH\queries\06_*.sql`, `07_*.sql` | Validaciones de ATM |
| `TABLA_TENGO\NB_TENGO.ipynb` | Copia local de `NB_TENGO` |
| `TABLA_TENGO\Tasa_Cambio_crear_e_insertar.sql` | Crea y carga la tabla de tasas |
| `BLUEPRINT.md` | Historial y decisiones del proyecto (secciones 15, 16 y 18) |
