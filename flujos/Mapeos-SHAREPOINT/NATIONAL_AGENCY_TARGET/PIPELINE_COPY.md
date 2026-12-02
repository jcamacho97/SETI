# Copy activity — SharePoint `NATIONAL_AGENCY_TARGET` → Lakehouse

Destino: `lh_canales_productividadAgencia_silver.ARCHIVOS_KNIME.national_agency_target`
Volumen: 191 items, 32 columnas.

## ¿El Copy detecta los campos solo?

Detecta **los del origen**, no el mapeo completo. En concreto:

| Qué | ¿Automático? |
|---|---|
| Leer las columnas de la lista de SharePoint | Sí — botón **Import schemas** en la pestaña Mapping |
| Listar las columnas de la tabla destino | Sí — sale del DDL que ya corriste |
| **Emparejar origen ↔ destino** | **No.** Los nombres no coinciden, hay que pararlos uno por uno |
| Descartar los campos de sistema de SharePoint | No. Hay que borrarlos de la lista a mano |

El automapping por nombre no sirve acá: SharePoint no entrega `Nombre de agencia`, entrega el
**nombre interno** del campo (`Nombre_x0020_de_x0020_agencia`, o `field_5` si la lista se creó
importando un Excel). Por eso el mapeo va explícito.

Para ver el nombre interno real de una columna: **Configuración de la lista → clic en la columna →
mirar el parámetro `Field=` de la URL**. O simplemente dale **Import schemas** y lee lo que traiga.

## Pasos

### 1. Crear la tabla

Dos formas, la que te quede mejor:

- **Notebook PySpark**: pegar `crear_tabla_national_agency_target.py` en una celda y correr.
- **New Spark SQL query** del lakehouse, o una celda `%%sql` de notebook: pegar
  `DDL_NATIONAL_AGENCY_TARGET.sql`.

En cualquiera de las dos, el lakehouse `lh_canales_productividadAgencia_silver` tiene que estar
adjunto/seleccionado: por eso el DDL usa `ARCHIVOS_KNIME.tabla` y no el nombre de tres partes.

Ojo con dos cosas que hacen fallar el paste:

- `%%sql` es un magic **de notebook**. En "New Spark SQL query" no existe y tira
  `[PARSE_SYNTAX_ERROR] Syntax error at or near '%'`.
- Spark ejecuta **una sentencia a la vez**. Pegar varias juntas tira
  `[PARSE_SYNTAX_ERROR] extra input 'CREATE'`.

El SQL analytics endpoint del lakehouse es de solo lectura: ahí el CREATE TABLE no funciona,
tiene que ser Spark.

### 2. Crear la conexión a SharePoint

El conector **SharePoint Online List** solo admite autenticación por **Service Principal**, no
por usuario. Antes de crear la conexión hay que tener:

- App registrada en Entra ID (Application ID + Secret + Tenant ID)
- Permiso concedido sobre el sitio de SharePoint (`Sites.Read.All`, o app-only vía
  `/_layouts/15/appinv.aspx` sobre el sitio específico)

Site URL: `https://<tenant>.sharepoint.com/sites/<sitio>` — **sin** `/Lists/...` al final.

### 3. Source

- Connection: la del paso 2
- List name: `NATIONAL_AGENCY_TARGET`
- Query (opcional): filtro OData si algún día querés incremental,
  ej. `Modified ge datetime'2026-01-01T00:00:00Z'`

### 4. Destination

- Connection: el lakehouse `lh_canales_productividadAgencia_silver`
- Root folder: **Tables**
- Schema: `ARCHIVOS_KNIME` · Table: `national_agency_target`
- **Table action: Overwrite** — con 191 filas el refresh completo es lo más simple y evita el
  problema de que SharePoint no reporta borrados

### 5. Mapping

Dale **Import schemas**, borrá los campos de sistema que trae SharePoint (`Attachments`, `GUID`,
`ContentTypeId`, `ComplianceAssetId`, `OData__UIVersionString`, `FileSystemObjectType`,
`ServerRedirectedEmbedUri`, …) y emparejá las 32 que importan:

| Columna en SharePoint | Columna destino | Tipo destino |
|---|---|---|
| ID | `ID` | INT |
| Nombre de agencia | `NOMBRE_DE_AGENCIA` | STRING |
| Código T24 | `CODIGO_T24` | STRING |
| Código ABANKS | `CODIGO_ABANKS` | STRING |
| Zona | `ZONA` | STRING |
| Meta crecimiento depósitos ahorros, cheques y cds \| B. Personas | `META_CREC_DEPOSITOS_B_PERSONAS` | DECIMAL(18,2) |
| Meta crecimiento depósitos ahorros, cheques y cds \| B. Empresarial | `META_CREC_DEPOSITOS_B_EMPRESARIAL` | DECIMAL(18,2) |
| Apertura cliente nuevo personas | `APERTURA_CLIENTE_NUEVO_PERSONAS` | DECIMAL(18,2) |
| Apertura cliente existente personas | `APERTURA_CLIENTE_EXISTENTE_PERSONAS` | DECIMAL(18,2) |
| Apertura cliente nuevo y existente otras bancas | `APERTURA_CLIENTE_NUEVO_EXISTENTE_OTRAS_BANCAS` | DECIMAL(18,2) |
| Apertura cliente nuevo y existente todas las bancas | `APERTURA_CLIENTE_NUEVO_EXISTENTE_TODAS_BANCAS` | DECIMAL(18,2) |
| Cantidad meta apertura asistida ahorros y cks todos los segmentos cliente nuevo y existente | `CANTIDAD_META_APERTURA_ASISTIDA` | DECIMAL(10,2) |
| Fondo de pensiones | `FONDO_DE_PENSIONES` | DECIMAL(18,2) |
| Cash persona | `CASH_PERSONA` | DECIMAL(18,2) |
| Cash empresarial | `CASH_EMPRESARIAL` | DECIMAL(18,2) |
| Cash | `CASH` | DECIMAL(18,2) |
| Monto prima de seguros | `MONTO_PRIMA_DE_SEGUROS` | DECIMAL(18,2) |
| DAU | `DAU` | DECIMAL(10,2) |
| Saldos neto de apertura cuentas referidas (Cliente nuevo y existente) | `SALDOS_NETO_APERTURA_CUENTAS_REFERIDAS` | DECIMAL(18,2) |
| Conteo cuentas referidas | `CONTEO_CUENTAS_REFERIDAS` | DECIMAL(10,2) |
| Clientes nuevos segmento B+ | `CLIENTES_NUEVOS_SEGMENTO_B_MAS` | DECIMAL(10,2) |
| Tarjeta de crédito | `TARJETA_DE_CREDITO` | DECIMAL(10,2) |
| Crecimiento de ahorro/cks  Y cds cartera individual | `CRECIMIENTO_AHORRO_CKS_CDS_CARTERA_INDIVIDUAL` | DECIMAL(18,2) |
| Meta venta cruzada | `META_VENTA_CRUZADA` | DECIMAL(10,2) |
| Meta POS | `META_POS` | DECIMAL(10,2) |
| Meta remesa monto | `META_REMESA_MONTO` | DECIMAL(18,2) |
| Meta remesas transacciones | `META_REMESAS_TRANSACCIONES` | DECIMAL(10,2) |
| Tipo de agencia | `TIPO_DE_AGENCIA` | STRING |
| Modificado | `MODIFICADO` | TIMESTAMP |
| Creado | `CREADO` | TIMESTAMP |
| Creado por | `CREADO_POR` | STRING |
| Modificado por | `MODIFICADO_POR` | STRING |

### 6. Validar

```sql
SELECT COUNT(*) FROM ARCHIVOS_KNIME.national_agency_target;
-- esperado: 191

SELECT COUNT(*) FROM ARCHIVOS_KNIME.national_agency_target WHERE CASH IS NULL;
-- esperado: 0. Si da > 0, el mapeo de esa columna quedó suelto
```

## Cosas que se van a atravesar

1. **`Creado por` / `Modificado por` son campos lookup.** Sin `$expand=Author,Editor` el conector
   trae el Id numérico del usuario, no `Julian Dario Bravo Tuay`. Si no lo vas a expandir, cambiá
   esas dos columnas a `INT` en el DDL.
2. **`Creado` y `Modificado` llegan en UTC** desde la API REST. El export CSV los mostraba en hora
   local (`19/08/2026 8:38`), así que no los compares directo contra lo que ya validamos.
3. **Moneda y Número llegan como Double.** El Copy los convierte a DECIMAL sin configuración extra.
   Si el pipeline reclama, habilitá *Type conversion* en el sink.
4. **`CANTIDAD_META_APERTURA_ASISTIDA` y `META_REMESAS_TRANSACCIONES`**: el export no permite saber
   si en la lista son Texto o Número con 0 decimales. `DECIMAL(10,2)` aguanta los dos casos porque
   todos los valores son numéricos, pero confirmalo en *Import schemas*.
5. **`Código T24` tiene 12 dígitos.** Si en la lista quedó como Número, va a llegar como Double y
   se escribe en notación científica. Verificá que en SharePoint sea columna de Texto.
